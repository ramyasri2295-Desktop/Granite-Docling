"""Configuration and logging utilities for the Granite-Docling V2 500M pipeline."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path


def get_project_root() -> Path:
    """Return the root directory of the project."""
    return Path(__file__).resolve().parents[2]


@dataclass
class PipelineConfig:
    """Configuration for Docling v2 + Granite-Docling V2 500M document processing."""

    project_root: Path = field(default_factory=get_project_root)
    model_preset: str = "granite_docling_v2_500m"
    expected_repo_id: str = "ibm-granite/granite-docling-v2-500m"
    images_scale: float = 2.0
    generate_page_images: bool = True
    generate_picture_images: bool = True
    extract_graph_details: bool = True
    use_vlm_enrichment: bool = True
    num_threads: int = 8
    document_timeout: float | None = None
    hf_cache_dir: Path | None = None
    input_dir: Path | None = None
    output_dir: Path | None = None
    reports_dir: Path | None = None
    logs_dir: Path | None = None

    def __post_init__(self) -> None:
        if self.hf_cache_dir is None:
            self.hf_cache_dir = self.project_root / ".cache" / "huggingface"
        if self.input_dir is None:
            self.input_dir = self.project_root / "data" / "input"
        if self.output_dir is None:
            self.output_dir = self.project_root / "data" / "output"
        if self.reports_dir is None:
            self.reports_dir = self.project_root / "reports"
        if self.logs_dir is None:
            self.logs_dir = self.project_root / "logs"

    def ensure_directories(self) -> None:
        """Create required project directories and configure Hugging Face cache."""
        assert self.hf_cache_dir is not None
        assert self.input_dir is not None
        assert self.output_dir is not None
        assert self.reports_dir is not None
        assert self.logs_dir is not None

        for directory in (
            self.hf_cache_dir,
            self.input_dir / "native",
            self.input_dir / "scanned",
            self.output_dir / "native",
            self.output_dir / "scanned",
            self.reports_dir,
            self.logs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

        os.environ.setdefault("HF_HOME", str(self.hf_cache_dir))
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def setup_logging(logs_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure root and package logging with file and stream handlers."""
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "pipeline.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Avoid duplicate handlers on repeated setup calls
    if not any(isinstance(h, logging.FileHandler) and Path(h.baseFilename) == log_file for h in root_logger.handlers):
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler) for h in root_logger.handlers):
        stream_handler = logging.StreamHandler()
        stream_handler.setLevel(level)
        stream_handler.setFormatter(formatter)
        root_logger.addHandler(stream_handler)

    return logging.getLogger("granite_docling_pipeline")
