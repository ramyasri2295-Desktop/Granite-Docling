"""Command-line interface for running Docling v2 + Granite-Docling V2 500M."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import PipelineConfig, setup_logging
from .pdf_inspector import inspect_pdf


def _select_pdf_with_dialog() -> Path | None:
    """Open a native file picker dialog so the user can choose a PDF directly."""
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askopenfilename(
            title="Select a PDF file (native or scanned)",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
        )
    finally:
        root.destroy()
    return Path(selected) if selected else None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="granite-docling-cli",
        description="Process native and scanned PDFs with Docling v2 and Granite-Docling V2 500M.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    inspect_cmd = sub.add_parser("inspect", help="Inspect a PDF for text layer vs scanned pages.")
    inspect_cmd.add_argument("pdf", type=Path, help="Path to PDF file")

    convert_cmd = sub.add_parser(
        "convert",
        help="Convert any PDF using Granite-Docling V2 500M (auto-detects native vs scanned by default).",
    )
    convert_cmd.add_argument("pdf", type=Path, help="Path to input PDF")
    convert_cmd.add_argument(
        "--type",
        choices=["auto", "native", "scanned"],
        default="auto",
        help="PDF type (default: auto-detect native vs scanned)",
    )
    convert_cmd.add_argument("--stem", type=str, default=None, help="Optional output stem name")
    convert_cmd.add_argument(
        "--no-copy-input",
        action="store_true",
        help="Do not copy external PDFs into data/input/ when auto-detecting",
    )
    convert_cmd.add_argument(
        "--force-backend-text",
        action="store_true",
        help="For native PDFs, overwrite VLM text items with embedded PDF text stream",
    )

    pick_cmd = sub.add_parser(
        "pick",
        help="Open a file dialog to select any PDF, auto-detect native vs scanned, and process it.",
    )
    pick_cmd.add_argument("--no-copy-input", action="store_true")
    pick_cmd.add_argument("--force-backend-text", action="store_true")

    serve_cmd = sub.add_parser(
        "serve",
        help="Start the local browser upload UI for drag-and-drop PDF processing.",
    )
    serve_cmd.add_argument("--host", default="127.0.0.1")
    serve_cmd.add_argument("--port", type=int, default=8000)
    serve_cmd.add_argument("--no-browser", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config = PipelineConfig()
    config.ensure_directories()
    assert config.logs_dir is not None
    setup_logging(config.logs_dir)

    if args.command == "inspect":
        info = inspect_pdf(args.pdf)
        print(json.dumps(info.to_dict(), indent=2))
        return 0

    if args.command == "serve":
        from .web_app import serve_upload_ui

        serve_upload_ui(
            config,
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
        )
        return 0

    if args.command == "pick":
        selected_pdf = _select_pdf_with_dialog()
        if selected_pdf is None:
            print("No PDF file selected.")
            return 1
        from .converter import GraniteDoclingRunner
        from .evaluator import evaluate_record

        runner = GraniteDoclingRunner(config)
        record = runner.process_auto_pdf(
            selected_pdf,
            store_in_input=not args.no_copy_input,
            force_backend_text_for_native=args.force_backend_text,
        )
        ref_pdf = Path(record.input_pdf) if record.pdf_type == "native" else None
        evaluation = evaluate_record(record, reference_pdf=ref_pdf)
        print(
            json.dumps(
                {"record": record.to_dict(), "evaluation": evaluation.to_dict()},
                indent=2,
            )
        )
        return 0

    if args.command == "convert":
        from .converter import GraniteDoclingRunner
        from .evaluator import evaluate_record

        runner = GraniteDoclingRunner(config)
        if args.type == "auto":
            record = runner.process_auto_pdf(
                args.pdf,
                doc_stem=args.stem,
                store_in_input=not args.no_copy_input,
                force_backend_text_for_native=args.force_backend_text,
            )
        else:
            use_backend_text = bool(args.force_backend_text and args.type == "native")
            record = runner.process_pdf(
                args.pdf,
                args.type,
                doc_stem=args.stem,
                force_backend_text=use_backend_text,
            )
        ref_pdf = Path(record.input_pdf) if record.pdf_type == "native" else None
        evaluation = evaluate_record(record, reference_pdf=ref_pdf)
        print(
            json.dumps(
                {"record": record.to_dict(), "evaluation": evaluation.to_dict()},
                indent=2,
            )
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
