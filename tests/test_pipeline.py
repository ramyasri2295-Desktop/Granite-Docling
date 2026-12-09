"""Automated verification tests for Docling v2 + Granite-Docling V2 500M + DocLang."""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from docling.datamodel.pipeline_options import VlmConvertOptions
from docling.datamodel.pipeline_options_vlm_model import ResponseFormat
from transformers import GraniteDoclingForConditionalGeneration

from granite_docling_pipeline.chart_extractor import ChartDetailAnalyzer, ChartDetailEnrichmentModel
from granite_docling_pipeline.cli import build_parser
from granite_docling_pipeline.config import PipelineConfig
from granite_docling_pipeline.converter import GraniteDoclingRunner, save_uploaded_pdf
from granite_docling_pipeline.evaluator import (
    compute_sequence_similarity,
    compute_token_f1,
    compute_token_recall,
    validate_doclang_file,
)
from granite_docling_pipeline.pdf_inspector import inspect_pdf
from granite_docling_pipeline.web_app import create_server


class TestCompatibilityAndConfig(unittest.TestCase):
    """Verify official Docling v2 and Granite-Docling V2 500M compatibility."""

    def test_granite_docling_architecture_available(self) -> None:
        self.assertIsNotNone(GraniteDoclingForConditionalGeneration)

    def test_preset_targets_500m_doclang(self) -> None:
        cfg = PipelineConfig()
        vlm_options = VlmConvertOptions.from_preset(cfg.model_preset)
        self.assertEqual(vlm_options.model_spec.default_repo_id, "ibm-granite/granite-docling-v2-500m")
        self.assertEqual(vlm_options.model_spec.response_format, ResponseFormat.DOCLANG)
        self.assertNotIn("2b", vlm_options.model_spec.default_repo_id.lower())


class TestEvaluatorMetrics(unittest.TestCase):
    """Verify text and DocLang evaluation helper functions."""

    def test_token_metrics(self) -> None:
        ref = "Quarterly Revenue Table 2025: 120.5M"
        hyp = "Quarterly Revenue Table 2025: 120.5M"
        self.assertEqual(compute_token_f1(ref, hyp), 1.0)
        self.assertEqual(compute_token_recall(ref, hyp), 1.0)
        self.assertEqual(compute_sequence_similarity(ref, hyp), 1.0)

    def test_partial_overlap(self) -> None:
        ref = "alpha beta gamma delta"
        hyp = "alpha beta epsilon"
        self.assertGreater(compute_token_f1(ref, hyp), 0.4)
        self.assertLess(compute_token_f1(ref, hyp), 0.7)


class TestGeneratedPipelineOutputs(unittest.TestCase):
    """Verify input PDFs and generated pipeline artifacts exist and meet invariants."""

    def setUp(self) -> None:
        self.cfg = PipelineConfig()

    def test_inputs_and_outputs_present(self) -> None:
        assert self.cfg.input_dir is not None
        assert self.cfg.output_dir is not None
        native_pdfs = sorted((self.cfg.input_dir / "native").glob("*.pdf"))
        scanned_pdfs = sorted((self.cfg.input_dir / "scanned").glob("*.pdf"))

        if not native_pdfs or not scanned_pdfs:
            self.skipTest("Sample PDFs have not been generated yet.")

        for pdf in native_pdfs:
            info = inspect_pdf(pdf)
            self.assertEqual(info.classification, "native", f"Expected native PDF for {pdf}")
            self.assertGreater(info.total_embedded_chars, 0)
            self._assert_outputs_for_pdf("native", pdf.stem)

        for pdf in scanned_pdfs:
            info = inspect_pdf(pdf)
            self.assertEqual(info.classification, "scanned", f"Expected scanned PDF for {pdf}")
            self.assertEqual(info.total_embedded_chars, 0)
            self._assert_outputs_for_pdf("scanned", pdf.stem)

    def _assert_outputs_for_pdf(self, pdf_type: str, stem: str) -> None:
        assert self.cfg.output_dir is not None
        base = self.cfg.output_dir / pdf_type / stem
        raw_combined = base / "raw_doclang" / "combined_raw_doclang.txt"
        assembled_doclang = base / "raw_doclang" / "document_assembled.doclang.xml"
        md_file = base / "markdown" / f"{stem}.md"
        json_file = base / "json" / f"{stem}.json"
        metrics_file = base / "json" / f"{stem}_metrics.json"

        for path in (raw_combined, assembled_doclang, md_file, json_file, metrics_file):
            self.assertTrue(path.exists(), f"Missing output artifact: {path}")
            self.assertGreater(path.stat().st_size, 0, f"Empty output artifact: {path}")

        metrics = json.loads(metrics_file.read_text(encoding="utf-8"))
        self.assertEqual(metrics["model_repo_id"], "ibm-granite/granite-docling-v2-500m")
        self.assertEqual(metrics["response_format"], "doclang")

        # Validate assembled DocLang XML via official doclang XSD validator
        val_summary = validate_doclang_file(assembled_doclang)
        self.assertTrue(val_summary.valid, f"Assembled DocLang invalid: {val_summary.errors}")


