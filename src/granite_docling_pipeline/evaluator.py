"""Verification and evaluation metrics for Docling v2 + Granite-Docling V2 500M outputs."""

from __future__ import annotations

import difflib
import json
import logging
import re
import warnings
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from doclang import ValidationError as DocLangValidationError
from doclang import validate as validate_doclang

from .converter import DocumentConversionRecord
from .pdf_inspector import extract_embedded_pdf_text

logger = logging.getLogger(__name__)


@dataclass
class DocLangValidationSummary:
    """Result of XSD validation against the official DocLang schema."""

    file_path: str
    valid: bool
    warnings: list[str]
    errors: list[str]


@dataclass
class DocumentEvaluation:
    """Extraction quality, element verification, and DocLang validation metrics."""

    doc_stem: str
    pdf_type: str
    raw_doclang_validations: list[dict[str, Any]]
    assembled_doclang_validation: dict[str, Any]
    markdown_chars: int
    markdown_words: int
    heading_count: int
    headings_preview: list[str]
    table_count: int
    table_summaries: list[dict[str, Any]]
    picture_count: int
    picture_summaries: list[dict[str, Any]]
    charts_with_details: int
    reading_order_items: int
    embedded_text_word_recall: float | None
    embedded_text_seq_similarity: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PairwiseComparison:
    """Side-by-side comparison between a native PDF and its scanned counterpart."""

    pair_name: str
    native_stem: str
    scanned_stem: str
    native_time_sec: float
    scanned_time_sec: float
    time_delta_sec: float
    time_ratio_scanned_vs_native: float | None
    native_peak_rss_mb: float
    scanned_peak_rss_mb: float
    markdown_char_similarity: float
    markdown_word_f1: float
    native_headings: int
    scanned_headings: int
    native_tables: int
    scanned_tables: int
    native_pictures: int
    scanned_pictures: int
    native_embedded_word_recall: float | None
    scanned_embedded_word_recall: float | None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_tokens(text: str) -> list[str]:
    """Normalize text into lowercase alphanumeric word tokens for comparison."""
    # Strip markdown image placeholders and markup punctuation
    cleaned = re.sub(r"<!--.*?-->", " ", text)
    cleaned = re.sub(r"[#*|`_>\[\]()]", " ", cleaned)
    return re.findall(r"[a-z0-9]+(?:[.\-'][a-z0-9]+)*", cleaned.lower())


def compute_token_f1(reference_text: str, hypothesis_text: str) -> float:
    """Compute multiset token F1 score between reference and hypothesis text."""
    ref_tokens = _normalize_tokens(reference_text)
    hyp_tokens = _normalize_tokens(hypothesis_text)
    if not ref_tokens and not hyp_tokens:
        return 1.0
    if not ref_tokens or not hyp_tokens:
        return 0.0

    ref_counts = Counter(ref_tokens)
    hyp_counts = Counter(hyp_tokens)
    overlap = sum((ref_counts & hyp_counts).values())
    precision = overlap / len(hyp_tokens)
    recall = overlap / len(ref_tokens)
    if precision + recall == 0:
        return 0.0
    return round(2 * precision * recall / (precision + recall), 4)


def compute_token_recall(reference_text: str, hypothesis_text: str) -> float:
    """Compute multiset token recall of reference words appearing in hypothesis."""
    ref_tokens = _normalize_tokens(reference_text)
    hyp_tokens = _normalize_tokens(hypothesis_text)
    if not ref_tokens:
        return 1.0 if not hyp_tokens else 0.0
    ref_counts = Counter(ref_tokens)
    hyp_counts = Counter(hyp_tokens)
    overlap = sum((ref_counts & hyp_counts).values())
    return round(overlap / len(ref_tokens), 4)


