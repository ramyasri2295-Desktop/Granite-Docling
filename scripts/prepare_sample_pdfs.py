"""Prepare native and scanned sample PDFs containing text, headings, tables, images, and charts."""

from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from granite_docling_pipeline.config import PipelineConfig, setup_logging
from granite_docling_pipeline.pdf_inspector import create_scanned_pdf, inspect_pdf, slice_pdf_pages

ARXIV_2501_17887_URL = "https://arxiv.org/pdf/2501.17887"


def ensure_source_pdf(sources_dir: Path) -> Path:
    """Download the public Docling toolkit technical paper if not cached."""
    sources_dir.mkdir(parents=True, exist_ok=True)
    target = sources_dir / "2501.17887.pdf"
    if not target.exists() or target.stat().st_size == 0:
        req = urllib.request.Request(
            ARXIV_2501_17887_URL,
            headers={"User-Agent": "GraniteDoclingBenchmark/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            target.write_bytes(resp.read())
    return target


def main() -> int:
    config = PipelineConfig()
    config.ensure_directories()
    assert config.logs_dir is not None
    assert config.input_dir is not None
    logger = setup_logging(config.logs_dir)

    source_pdf = ensure_source_pdf(config.project_root / ".cache" / "sources")
    native_dir = config.input_dir / "native"
    scanned_dir = config.input_dir / "scanned"

    samples = [
        ("sample1_charts_tables", [5, 7]),
        ("sample2_arch_layout", [2]),
    ]

    manifest: list[dict] = []
    for stem, pages in samples:
        native_pdf = native_dir / f"{stem}.pdf"
        scanned_pdf = scanned_dir / f"{stem}_scanned.pdf"

        slice_pdf_pages(source_pdf, native_pdf, pages)
        create_scanned_pdf(
            native_pdf,
            scanned_pdf,
            dpi=200,
            skew_degrees=0.35,
            jpeg_quality=85,
        )

        native_info = inspect_pdf(native_pdf)
        scanned_info = inspect_pdf(scanned_pdf)
        if native_info.classification != "native" or native_info.total_embedded_chars == 0:
            raise RuntimeError(f"Expected native PDF with embedded text: {native_pdf}")
        if scanned_info.classification != "scanned" or scanned_info.total_embedded_chars != 0:
            raise RuntimeError(f"Expected image-only scanned PDF (0 text chars): {scanned_pdf}")

        logger.info(
            "Prepared pair %s | native chars=%d | scanned chars=%d",
            stem,
            native_info.total_embedded_chars,
            scanned_info.total_embedded_chars,
        )
        manifest.append({"native": native_info.to_dict(), "scanned": scanned_info.to_dict()})

    manifest_path = config.input_dir / "samples_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Prepared {len(samples)} native/scanned sample pairs. Manifest: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
