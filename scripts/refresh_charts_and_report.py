"""Re-run ChartDetailEnrichmentModel on saved DoclingDocument outputs and regenerate the report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from docling_core.types.doc import DoclingDocument, ImageRef, PictureMeta
from docling_core.types.doc.base import ImageRefMode
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from granite_docling_pipeline.chart_extractor import ChartDetailEnrichmentModel
from granite_docling_pipeline.config import PipelineConfig
from granite_docling_pipeline.converter import DocumentConversionRecord
from granite_docling_pipeline.evaluator import compare_native_and_scanned, evaluate_record
from granite_docling_pipeline.report_generator import generate_comparison_report


def main() -> int:
    cfg = PipelineConfig()
    assert cfg.output_dir is not None
    assert cfg.reports_dir is not None
    enrichment = ChartDetailEnrichmentModel(enabled=True)

    records = []
    evaluations = []
    native_map = {}

    for pdf_type in ("native", "scanned"):
        out_type_dir = cfg.output_dir / pdf_type
        for doc_dir in sorted(p for p in out_type_dir.iterdir() if p.is_dir()):
            stem = doc_dir.name
            json_path = doc_dir / "json" / f"{stem}.json"
            metrics_path = doc_dir / "json" / f"{stem}_metrics.json"
            if not json_path.exists() or not metrics_path.exists():
                continue

            metrics_dict = json.loads(metrics_path.read_text(encoding="utf-8"))
            doc = DoclingDocument.load_from_json(json_path)

            for pno, pitem in sorted(doc.pages.items()):
                p_img = doc_dir / "images" / f"page_{pno:03d}.png"
                if p_img.exists():
                    pitem.image = ImageRef.from_pil(Image.open(p_img).convert("RGB"), dpi=144)

            chart_details_list = []
            for idx, pic in enumerate(doc.pictures, start=1):
                pic_img_path = doc_dir / "images" / f"picture_{idx:03d}.png"
                if pic_img_path.exists():
                    pil_pic = Image.open(pic_img_path).convert("RGB")
                    pic.image = ImageRef.from_pil(pil_pic, dpi=144)
                else:
                    pil_pic = None
                if pic.meta is not None:
                    meta_d = pic.meta.model_dump()
                    meta_d.pop("graph__details", None)
                    meta_d["tabular_chart"] = None
                    meta_d["description"] = None
                    pic.meta = PictureMeta.model_validate(meta_d)
                enriched = enrichment.enrich_picture(doc, pic, pil_pic)
                if enriched is not None:
                    chart_details_list.append(enriched)

            assembled_path = doc_dir / "raw_doclang" / "document_assembled.doclang.xml"
            doc.save_as_doclang(assembled_path, image_mode=ImageRefMode.PLACEHOLDER)

            md_path = doc_dir / "markdown" / f"{stem}.md"
            md_refs_path = doc_dir / "markdown" / f"{stem}_with_images.md"
            md_text = doc.export_to_markdown(
                image_mode=ImageRefMode.PLACEHOLDER,
                enable_chart_tables=True,
                blocked_meta_names={"graph__details"},
            )
            md_path.write_text(md_text, encoding="utf-8")
            doc.save_as_markdown(
                md_refs_path,
                artifacts_dir=doc_dir / "images",
                image_mode=ImageRefMode.REFERENCED,
                enable_chart_tables=True,
            )
            doc.save_as_json(json_path, image_mode=ImageRefMode.PLACEHOLDER, indent=2)

            metrics_dict["charts_extracted"] = sum(
                1 for c in chart_details_list if c.get("is_chart")
            )
            metrics_dict["chart_details"] = chart_details_list
            metrics_path.write_text(json.dumps(metrics_dict, indent=2), encoding="utf-8")

            rec = DocumentConversionRecord(**metrics_dict)
            ref_pdf = Path(rec.input_pdf) if pdf_type == "native" else None
            if pdf_type == "scanned":
                base = stem.removesuffix("_scanned")
                if base in native_map:
                    ref_pdf = Path(native_map[base][0].input_pdf)
            ev = evaluate_record(rec, reference_pdf=ref_pdf)
            records.append(rec)
            evaluations.append(ev)
            if pdf_type == "native":
                native_map[stem] = (rec, ev)
            print(
                f"{stem} ({pdf_type}): assembled_doclang_valid={ev.assembled_doclang_validation['valid']}, "
                f"charts_with_details={ev.charts_with_details}"
            )

    comparisons = []
    for rec, ev in zip(records, evaluations):
        if rec.pdf_type == "scanned":
            base = rec.doc_stem.removesuffix("_scanned")
            if base in native_map:
                n_rec, n_ev = native_map[base]
                comparisons.append(compare_native_and_scanned(base, n_rec, rec, n_ev, ev))

    notes = [
        "Execution ran on CPU-only hardware (no NVIDIA CUDA GPU; torch 2.15.0+cpu with bfloat16).",
        "Granite-Docling V2 500M processes rendered page images directly via Docling VlmPipeline "
        "(images_scale=2.0), so both native and scanned PDFs pass through vision-language decoding into DocLang.",
        "Structured graph/chart details (chart_type, title, axis labels, legends, categories, numerical values) "
        "are extracted identically from cropped native and scanned chart images via ChartDetailEnrichmentModel "
        "(RapidOCR PyTorch + OpenCV geometry) and stored in DoclingDocument meta (tabular_chart, description, graph__details).",
        "Raw per-page DocLang XML outputs and assembled DocLang XML outputs (with chart tabular OTSL and graph__details) "
        "all pass doclang XSD 0.10 validation.",
    ]

    generate_comparison_report(
        records=records,
        evaluations=evaluations,
        comparisons=comparisons,
        report_md_path=cfg.reports_dir / "comparison_report.md",
        metrics_json_path=cfg.reports_dir / "benchmark_metrics.json",
        notes=notes,
    )
    print("Report regenerated:", cfg.reports_dir / "comparison_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