def compute_sequence_similarity(text_a: str, text_b: str) -> float:
    """Compute normalized SequenceMatcher similarity over whitespace-normalized text."""
    norm_a = " ".join(_normalize_tokens(text_a))
    norm_b = " ".join(_normalize_tokens(text_b))
    if not norm_a and not norm_b:
        return 1.0
    if not norm_a or not norm_b:
        return 0.0
    return round(difflib.SequenceMatcher(None, norm_a, norm_b).ratio(), 4)


def validate_doclang_file(xml_path: Path) -> DocLangValidationSummary:
    """Run official doclang XSD validation on a DocLang XML file."""
    if not xml_path.exists() or not xml_path.read_text(encoding="utf-8").strip():
        return DocLangValidationSummary(
            file_path=str(xml_path),
            valid=False,
            warnings=[],
            errors=["File is missing or empty."],
        )

    captured_warnings: list[str] = []
    errors: list[str] = []
    valid = True
    with warnings.catch_warnings(record=True) as w_list:
        warnings.simplefilter("always")
        try:
            validate_doclang(
                xml_path,
                allow_empty_namespace=True,
                xsd_only=True,
            )
        except DocLangValidationError as exc:
            valid = False
            errors.extend(
                [str(e) for e in exc.xsd_errors] or [str(exc)]
            )
        except Exception as exc:
            valid = False
            errors.append(f"{type(exc).__name__}: {exc}")
        for w in w_list:
            captured_warnings.append(str(w.message))

    return DocLangValidationSummary(
        file_path=str(xml_path),
        valid=valid,
        warnings=captured_warnings,
        errors=errors,
    )


def evaluate_record(
    record: DocumentConversionRecord,
    *,
    reference_pdf: Path | None = None,
) -> DocumentEvaluation:
    """Validate DocLang outputs and inspect extracted structure for a converted document."""
    raw_validations: list[dict[str, Any]] = []
    for pm in record.page_metrics:
        raw_path = Path(pm["raw_doclang_path"])
        raw_validations.append(asdict(validate_doclang_file(raw_path)))

    assembled_path = Path(record.output_paths["assembled_doclang"])
    assembled_val = asdict(validate_doclang_file(assembled_path))

    md_path = Path(record.output_paths["markdown"])
    md_text = md_path.read_text(encoding="utf-8") if md_path.exists() else ""

    json_path = Path(record.output_paths["json"])
    doc_dict = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else {}

    texts = doc_dict.get("texts", [])
    headings = [
        t.get("text", "").strip()
        for t in texts
        if t.get("label") in {"section_header", "title"} and t.get("text", "").strip()
    ]

    tables = doc_dict.get("tables", [])
    table_summaries: list[dict[str, Any]] = []
    for idx, tbl in enumerate(tables, start=1):
        data = tbl.get("data", {})
        cells = data.get("table_cells", [])
        sample_cells = [c.get("text", "").strip() for c in cells[:6] if c.get("text", "").strip()]
        table_summaries.append(
            {
                "table_index": idx,
                "num_rows": data.get("num_rows"),
                "num_cols": data.get("num_cols"),
                "num_cells": len(cells),
                "sample_cells": sample_cells,
            }
        )

    pictures = doc_dict.get("pictures", [])
    picture_summaries: list[dict[str, Any]] = []
    charts_with_details = 0
    for idx, pic in enumerate(pictures, start=1):
        prov = pic.get("prov", [])
        page_no = prov[0].get("page_no") if prov else None
        bbox = prov[0].get("bbox") if prov else None
        annotations = pic.get("annotations", [])
        captions = pic.get("captions", [])
        meta = pic.get("meta") or {}
        graph_details = meta.get("graph__details") or {}
        tabular_chart = (meta.get("tabular_chart") or {}).get("chart_data") or {}
        is_chart = bool(graph_details.get("is_chart"))
        if is_chart and tabular_chart.get("table_cells"):
            charts_with_details += 1

        picture_summaries.append(
            {
                "picture_index": idx,
                "page_no": page_no,
                "bbox": bbox,
                "num_annotations": len(annotations),
                "num_captions": len(captions),
                "is_chart": is_chart,
                "chart_type": graph_details.get("chart_type"),
                "title": graph_details.get("title"),
                "x_axis_label": graph_details.get("x_axis_label"),
                "y_axis_label": graph_details.get("y_axis_label"),
                "legends": graph_details.get("legends", []),
                "categories": graph_details.get("categories", []),
                "chart_table_rows": tabular_chart.get("num_rows"),
                "chart_table_cols": tabular_chart.get("num_cols"),
            }
        )

    body_children = doc_dict.get("body", {}).get("children", [])

    # Compare extracted markdown against embedded text of reference native PDF (if provided or if native)
    ref_pdf_to_use = reference_pdf
    if ref_pdf_to_use is None and record.pdf_type == "native":
        ref_pdf_to_use = Path(record.input_pdf)

    embedded_word_recall: float | None = None
    embedded_seq_sim: float | None = None
    if ref_pdf_to_use is not None and ref_pdf_to_use.exists():
        embedded_pages = extract_embedded_pdf_text(ref_pdf_to_use)
        embedded_full = "\n".join(embedded_pages).strip()
        if embedded_full:
            embedded_word_recall = compute_token_recall(embedded_full, md_text)
            embedded_seq_sim = compute_sequence_similarity(embedded_full, md_text)

    return DocumentEvaluation(
        doc_stem=record.doc_stem,
        pdf_type=record.pdf_type,
        raw_doclang_validations=raw_validations,
        assembled_doclang_validation=assembled_val,
        markdown_chars=len(md_text),
        markdown_words=len(_normalize_tokens(md_text)),
        heading_count=len(headings),
        headings_preview=headings[:10],
        table_count=len(tables),
        table_summaries=table_summaries,
        picture_count=len(pictures),
        picture_summaries=picture_summaries,
        charts_with_details=charts_with_details,
        reading_order_items=len(body_children),
        embedded_text_word_recall=embedded_word_recall,
        embedded_text_seq_similarity=embedded_seq_sim,
    )


