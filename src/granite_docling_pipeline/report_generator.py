"""Report generator producing Markdown comparison reports and JSON benchmark summaries."""

from __future__ import annotations

import json
import platform
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import docling
import psutil
import torch
import transformers

from .converter import DocumentConversionRecord
from .evaluator import DocumentEvaluation, PairwiseComparison


def collect_environment_metadata() -> dict[str, Any]:
    """Collect runtime hardware and library version metadata."""
    vm = psutil.virtual_memory()
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_logical_cores": psutil.cpu_count(logical=True),
        "total_ram_gb": round(vm.total / (1024**3), 2),
        "docling_version": getattr(docling, "__version__", "unknown"),
        "transformers_version": transformers.__version__,
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
    }


def generate_comparison_report(
    *,
    records: list[DocumentConversionRecord],
    evaluations: list[DocumentEvaluation],
    comparisons: list[PairwiseComparison],
    report_md_path: Path,
    metrics_json_path: Path,
    notes: list[str] | None = None,
) -> None:
    """Write machine-readable JSON metrics and a human-readable Markdown comparison report."""
    report_md_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_json_path.parent.mkdir(parents=True, exist_ok=True)

    env_meta = collect_environment_metadata()

    payload = {
        "environment": env_meta,
        "records": [r.to_dict() for r in records],
        "evaluations": [e.to_dict() for e in evaluations],
        "pairwise_comparisons": [c.to_dict() for c in comparisons],
        "notes": notes or [],
    }
    metrics_json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    eval_by_key = {(e.pdf_type, e.doc_stem): e for e in evaluations}

    lines: list[str] = [
        "# Docling v2 + Granite-Docling V2 500M + DocLang Evaluation Report",
        "",
        f"Generated: `{env_meta['timestamp_utc']}`",
        "",
        "## 1. Environment & Compatibility Verification",
        "",
        "| Component | Verified Value |",
        "| :--- | :--- |",
        f"| OS / Platform | `{env_meta['os']}` |",
        f"| Python | `{env_meta['python_version']}` |",
        f"| CPU Logical Cores | `{env_meta['cpu_logical_cores']}` |",
        f"| Total System RAM | `{env_meta['total_ram_gb']} GB` |",
        f"| CUDA GPU Available | `{env_meta['cuda_available']}` (CPU inference via PyTorch) |",
        f"| Docling | `{env_meta['docling_version']}` |",
        f"| Transformers | `{env_meta['transformers_version']}` |",
        f"| PyTorch | `{env_meta['torch_version']}` |",
        "| Model Preset | `granite_docling_v2_500m` (`ibm-granite/granite-docling-v2-500m`) |",
        "| Native Format | `DocLang` (`ResponseFormat.DOCLANG`) |",
        "",
        "## 2. Document-Level Execution & Resource Telemetry",
        "",
        "| Document | Type | Pages | Embedded Chars | Status | Time (s) | VLM Gen (s) | Tokens | Tok/s | Peak RSS (MB) | Delta RSS (MB) |",
        "| :--- | :--- | ---: | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for r in records:
        emb_chars = r.inspection.get("total_embedded_chars", 0)
        tok_s = f"{r.tokens_per_second:.2f}" if r.tokens_per_second is not None else "N/A"
        lines.append(
            f"| `{r.doc_stem}` | {r.pdf_type} | {r.num_pages} | {emb_chars} | `{r.status}` | "
            f"{r.conversion_time_sec:.2f} | {r.total_vlm_generation_time_sec:.2f} | "
            f"{r.total_tokens_generated} | {tok_s} | {r.peak_rss_mb:.1f} | {r.delta_rss_mb:+.1f} |"
        )

    lines.extend(
        [
            "",
            "## 3. Extracted Structure & DocLang Schema Validation",
            "",
            "| Document | Type | Raw DocLang Valid | Assembled DocLang Valid | Headings | Tables | Pictures | Charts Extracted | MD Words | Word Recall vs Embedded PDF |",
            "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    for r in records:
        ev = eval_by_key[(r.pdf_type, r.doc_stem)]
        raw_valid = all(v.get("valid", False) for v in ev.raw_doclang_validations) if ev.raw_doclang_validations else False
        asm_valid = ev.assembled_doclang_validation.get("valid", False)
        recall_str = (
            f"{ev.embedded_text_word_recall * 100:.1f}%"
            if ev.embedded_text_word_recall is not None
            else "N/A"
        )
        lines.append(
            f"| `{r.doc_stem}` | {r.pdf_type} | {'PASS' if raw_valid else 'FAIL'} | "
            f"{'PASS' if asm_valid else 'FAIL'} | {ev.heading_count} | {ev.table_count} | "
            f"{ev.picture_count} | {ev.charts_with_details} | {ev.markdown_words} | {recall_str} |"
        )

    if comparisons:
        lines.extend(
            [
                "",
                "## 4. Native PDF vs. Scanned PDF Pairwise Comparison",
                "",
                "| Sample Pair | Native Time (s) | Scanned Time (s) | Ratio (Scan/Native) | MD Word F1 | MD Char Sim | Tables (N / S) | Pictures (N / S) | Headings (N / S) | Word Recall (N / S) |",
                "| :--- | ---: | ---: | ---: | ---: | ---: | :---: | :---: | :---: | :---: |",
            ]
        )
        for c in comparisons:
            ratio_str = f"{c.time_ratio_scanned_vs_native:.2f}x" if c.time_ratio_scanned_vs_native is not None else "N/A"
            n_rec = f"{c.native_embedded_word_recall * 100:.1f}%" if c.native_embedded_word_recall is not None else "N/A"
            s_rec = f"{c.scanned_embedded_word_recall * 100:.1f}%" if c.scanned_embedded_word_recall is not None else "N/A"
            lines.append(
                f"| `{c.pair_name}` | {c.native_time_sec:.2f} | {c.scanned_time_sec:.2f} | {ratio_str} | "
                f"{c.markdown_word_f1 * 100:.1f}% | {c.markdown_char_similarity * 100:.1f}% | "
                f"{c.native_tables} / {c.scanned_tables} | {c.native_pictures} / {c.scanned_pictures} | "
                f"{c.native_headings} / {c.scanned_headings} | {n_rec} / {s_rec} |"
            )

    lines.extend(
        [
            "",
            "### Chart & Graph Detail Extraction Summary",
            "",
            "| Document | Type | Fig # | Chart Type | Title | X-Axis | Y-Axis | Legends | Categories | Data Table |",
            "| :--- | :--- | ---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for r in records:
        ev = eval_by_key[(r.pdf_type, r.doc_stem)]
        for ps in ev.picture_summaries:
            if not ps.get("is_chart"):
                continue
            tbl_dim = (
                f"{ps['chart_table_rows']}x{ps['chart_table_cols']}"
                if ps.get("chart_table_rows")
                else "N/A"
            )
            title_short = (ps.get("title") or "")[:45]
            legends_str = ", ".join(ps.get("legends") or [])[:45]
            cats_str = ", ".join(ps.get("categories") or [])[:45]
            lines.append(
                f"| `{r.doc_stem}` | {r.pdf_type} | {ps['picture_index']} | "
                f"`{ps.get('chart_type') or 'unknown'}` | {title_short} | "
                f"{ps.get('x_axis_label') or '-'} | {ps.get('y_axis_label') or '-'} | "
                f"{legends_str or '-'} | {cats_str or '-'} | {tbl_dim} |"
            )

    lines.extend(
        [
            "",
            "## 5. Element Verification Details",
            "",
        ]
    )
    for r in records:
        ev = eval_by_key[(r.pdf_type, r.doc_stem)]
        lines.append(f"### `{r.doc_stem}` ({r.pdf_type})")
        lines.append(f"- **Input PDF:** `{r.input_pdf}`")
        lines.append(f"- **Raw DocLang:** `{r.output_paths['combined_raw_doclang']}`")
        lines.append(f"- **Markdown:** `{r.output_paths['markdown']}`")
        lines.append(f"- **JSON:** `{r.output_paths['json']}`")
        lines.append(f"- **Headings ({ev.heading_count}):** {ev.headings_preview}")
        lines.append(f"- **Tables ({ev.table_count}):** `{ev.table_summaries}`")
        lines.append(f"- **Pictures / Charts ({ev.picture_count}):** `{ev.picture_summaries}`")
        if r.errors:
            lines.append(f"- **Pipeline Warnings/Errors:** `{r.errors}`")
        for idx, rv in enumerate(ev.raw_doclang_validations, start=1):
            if not rv.get("valid", True) or rv.get("errors"):
                lines.append(f"- **Page {idx} DocLang XSD Errors:** `{rv.get('errors')}`")
        lines.append("")

    if notes:
        lines.extend(["## 6. Processing Observations & Limitations", ""])
        for note in notes:
            lines.append(f"- {note}")
        lines.append("")

    report_md_path.write_text("\n".join(lines), encoding="utf-8")
