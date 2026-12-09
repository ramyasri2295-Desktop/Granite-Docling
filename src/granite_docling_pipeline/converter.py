"""Official Docling v2 converter using Granite-Docling V2 500M and raw DocLang capture."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import tempfile
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import psutil
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import VlmConvertOptions, VlmPipelineOptions
from docling.datamodel.pipeline_options_vlm_model import ResponseFormat
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.pipeline.vlm_pipeline import VlmPipeline
from docling_core.types.doc.base import ImageRefMode

from .chart_extractor import ChartDetailEnrichmentModel
from .config import PipelineConfig
from .pdf_inspector import PdfInspection, inspect_pdf

logger = logging.getLogger(__name__)


class MemoryMonitor:
    """Samples process RSS memory in a background thread to record peak usage."""

    def __init__(self, interval_sec: float = 0.1) -> None:
        self._process = psutil.Process(os.getpid())
        self._interval = interval_sec
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.baseline_mb: float = 0.0
        self.peak_mb: float = 0.0
        self.end_mb: float = 0.0

    def __enter__(self) -> "MemoryMonitor":
        self.baseline_mb = self._current_rss_mb()
        self.peak_mb = self.baseline_mb
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._sample_loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        self.end_mb = self._current_rss_mb()
        if self.end_mb > self.peak_mb:
            self.peak_mb = self.end_mb

    def _current_rss_mb(self) -> float:
        return self._process.memory_info().rss / (1024.0 * 1024.0)

    def _sample_loop(self) -> None:
        while not self._stop_event.is_set():
            rss = self._current_rss_mb()
            if rss > self.peak_mb:
                self.peak_mb = rss
            self._stop_event.wait(self._interval)


@dataclass
class PageConversionMetrics:
    """Per-page VLM inference telemetry captured from Docling conversion."""

    page_no: int
    width_pt: float | None
    height_pt: float | None
    vlm_generation_time_sec: float | None
    num_tokens: int | None
    stop_reason: str | None
    raw_doclang_chars: int
    has_doclang_root: bool
    raw_doclang_path: str


@dataclass
class DocumentConversionRecord:
    """Complete output paths and telemetry for one converted PDF."""

    doc_stem: str
    pdf_type: str  # "native" or "scanned"
    input_pdf: str
    inspection: dict[str, Any]
    status: str
    errors: list[str]
    model_name: str
    model_repo_id: str
    model_preset: str
    response_format: str
    converter_init_time_sec: float
    conversion_time_sec: float
    total_vlm_generation_time_sec: float
    baseline_rss_mb: float
    peak_rss_mb: float
    delta_rss_mb: float
    end_rss_mb: float
    num_pages: int
    total_tokens_generated: int
    tokens_per_second: float | None
    page_metrics: list[dict[str, Any]]
    element_counts: dict[str, int]
    output_paths: dict[str, Any]
    chart_extraction_time_sec: float = 0.0
    charts_extracted: int = 0
    chart_details: list[dict[str, Any]] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def sanitize_filename_stem(name: str) -> str:
    """Return a filesystem-safe filename stem for uploaded or selected PDFs."""
    stem = Path(name).stem
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-")
    return cleaned or "uploaded_document"


def save_uploaded_pdf(
    filename: str,
    pdf_bytes: bytes,
    config: PipelineConfig,
) -> tuple[Path, PdfInspection]:
    """Save uploaded PDF bytes directly into data/input/native or data/input/scanned."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise ValueError("Uploaded file is not a valid PDF (missing %PDF- header).")

    config.ensure_directories()
    assert config.input_dir is not None

    safe_stem = sanitize_filename_stem(filename)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(pdf_bytes)
        tmp_path = Path(tmp.name)

    try:
        inspection = inspect_pdf(tmp_path)
        target_dir = config.input_dir / inspection.classification
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"{safe_stem}.pdf"
        shutil.move(str(tmp_path), str(target_path))
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    inspection = inspect_pdf(target_path)
    logger.info(
        "Stored uploaded %s PDF (%d pages, %d embedded chars) at %s",
        inspection.classification.upper(),
        inspection.num_pages,
        inspection.total_embedded_chars,
        target_path,
    )
    return target_path, inspection