def compare_native_and_scanned(
    pair_name: str,
    native_record: DocumentConversionRecord,
    scanned_record: DocumentConversionRecord,
    native_eval: DocumentEvaluation,
    scanned_eval: DocumentEvaluation,
) -> PairwiseComparison:
    """Compare paired native and scanned conversion outputs and telemetry."""
    native_md = Path(native_record.output_paths["markdown"]).read_text(encoding="utf-8")
    scanned_md = Path(scanned_record.output_paths["markdown"]).read_text(encoding="utf-8")

    time_ratio = (
        round(scanned_record.conversion_time_sec / native_record.conversion_time_sec, 3)
        if native_record.conversion_time_sec > 0
        else None
    )

    return PairwiseComparison(
        pair_name=pair_name,
        native_stem=native_record.doc_stem,
        scanned_stem=scanned_record.doc_stem,
        native_time_sec=native_record.conversion_time_sec,
        scanned_time_sec=scanned_record.conversion_time_sec,
        time_delta_sec=round(scanned_record.conversion_time_sec - native_record.conversion_time_sec, 3),
        time_ratio_scanned_vs_native=time_ratio,
        native_peak_rss_mb=native_record.peak_rss_mb,
        scanned_peak_rss_mb=scanned_record.peak_rss_mb,
        markdown_char_similarity=round(
            difflib.SequenceMatcher(None, native_md, scanned_md).ratio(), 4
        ),
        markdown_word_f1=compute_token_f1(native_md, scanned_md),
        native_headings=native_eval.heading_count,
        scanned_headings=scanned_eval.heading_count,
        native_tables=native_eval.table_count,
        scanned_tables=scanned_eval.table_count,
        native_pictures=native_eval.picture_count,
        scanned_pictures=scanned_eval.picture_count,
        native_embedded_word_recall=native_eval.embedded_text_word_recall,
        scanned_embedded_word_recall=scanned_eval.embedded_text_word_recall,
    )