class TestChartDetailExtraction(unittest.TestCase):
    """Verify structured graph extraction on native and scanned chart images."""

    def test_extracts_bar_pie_and_scatter_charts_native_and_scanned(self) -> None:
        from PIL import Image

        cfg = PipelineConfig()
        assert cfg.output_dir is not None
        native_dir = cfg.output_dir / "native" / "sample1_charts_tables" / "images"
        scanned_dir = cfg.output_dir / "scanned" / "sample1_charts_tables_scanned" / "images"
        if not (native_dir / "picture_004.png").exists() or not (scanned_dir / "picture_004.png").exists():
            self.skipTest("Sample cropped chart images not present.")

        analyzer = ChartDetailAnalyzer(use_vlm=False)
        for base_dir in (native_dir, scanned_dir):
            bar_res = analyzer.analyze_picture(
                Image.open(base_dir / "picture_004.png"),
                initial_label="bar_chart",
                caption="Figure 5: Conversion time in seconds per page.",
            )
            self.assertTrue(bar_res["is_chart"])
            self.assertEqual(bar_res["chart_type"], "bar_chart")
            self.assertEqual(bar_res["y_axis_label"], "sec/page")
            self.assertEqual(bar_res["legends"], ["x86 CPU", "M3 Max", "L4 GPU"])
            self.assertEqual(bar_res["categories"], ["Docling", "Marker", "Mineru", "Unstructured"])
            self.assertIsNotNone(bar_res["table_data"])
            self.assertGreater(len(bar_res["table_data"].table_cells), 0)

            pie_res = analyzer.analyze_picture(
                Image.open(base_dir / "picture_001.png"),
                initial_label="pie_chart",
                caption="Figure 2: Dataset categories and sample counts.",
            )
            self.assertEqual(pie_res["chart_type"], "pie_chart")
            self.assertEqual(len(pie_res["panels"]), 2)
            self.assertIn("Annual Reports", pie_res["categories"])

            scatter_res = analyzer.analyze_picture(
                Image.open(base_dir / "picture_002.png"),
                initial_label="scatter_chart",
                caption="Figure 3: Distribution of conversion times.",
            )
            self.assertEqual(scatter_res["chart_type"], "scatter_chart")
            self.assertEqual(scatter_res["x_axis_label"], "Number of pages")
            self.assertEqual(scatter_res["y_axis_label"], "sec")
            self.assertEqual(scatter_res["legends"], ["x86 CPU", "M3 Max", "L4 GPU"])

            # Verify percentages on bar and pie charts
            self.assertIn("percentages", bar_res["panels"][0])
            self.assertGreater(len(bar_res["panels"][0]["percentages"]), 0)
            self.assertIn("percentages", pie_res["panels"][0])
            self.assertGreater(len(pie_res["panels"][0]["percentages"].get("slices", {})), 0)

    def test_extracts_flowchart_and_network_diagram_native_and_scanned(self) -> None:
        from docling_core.types.doc import DoclingDocument
        from PIL import Image

        cfg = PipelineConfig()
        assert cfg.output_dir is not None
        flow_img = (
            cfg.output_dir
            / "native"
            / "native_pdf_with_images_tables_graphs"
            / "images"
            / "picture_001.png"
        )
        net_img = (
            cfg.output_dir
            / "scanned"
            / "sample_scanned_report"
            / "images"
            / "picture_003.png"
        )
        if not flow_img.exists() or not net_img.exists():
            self.skipTest("Sample diagram crops not present.")

        analyzer = ChartDetailAnalyzer(use_vlm=False)
        flow_res = analyzer.analyze_picture(Image.open(flow_img), initial_label="flow_chart")
        self.assertTrue(flow_res["is_diagram"])
        self.assertEqual(flow_res["diagram_type"], "flow_chart")
        flow_texts = [n["node_text"] for n in flow_res["nodes"]]
        self.assertIn("Residential areas", flow_texts)
        self.assertIn("Feeder bus", flow_texts)
        self.assertIn("Metro station", flow_texts)
        self.assertGreaterEqual(len(flow_res["connections"]), 3)
        self.assertTrue(any(c["directed"] for c in flow_res["connections"]))

        net_res = analyzer.analyze_picture(Image.open(net_img), initial_label="other")
        self.assertTrue(net_res["is_diagram"])
        self.assertGreaterEqual(len(net_res["nodes"]), 6)
        self.assertGreaterEqual(len(net_res["connections"]), 7)
        self.assertGreater(len(net_res["relationships"]), 0)

        # Verify DocLang XSD validity & JSON metadata for diagram enrichment
        doc = DoclingDocument(name="diagram_test")
        pic = doc.add_picture()
        model = ChartDetailEnrichmentModel(use_vlm=False)
        details = model.enrich_picture(doc, pic, Image.open(flow_img))
        self.assertIsNotNone(details)
        assert details is not None
        self.assertTrue(details["is_diagram"])
        self.assertGreater(len(details["nodes"]), 0)
        self.assertGreater(len(details["connections"]), 0)

        doclang_xml = doc.export_to_doclang()
        self.assertIn("<graph__details>", doclang_xml)
        self.assertIn("<connections>", doclang_xml)
        self.assertIn("<relationships>", doclang_xml)

        with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as f:
            f.write(doclang_xml)
            tmp_xml = Path(f.name)
        try:
            val = validate_doclang_file(tmp_xml)
            self.assertTrue(val.valid, f"Enriched diagram DocLang invalid: {val.errors}")
        finally:
            tmp_xml.unlink(missing_ok=True)

    def test_vlm_env_config_and_general_image_fusion(self) -> None:
        from PIL import Image
        from granite_docling_pipeline.vision_vlm import VlmConfig

        with patch.dict(
            "os.environ",
            {"GOOGLE_API_KEY": "test-key-from-env", "GEMINI_MODEL": "gemini-3.5-flash-lite"},
            clear=False,
        ):
            vcfg = VlmConfig.from_env()
            self.assertTrue(vcfg.is_configured)
            self.assertEqual(vcfg.api_key, "test-key-from-env")
            self.assertEqual(vcfg.model_name, "gemini-3.5-flash-lite")

        cfg = PipelineConfig()
        assert cfg.output_dir is not None
        road_img = cfg.output_dir / "scanned" / "sample_scanned_report" / "images" / "picture_001.png"
        if not road_img.exists():
            self.skipTest("Sample general image crop not present.")

        analyzer = ChartDetailAnalyzer(use_vlm=True)
        mock_vlm_payload = {
            "kind": "general_image",
            "subtype": "illustration",
            "confidence": 0.94,
            "title": None,
            "description": "Two-lane access road with roadside trees.",
            "visual_elements": [
                {"element": "two-lane road", "role": "foreground", "confidence": 0.95},
                {"element": "trees", "role": "roadside", "confidence": 0.9},
            ],
            "extracted_text": [],
            "notes": [],
        }
        with patch.object(analyzer, "_vlm") as mock_vlm:
            mock_vlm.is_available = True
            mock_vlm.analyze_image.return_value = mock_vlm_payload
            res = analyzer.analyze_picture(Image.open(road_img), initial_label="illustration")
            self.assertTrue(res["is_general_image"])
            self.assertFalse(res["is_chart"])
            self.assertFalse(res["is_diagram"])
            self.assertEqual(res["description"], "Two-lane access road with roadside trees.")
            self.assertEqual(len(res["visual_elements"]), 2)
            self.assertIn("gemini_vlm", res["extraction_sources"])
            self.assertEqual(res["confidence"], 0.94)

    def test_enrichment_serializes_valid_doclang_markdown_json(self) -> None:
        from docling_core.types.doc import DoclingDocument
        from PIL import Image

        cfg = PipelineConfig()
        assert cfg.output_dir is not None
        bar_img = cfg.output_dir / "native" / "sample1_charts_tables" / "images" / "picture_004.png"
        if not bar_img.exists():
            self.skipTest("Sample cropped bar chart not present.")

        doc = DoclingDocument(name="chart_test")
        cap = doc.add_text(label="caption", text="Figure 5: Conversion time by asset.")
        pic = doc.add_picture(caption=cap)
        model = ChartDetailEnrichmentModel()
        details = model.enrich_picture(doc, pic, Image.open(bar_img))
        self.assertIsNotNone(details)
        assert details is not None
        self.assertTrue(details["is_chart"])

        doclang_xml = doc.export_to_doclang()
        self.assertIn("<tabular>", doclang_xml)
        self.assertIn("<graph__details>", doclang_xml)

        md = doc.export_to_markdown(enable_chart_tables=True, blocked_meta_names={"graph__details"})
        self.assertIn("Chart Type: bar_chart", md)
        self.assertIn("x86 CPU", md)
        self.assertIn("16.34", md)
        self.assertIn("Docling", md)

        with tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False, encoding="utf-8") as f:
            f.write(doclang_xml)
            tmp_xml = Path(f.name)
        try:
            val = validate_doclang_file(tmp_xml)
            self.assertTrue(val.valid, f"Enriched chart DocLang invalid: {val.errors}")
        finally:
            tmp_xml.unlink(missing_ok=True)


