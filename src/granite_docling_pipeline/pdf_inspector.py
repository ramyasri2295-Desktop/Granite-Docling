"""PDF inspection and realistic scanned-PDF generation utilities using pypdfium2 and Pillow."""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

import pypdfium2 as pdfium
from PIL import Image, ImageFilter

logger = logging.getLogger(__name__)


@dataclass
class PageInspection:
    """Metadata extracted directly from a PDF page via pypdfium2."""

    page_no: int
    width_pt: float
    height_pt: float
    embedded_char_count: int
    embedded_text_preview: str
    object_count: int


@dataclass
class PdfInspection:
    """Pre-flight inspection summary for an input PDF."""

    file_path: str
    num_pages: int
    total_embedded_chars: int
    classification: str  # "native" or "scanned"
    pages: list[PageInspection]

    def to_dict(self) -> dict:
        return {
            "file_path": self.file_path,
            "num_pages": self.num_pages,
            "total_embedded_chars": self.total_embedded_chars,
            "classification": self.classification,
            "pages": [asdict(p) for p in self.pages],
        }


def inspect_pdf(pdf_path: Path) -> PdfInspection:
    """Inspect a PDF to verify page count, dimensions, and embedded text layer."""
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    doc = pdfium.PdfDocument(str(pdf_path))
    pages_info: list[PageInspection] = []
    total_chars = 0
    try:
        num_pages = len(doc)
        for idx in range(num_pages):
            page = doc[idx]
            try:
                width, height = page.get_size()
                textpage = page.get_textpage()
                try:
                    raw_text = textpage.get_text_bounded() or ""
                finally:
                    textpage.close()
                cleaned = " ".join(raw_text.split())
                char_count = len(cleaned)
                total_chars += char_count
                obj_count = sum(1 for _ in page.get_objects())
                pages_info.append(
                    PageInspection(
                        page_no=idx + 1,
                        width_pt=round(float(width), 2),
                        height_pt=round(float(height), 2),
                        embedded_char_count=char_count,
                        embedded_text_preview=cleaned[:200],
                        object_count=obj_count,
                    )
                )
            finally:
                page.close()
    finally:
        doc.close()

    classification = "native" if total_chars > 0 else "scanned"
    return PdfInspection(
        file_path=str(pdf_path),
        num_pages=len(pages_info),
        total_embedded_chars=total_chars,
        classification=classification,
        pages=pages_info,
    )


def extract_embedded_pdf_text(pdf_path: Path) -> list[str]:
    """Return per-page embedded text from a native PDF (empty strings for scanned PDFs)."""
    doc = pdfium.PdfDocument(str(pdf_path))
    texts: list[str] = []
    try:
        for idx in range(len(doc)):
            page = doc[idx]
            try:
                textpage = page.get_textpage()
                try:
                    texts.append(textpage.get_text_bounded() or "")
                finally:
                    textpage.close()
            finally:
                page.close()
    finally:
        doc.close()
    return texts


def slice_pdf_pages(source_pdf: Path, target_pdf: Path, pages_1_based: Iterable[int]) -> Path:
    """Create a smaller native PDF containing selected 1-based pages from source_pdf."""
    page_indices = [p - 1 for p in pages_1_based]
    src_doc = pdfium.PdfDocument(str(source_pdf))
    dst_doc = pdfium.PdfDocument.new()
    try:
        for idx in page_indices:
            if idx < 0 or idx >= len(src_doc):
                raise IndexError(f"Page {idx + 1} out of range (1..{len(src_doc)}) for {source_pdf}")
        dst_doc.import_pages(src_doc, pages=page_indices)
        target_pdf.parent.mkdir(parents=True, exist_ok=True)
        dst_doc.save(str(target_pdf))
    finally:
        dst_doc.close()
        src_doc.close()

    logger.info("Sliced pages %s from %s -> %s", list(pages_1_based), source_pdf.name, target_pdf)
    return target_pdf


def create_scanned_pdf(
    source_pdf: Path,
    target_pdf: Path,
    *,
    dpi: int = 200,
    skew_degrees: float = 0.35,
    jpeg_quality: int = 85,
) -> Path:
    """Rasterize a native PDF into an image-only scanned PDF with zero text layer.

    Applies realistic scanner artifacts (rasterization at target DPI, subtle skew,
    slight optical softening, and JPEG recompression) so Docling receives a pure
    bitmap-backed PDF without embedded text streams.
    """
    if not source_pdf.exists():
        raise FileNotFoundError(f"Source PDF not found: {source_pdf}")

    scale = dpi / 72.0
    src_doc = pdfium.PdfDocument(str(source_pdf))
    scanned_pages: list[Image.Image] = []

    try:
        for idx in range(len(src_doc)):
            page = src_doc[idx]
            try:
                bitmap = page.render(scale=scale)
                pil_img = bitmap.to_pil().convert("RGB")
                # Alternate tiny skew direction across pages like a real ADF scanner
                angle = skew_degrees if idx % 2 == 0 else -skew_degrees
                if angle != 0.0:
                    pil_img = pil_img.rotate(
                        angle,
                        resample=Image.Resampling.BICUBIC,
                        expand=False,
                        fillcolor=(252, 251, 248),
                    )
                # Subtle optical blur + JPEG round-trip to simulate scanner optics
                pil_img = pil_img.filter(ImageFilter.GaussianBlur(radius=0.25))

                from io import BytesIO

                buf = BytesIO()
                pil_img.save(buf, format="JPEG", quality=jpeg_quality, optimize=True)
                buf.seek(0)
                recompressed = Image.open(buf).convert("RGB")
                recompressed.load()
                scanned_pages.append(recompressed)
            finally:
                page.close()
    finally:
        src_doc.close()

    if not scanned_pages:
        raise ValueError(f"No pages rendered from {source_pdf}")

    target_pdf.parent.mkdir(parents=True, exist_ok=True)
    first, rest = scanned_pages[0], scanned_pages[1:]
    first.save(
        str(target_pdf),
        format="PDF",
        resolution=float(dpi),
        save_all=True,
        append_images=rest,
    )
    logger.info(
        "Generated scanned PDF (%d pages, %d DPI, skew=±%.2f°, jpeg_q=%d): %s",
        len(scanned_pages),
        dpi,
        skew_degrees,
        jpeg_quality,
        target_pdf,
    )
    return target_pdf