class GraniteDoclingRunner:
    """Runs Docling v2 VlmPipeline configured exclusively with Granite-Docling V2 500M."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config
        self.config.ensure_directories()
        self._converters: dict[bool, DocumentConverter] = {}
        self._chart_enrichment = ChartDetailEnrichmentModel(
            enabled=self.config.extract_graph_details,
            use_vlm=self.config.use_vlm_enrichment,
        )
        self.init_time_sec: float = 0.0
        self.model_info: dict[str, str] = {}

    def _build_converter(self, *, force_backend_text: bool = False) -> DocumentConverter:
        logger.info(
            "Initializing Docling v2 VlmPipeline with preset=%s (force_backend_text=%s)",
            self.config.model_preset,
            force_backend_text,
        )
        t0 = time.perf_counter()

        vlm_options = VlmConvertOptions.from_preset(self.config.model_preset)

        # Strictly verify we are using Granite-Docling V2 500M and DocLang response format
        if vlm_options.model_spec.default_repo_id != self.config.expected_repo_id:
            raise RuntimeError(
                f"Unexpected model repo_id {vlm_options.model_spec.default_repo_id!r}; "
                f"expected {self.config.expected_repo_id!r}."
            )
        if vlm_options.model_spec.response_format != ResponseFormat.DOCLANG:
            raise RuntimeError(
                f"Unexpected response_format {vlm_options.model_spec.response_format!r}; "
                "expected ResponseFormat.DOCLANG."
            )

        accelerator_options = AcceleratorOptions(
            num_threads=self.config.num_threads,
            device=AcceleratorDevice.AUTO,
        )

        pipeline_options = VlmPipelineOptions(
            vlm_options=vlm_options,
            accelerator_options=accelerator_options,
            images_scale=self.config.images_scale,
            generate_page_images=self.config.generate_page_images,
            generate_picture_images=self.config.generate_picture_images,
            force_backend_text=force_backend_text,
            document_timeout=self.config.document_timeout,
        )

        converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_cls=VlmPipeline,
                    pipeline_options=pipeline_options,
                )
            }
        )

        # Force eager pipeline initialization so model load time is measured cleanly
        # separately from per-document inference time when converter is reused.
        converter.initialize_pipeline(InputFormat.PDF)

        self.init_time_sec = time.perf_counter() - t0
        self.model_info = {
            "name": vlm_options.model_spec.name,
            "repo_id": vlm_options.model_spec.default_repo_id,
            "preset": self.config.model_preset,
            "response_format": str(vlm_options.model_spec.response_format.value),
        }
        logger.info(
            "Initialized %s (%s) in %.2fs",
            self.model_info["name"],
            self.model_info["repo_id"],
            self.init_time_sec,
        )
        return converter

    def get_converter(self, *, force_backend_text: bool = False) -> DocumentConverter:
        """Return a cached DocumentConverter for the requested text-extraction mode."""
        if force_backend_text not in self._converters:
            self._converters[force_backend_text] = self._build_converter(
                force_backend_text=force_backend_text
            )
        return self._converters[force_backend_text]

    @property
    def converter(self) -> DocumentConverter:
        return self.get_converter(force_backend_text=False)

    def warm_up(self, *, force_backend_text: bool = False) -> float:
        """Initialize the converter and load Granite-Docling V2 500M weights."""
        _ = self.get_converter(force_backend_text=force_backend_text)
        return self.init_time_sec

    def _stage_input_pdf(self, pdf_path: Path, pdf_type: str, stem: str) -> Path:
        """Copy an external PDF into data/input/<pdf_type>/ so no manual placement is needed."""
        assert self.config.input_dir is not None
        target_dir = self.config.input_dir / pdf_type
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / f"{stem}.pdf"
        if pdf_path.resolve() != target_path.resolve():
            shutil.copy2(pdf_path, target_path)
            logger.info("Staged %s PDF to %s", pdf_type.upper(), target_path)
        return target_path

    def process_auto_pdf(
        self,
        pdf_path: Path,
        *,
        doc_stem: str | None = None,
        store_in_input: bool = True,
        force_backend_text_for_native: bool = False,
    ) -> DocumentConversionRecord:
        """Automatically detect native vs. scanned PDF and run the appropriate Docling pipeline."""
        if not pdf_path.exists():
            raise FileNotFoundError(f"Input PDF does not exist: {pdf_path}")

        inspection = inspect_pdf(pdf_path)
        detected_type = inspection.classification
        stem = doc_stem or sanitize_filename_stem(pdf_path.name)

        effective_path = (
            self._stage_input_pdf(pdf_path, detected_type, stem)
            if store_in_input
            else pdf_path
        )
        use_backend_text = bool(force_backend_text_for_native and detected_type == "native")
        logger.info(
            "Auto-detected %s as %s (embedded_chars=%d, force_backend_text=%s)",
            pdf_path.name,
            detected_type.upper(),
            inspection.total_embedded_chars,
            use_backend_text,
        )
        return self.process_pdf(
            effective_path,
            detected_type,
            doc_stem=stem,
            force_backend_text=use_backend_text,
        )

    def process_pdf(
        self,
        pdf_path: Path,
        pdf_type: str,
        *,
        doc_stem: str | None = None,
        force_backend_text: bool = False,
    ) -> DocumentConversionRecord:
        """Process a single PDF with Docling v2 + Granite-Docling V2 500M and save all outputs."""
        if pdf_type not in {"native", "scanned"}:
            raise ValueError(f"pdf_type must be 'native' or 'scanned', got {pdf_type!r}")
        if not pdf_path.exists():
            raise FileNotFoundError(f"Input PDF does not exist: {pdf_path}")
        if force_backend_text and pdf_type == "scanned":
            logger.warning("Ignoring force_backend_text=True for scanned PDF %s", pdf_path.name)
            force_backend_text = False

        stem = doc_stem or pdf_path.stem
        inspection: PdfInspection = inspect_pdf(pdf_path)
        logger.info(
            "Processing %s PDF: %s (%d pages, embedded_chars=%d, detected=%s, force_backend_text=%s)",
            pdf_type.upper(),
            pdf_path.name,
            inspection.num_pages,
            inspection.total_embedded_chars,
            inspection.classification,
            force_backend_text,
        )

        # Ensure converter is loaded before timing individual document inference
        converter = self.get_converter(force_backend_text=force_backend_text)

        assert self.config.output_dir is not None
        doc_out_dir = self.config.output_dir / pdf_type / stem
        raw_doclang_dir = doc_out_dir / "raw_doclang"
        markdown_dir = doc_out_dir / "markdown"
        json_dir = doc_out_dir / "json"
        images_dir = doc_out_dir / "images"
        for d in (raw_doclang_dir, markdown_dir, json_dir, images_dir):
            d.mkdir(parents=True, exist_ok=True)

        with MemoryMonitor(interval_sec=0.1) as mem:
            t_start = time.perf_counter()
            conv_result = converter.convert(str(pdf_path), raises_on_error=False)
            conversion_time_sec = time.perf_counter() - t_start

        status_str = (
            conv_result.status.value
            if isinstance(conv_result.status, ConversionStatus)
            else str(conv_result.status)
        )
        error_messages = [
            f"[page {err.page_no}] {err.error_message}" if err.page_no else err.error_message
            for err in conv_result.errors
        ]
        if error_messages:
            logger.warning("Conversion reported %d warnings/errors for %s: %s", len(error_messages), stem, error_messages)

        # 1. Capture and save raw per-page DocLang output directly from VLM predictions
        page_metrics: list[PageConversionMetrics] = []
        raw_chunks: list[str] = []
        total_vlm_gen_time = 0.0
        total_tokens = 0

        for page in conv_result.pages:
            vlm_resp = page.predictions.vlm_response
            raw_text = vlm_resp.text if vlm_resp is not None and vlm_resp.text else ""
            gen_time = (
                float(vlm_resp.generation_time)
                if vlm_resp is not None and vlm_resp.generation_time is not None and vlm_resp.generation_time >= 0
                else None
            )
            num_tokens = vlm_resp.num_tokens if vlm_resp is not None else None
            stop_reason = (
                vlm_resp.stop_reason.value
                if vlm_resp is not None and vlm_resp.stop_reason is not None
                else None
            )

            if gen_time is not None:
                total_vlm_gen_time += gen_time
            if num_tokens is not None:
                total_tokens += num_tokens

            page_doclang_path = raw_doclang_dir / f"page_{page.page_no:03d}.doclang.xml"
            page_doclang_path.write_text(raw_text, encoding="utf-8")
            raw_chunks.append(f"<!-- ===== PAGE {page.page_no} ===== -->\n{raw_text}\n")

            page_metrics.append(
                PageConversionMetrics(
                    page_no=page.page_no,
                    width_pt=round(page.size.width, 2) if page.size else None,
                    height_pt=round(page.size.height, 2) if page.size else None,
                    vlm_generation_time_sec=round(gen_time, 3) if gen_time is not None else None,
                    num_tokens=num_tokens,
                    stop_reason=stop_reason,
                    raw_doclang_chars=len(raw_text),
                    has_doclang_root=("<doclang" in raw_text and "</doclang>" in raw_text),
                    raw_doclang_path=str(page_doclang_path),
                )
            )

        combined_raw_path = raw_doclang_dir / "combined_raw_doclang.txt"
        combined_raw_path.write_text("\n".join(raw_chunks), encoding="utf-8")

        doc = conv_result.document

        # 1b. Enrich detected PictureItems with structured graph/chart details
        # (chart_type, title, axis labels, legends, categories, numerical values)
        chart_details_list: list[dict[str, Any]] = []
        chart_t0 = time.perf_counter()
        if self.config.extract_graph_details and doc.pictures:
            for pic in doc.pictures:
                enriched = self._chart_enrichment.enrich_picture(doc, pic)
                if enriched is not None:
                    chart_details_list.append(enriched)
        chart_extraction_time_sec = time.perf_counter() - chart_t0
        charts_extracted = sum(1 for c in chart_details_list if c.get("is_chart"))
        if chart_details_list:
            logger.info(
                "Extracted graph details for %d chart(s) across %d picture(s) in %.2fs",
                charts_extracted,
                len(chart_details_list),
                chart_extraction_time_sec,
            )

        # Also save DoclingDocument's assembled DocLang serialization (including chart metadata/tables)
        assembled_doclang_path = raw_doclang_dir / "document_assembled.doclang.xml"
        doc.save_as_doclang(assembled_doclang_path, image_mode=ImageRefMode.PLACEHOLDER)

        # 2. Save structured Markdown (standalone placeholder mode & image-referenced mode)
        md_path = markdown_dir / f"{stem}.md"
        md_refs_path = markdown_dir / f"{stem}_with_images.md"
        md_text = doc.export_to_markdown(
            image_mode=ImageRefMode.PLACEHOLDER,
            enable_chart_tables=True,
            blocked_meta_names={"graph__details"},
        )
        md_path.write_text(md_text, encoding="utf-8")
        doc.save_as_markdown(
            md_refs_path,
            artifacts_dir=images_dir,
            image_mode=ImageRefMode.REFERENCED,
            enable_chart_tables=True,
        )

        # 3. Save structured JSON
        json_path = json_dir / f"{stem}.json"
        doc.save_as_json(json_path, image_mode=ImageRefMode.PLACEHOLDER, indent=2)

        # 4. Save extracted page renders & picture/chart crops explicitly for visual verification
        saved_page_images: list[str] = []
        for pno, page_item in sorted(doc.pages.items()):
            if page_item.image is not None and page_item.image.pil_image is not None:
                p_img_path = images_dir / f"page_{pno:03d}.png"
                page_item.image.pil_image.save(p_img_path)
                saved_page_images.append(str(p_img_path))

        saved_picture_images: list[str] = []
        for idx, pic in enumerate(doc.pictures, start=1):
            if pic.image is not None and pic.image.pil_image is not None:
                pic_path = images_dir / f"picture_{idx:03d}.png"
                pic.image.pil_image.save(pic_path)
                saved_picture_images.append(str(pic_path))

        # Count semantic elements in DoclingDocument
        element_counts = _count_document_elements(doc)

        tokens_per_sec = (
            round(total_tokens / total_vlm_gen_time, 2)
            if total_tokens > 0 and total_vlm_gen_time > 0
            else None
        )

        record = DocumentConversionRecord(
            doc_stem=stem,
            pdf_type=pdf_type,
            input_pdf=str(pdf_path),
            inspection=inspection.to_dict(),
            status=status_str,
            errors=error_messages,
            model_name=self.model_info["name"],
            model_repo_id=self.model_info["repo_id"],
            model_preset=self.model_info["preset"],
            response_format=self.model_info["response_format"],
            converter_init_time_sec=round(self.init_time_sec, 3),
            conversion_time_sec=round(conversion_time_sec, 3),
            total_vlm_generation_time_sec=round(total_vlm_gen_time, 3),
            baseline_rss_mb=round(mem.baseline_mb, 2),
            peak_rss_mb=round(mem.peak_mb, 2),
            delta_rss_mb=round(mem.peak_mb - mem.baseline_mb, 2),
            end_rss_mb=round(mem.end_mb, 2),
            num_pages=len(conv_result.pages),
            total_tokens_generated=total_tokens,
            tokens_per_second=tokens_per_sec,
            page_metrics=[asdict(pm) for pm in page_metrics],
            element_counts=element_counts,
            chart_extraction_time_sec=round(chart_extraction_time_sec, 3),
            charts_extracted=charts_extracted,
            chart_details=chart_details_list,
            output_paths={
                "raw_doclang_dir": str(raw_doclang_dir),
                "combined_raw_doclang": str(combined_raw_path),
                "assembled_doclang": str(assembled_doclang_path),
                "markdown": str(md_path),
                "markdown_with_images": str(md_refs_path),
                "json": str(json_path),
                "images_dir": str(images_dir),
                "saved_page_images": saved_page_images,
                "saved_picture_images": saved_picture_images,
            },
        )

        metrics_path = json_dir / f"{stem}_metrics.json"
        metrics_path.write_text(json.dumps(record.to_dict(), indent=2), encoding="utf-8")
        record.output_paths["metrics_json"] = str(metrics_path)

        logger.info(
            "Finished %s (%s): status=%s, time=%.2fs, peak_rss=%.1fMB, tokens=%d, elements=%s",
            stem,
            pdf_type,
            status_str,
            conversion_time_sec,
            mem.peak_mb,
            total_tokens,
            element_counts,
        )
        return record


def _count_document_elements(doc: Any) -> dict[str, int]:
    """Count semantic elements inside a DoclingDocument."""
    label_counts: dict[str, int] = {}
    total_items = 0
    for item, _level in doc.iterate_items(traverse_pictures=True):
        total_items += 1
        label = getattr(item, "label", None)
        label_name = label.value if hasattr(label, "value") else str(label or type(item).__name__)
        label_counts[label_name] = label_counts.get(label_name, 0) + 1

    return {
        "total_items": total_items,
        "texts": len(getattr(doc, "texts", [])),
        "tables": len(getattr(doc, "tables", [])),
        "pictures": len(getattr(doc, "pictures", [])),
        "groups": len(getattr(doc, "groups", [])),
        "key_value_items": len(getattr(doc, "key_value_items", [])),
        "form_items": len(getattr(doc, "form_items", [])),
        **{f"label_{k}": v for k, v in sorted(label_counts.items())},
    }