class TestUploadAndAutoDetection(unittest.TestCase):
    """Verify direct PDF upload, native/scanned auto-detection, CLI, and web API."""

    def test_cli_defaults_to_auto_and_has_pick_serve(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["convert", "some_file.pdf"])
        self.assertEqual(args.type, "auto")
        pick_args = parser.parse_args(["pick"])
        self.assertEqual(pick_args.command, "pick")
        serve_args = parser.parse_args(["serve", "--port", "9000", "--no-browser"])
        self.assertEqual(serve_args.port, 9000)
        self.assertTrue(serve_args.no_browser)

    def test_save_uploaded_pdf_routes_native_and_scanned(self) -> None:
        prod_cfg = PipelineConfig()
        assert prod_cfg.input_dir is not None
        native_sample = prod_cfg.input_dir / "native" / "sample2_arch_layout.pdf"
        scanned_sample = prod_cfg.input_dir / "scanned" / "sample2_arch_layout_scanned.pdf"
        if not native_sample.exists() or not scanned_sample.exists():
            self.skipTest("Sample PDFs not present.")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            cfg = PipelineConfig(
                project_root=tmp_root,
                hf_cache_dir=prod_cfg.hf_cache_dir,
            )
            cfg.ensure_directories()

            saved_nat, info_nat = save_uploaded_pdf(
                "My Report (final).pdf", native_sample.read_bytes(), cfg
            )
            self.assertEqual(info_nat.classification, "native")
            self.assertEqual(saved_nat.parent.name, "native")
            self.assertTrue(saved_nat.exists())

            saved_scn, info_scn = save_uploaded_pdf(
                "Scanned Form.pdf", scanned_sample.read_bytes(), cfg
            )
            self.assertEqual(info_scn.classification, "scanned")
            self.assertEqual(saved_scn.parent.name, "scanned")
            self.assertTrue(saved_scn.exists())

            with self.assertRaises(ValueError):
                save_uploaded_pdf("bad.pdf", b"not a pdf", cfg)

    def test_process_auto_pdf_routes_pipeline_options(self) -> None:
        prod_cfg = PipelineConfig()
        assert prod_cfg.input_dir is not None
        native_sample = prod_cfg.input_dir / "native" / "sample2_arch_layout.pdf"
        scanned_sample = prod_cfg.input_dir / "scanned" / "sample2_arch_layout_scanned.pdf"
        if not native_sample.exists() or not scanned_sample.exists():
            self.skipTest("Sample PDFs not present.")

        with tempfile.TemporaryDirectory() as tmp:
            cfg = PipelineConfig(project_root=Path(tmp), hf_cache_dir=prod_cfg.hf_cache_dir)
            runner = GraniteDoclingRunner(cfg)

            with patch.object(runner, "process_pdf", return_value="OK") as mock_proc:
                res_nat = runner.process_auto_pdf(
                    native_sample, force_backend_text_for_native=True
                )
                self.assertEqual(res_nat, "OK")
                call_args = mock_proc.call_args
                self.assertEqual(call_args.args[1], "native")
                self.assertTrue(call_args.kwargs["force_backend_text"])

                res_scn = runner.process_auto_pdf(
                    scanned_sample, force_backend_text_for_native=True
                )
                self.assertEqual(res_scn, "OK")
                call_args = mock_proc.call_args
                self.assertEqual(call_args.args[1], "scanned")
                self.assertFalse(call_args.kwargs["force_backend_text"])

    def test_web_upload_server_endpoints(self) -> None:
        prod_cfg = PipelineConfig()
        assert prod_cfg.input_dir is not None
        native_sample = prod_cfg.input_dir / "native" / "sample2_arch_layout.pdf"
        scanned_sample = prod_cfg.input_dir / "scanned" / "sample2_arch_layout_scanned.pdf"
        if not native_sample.exists() or not scanned_sample.exists():
            self.skipTest("Sample PDFs not present.")

        with tempfile.TemporaryDirectory() as tmp:
            cfg = PipelineConfig(project_root=Path(tmp), hf_cache_dir=prod_cfg.hf_cache_dir)
            server, _manager = create_server(cfg, host="127.0.0.1", port=0)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    html = resp.read().decode("utf-8")
                    self.assertIn("Granite-Docling V2 500M", html)

                for sample, expected in [(native_sample, "native"), (scanned_sample, "scanned")]:
                    req = urllib.request.Request(
                        f"http://127.0.0.1:{port}/api/inspect",
                        data=sample.read_bytes(),
                        headers={"Content-Type": "application/pdf", "X-Filename": sample.name},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as resp:
                        self.assertEqual(resp.status, 200)
                        body = json.loads(resp.read().decode("utf-8"))
                        self.assertEqual(body["classification"], expected)

                # Reject path traversal on /api/artifact
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(
                        f"http://127.0.0.1:{port}/api/artifact?path=../../requirements.txt",
                        timeout=5,
                    )
                self.assertEqual(ctx.exception.code, 404)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
