"""Launch the local browser PDF upload UI for Docling v2 + Granite-Docling V2 500M."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from granite_docling_pipeline.config import PipelineConfig, setup_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the local PDF upload Web UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    config = PipelineConfig()
    config.ensure_directories()
    assert config.logs_dir is not None
    setup_logging(config.logs_dir)

    from granite_docling_pipeline.web_app import serve_upload_ui

    serve_upload_ui(
        config,
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
