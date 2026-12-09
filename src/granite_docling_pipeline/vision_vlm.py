"""Vision-Language Model (VLM) analyzer for charts, diagrams, and general images.

Loads API credentials and model configuration exclusively from environment
variables (including `.env` via python-dotenv) so no keys or model names are
hardcoded in source code.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from PIL import Image

logger = logging.getLogger(__name__)

_GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def _load_env_if_present() -> None:
    """Load `.env` from the workspace root if present without overriding env vars."""
    project_root = Path(__file__).resolve().parents[2]
    env_path = project_root / ".env"
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=False)
    else:
        load_dotenv(override=False)


@dataclass(frozen=True)
class VlmConfig:
    """Runtime configuration resolved from environment variables."""

    api_key: str | None
    model_name: str | None
    timeout_sec: float = 45.0

    @classmethod
    def from_env(cls) -> "VlmConfig":
        _load_env_if_present()
        api_key = (os.getenv("GOOGLE_API_KEY") or "").strip() or None
        model_name = (os.getenv("GEMINI_MODEL") or "").strip() or None
        return cls(api_key=api_key, model_name=model_name)

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model_name)


_ANALYSIS_PROMPT = """Analyze the provided document figure image carefully.
You are given grounding context from Granite-Docling V2 500M, RapidOCR, and OpenCV geometry.
Use both the image pixels and the OCR/geometry context to produce an accurate, structured JSON result.

STRICT RULES:
1. Never invent, guess, or fabricate unreadable or missing numbers, labels, categories, or connections.
2. If a field is not present or is unclear, use null (or empty list) and lower the confidence score.
3. Classify `kind` as exactly one of: "chart", "diagram", or "general_image".
4. For charts/graphs: extract `subtype` (e.g., bar_chart, stacked_bar_chart, pie_chart, line_chart, scatter_chart, box_plot, horizontal_bar_chart, heatmap), `title`, `x_axis_label`, `y_axis_label`, `legends`, `categories`, numerical `point_value` and `percentage` per series/category, and `confidence`.
5. For diagrams/flowcharts/network graphs: extract `subtype` (e.g., flow_chart, network_diagram, architecture_diagram, block_diagram), `shapes` (shape_type + text), `nodes` (node_id, node_text, node_shape, confidence), `connections` (source_id, source_text, target_id, target_text, directed, relation, connector_type, confidence), `relationships` (human-readable strings), and `extracted_text`.
6. For general images/photographs/illustrations: provide a concise, factual `description`, list `visual_elements` (element, role, confidence), and any `extracted_text`.

Return ONLY valid JSON matching this exact schema:
{
  "kind": "chart | diagram | general_image",
  "subtype": "string",
  "confidence": 0.0,
  "title": "string or null",
  "description": "string",
  "x_axis_label": "string or null",
  "y_axis_label": "string or null",
  "legends": ["string"],
  "categories": ["string"],
  "data_series": [
    {
      "series_name": "string",
      "points": [
        {
          "point_label": "string",
          "point_value": 0.0,
          "percentage": 0.0,
          "confidence": 0.0
        }
      ]
    }
  ],
  "shapes": [
    {"shape_type": "string", "text": "string"}
  ],
  "nodes": [
    {"node_id": "N1", "node_text": "string", "node_shape": "box|circle|diamond|icon|text", "confidence": 0.0}
  ],
  "connections": [
    {
      "source_id": "N1",
      "source_text": "string",
      "target_id": "N2",
      "target_text": "string",
      "directed": true,
      "relation": "leads_to|connected_to|contains|depends_on",
      "connector_type": "arrow|line|chevron",
      "confidence": 0.0
    }
  ],
  "relationships": ["string"],
  "visual_elements": [
    {"element": "string", "role": "string", "confidence": 0.0}
  ],
  "extracted_text": ["string"],
  "notes": ["string"]
}
"""


class GeminiVisionAnalyzer:
    """Calls the configured Gemini vision-capable model via REST API."""

    def __init__(self, config: VlmConfig | None = None) -> None:
        self.config = config or VlmConfig.from_env()

    @property
    def is_available(self) -> bool:
        return self.config.is_configured

    def _encode_image_png_b64(self, image: Image.Image) -> str:
        buf = io.BytesIO()
        rgb = image.convert("RGB")
        # Keep resolution sharp enough for small chart/diagram text while bounding payload size
        max_dim = max(rgb.size)
        if max_dim > 1800:
            scale = 1800.0 / max_dim
            rgb = rgb.resize(
                (max(1, int(rgb.width * scale)), max(1, int(rgb.height * scale))),
                Image.Resampling.LANCZOS,
            )
        rgb.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def analyze_image(
        self,
        image: Image.Image,
        *,
        initial_label: str | None = None,
        caption: str | None = None,
        ocr_detections: list[dict[str, Any]] | None = None,
        cv_summary: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Analyze a cropped PictureItem image using the configured Gemini VLM."""
        if not self.is_available:
            return None

        assert self.config.api_key is not None
        assert self.config.model_name is not None

        context_payload = {
            "granite_initial_label": initial_label,
            "caption": caption,
            "rapidocr_detections": (ocr_detections or [])[:60],
            "opencv_geometry_summary": cv_summary or {},
        }
        prompt_text = (
            f"{_ANALYSIS_PROMPT}\n\n"
            f"Grounding context (JSON):\n{json.dumps(context_payload, ensure_ascii=False)}"
        )

        img_b64 = self._encode_image_png_b64(image)
        url = f"{_GEMINI_API_BASE}/{self.config.model_name}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.config.api_key,
        }
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt_text},
                        {
                            "inline_data": {
                                "mime_type": "image/png",
                                "data": img_b64,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }

        last_err: str | None = None
        for attempt in range(2):
            try:
                resp = requests.post(
                    url,
                    headers=headers,
                    json=body,
                    timeout=self.config.timeout_sec,
                )
                if resp.status_code in {429, 503} and attempt == 0:
                    time.sleep(1.5)
                    continue
                if resp.status_code != 200:
                    last_err = f"HTTP {resp.status_code}: {resp.text[:300]}"
                    break

                payload = resp.json()
                candidates = payload.get("candidates") or []
                if not candidates:
                    last_err = "Empty candidates in Gemini response"
                    break
                parts = (candidates[0].get("content") or {}).get("parts") or []
                raw_text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
                if not raw_text:
                    last_err = "Empty text part in Gemini response"
                    break
                parsed = json.loads(raw_text)
                if isinstance(parsed, dict):
                    parsed["_vlm_model"] = self.config.model_name
                    return parsed
                last_err = f"Expected JSON object, got {type(parsed).__name__}"
                break
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                if attempt == 0:
                    time.sleep(0.8)
                    continue

        if last_err:
            logger.warning(
                "Gemini VLM analysis skipped/failed for model=%s: %s",
                self.config.model_name,
                last_err,
            )
        return None
