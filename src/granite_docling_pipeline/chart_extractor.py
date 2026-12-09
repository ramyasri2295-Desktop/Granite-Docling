"""Graph and chart detail extraction for Docling v2 PictureItems (native & scanned PDFs).

Combines Granite-Docling V2 500M's picture localization, classification, and captions
with RapidOCR (PyTorch backend) and OpenCV visual geometry analysis on cropped chart
images so both native and scanned PDFs yield structured chart metadata:
- chart_type
- title
- x_axis_label / y_axis_label
- legends
- categories
- numerical_values (structured series + TableData for DocLang, Markdown, and JSON)
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable

import cv2
import numpy as np
from docling.datamodel.base_models import ItemAndImageEnrichmentElement
from docling.datamodel.progress import EnrichmentStep
from docling.models.base_model import BaseItemAndImageEnrichmentModel
from docling_core.types.doc import (
    DescriptionMetaField,
    DoclingDocument,
    NodeItem,
    PictureClassificationLabel,
    PictureClassificationMetaField,
    PictureClassificationPrediction,
    PictureItem,
    PictureMeta,
    TableCell,
    TableData,
    TabularChartMetaField,
)
from PIL import Image
from rapidocr import EngineType, RapidOCR

from .vision_vlm import GeminiVisionAnalyzer

logger = logging.getLogger(__name__)

CHART_CLASS_LABELS = {
    PictureClassificationLabel.BAR_CHART.value,
    PictureClassificationLabel.STACKED_BAR_CHART.value,
    PictureClassificationLabel.PIE_CHART.value,
    PictureClassificationLabel.LINE_CHART.value,
    PictureClassificationLabel.SCATTER_CHART.value,
    PictureClassificationLabel.HEATMAP.value,
    PictureClassificationLabel.BOX_PLOT.value
    if hasattr(PictureClassificationLabel, "BOX_PLOT")
    else "box_plot",
}


@dataclass
class OcrBox:
    """Single OCR text detection inside a cropped chart image."""

    text: str
    score: float
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def cx(self) -> float:
        return 0.5 * (self.x0 + self.x1)

    @property
    def cy(self) -> float:
        return 0.5 * (self.y0 + self.y1)

    @property
    def width(self) -> float:
        return max(1.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(1.0, self.y1 - self.y0)


@dataclass
class AxisScale:
    """Calibrated mapping from pixel coordinate to numeric value."""

    is_log10: bool
    slope: float
    intercept: float
    ticks: list[tuple[float, float]] = field(default_factory=list)

    def pixel_to_value(self, px: float) -> float:
        raw = self.slope * px + self.intercept
        if self.is_log10:
            raw = max(-12.0, min(12.0, raw))
            return float(10.0 ** raw)
        return float(raw)


@dataclass
class ChartPanelDetails:
    """Structured data extracted from one chart or subplot panel."""

    chart_type: str
    title: str | None = None
    x_axis_label: str | None = None
    y_axis_label: str | None = None
    legends: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    series: dict[str, dict[str, Any]] = field(default_factory=dict)
    percentages: dict[str, dict[str, float]] = field(default_factory=dict)
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _get_caption_text(doc: DoclingDocument, item: PictureItem) -> str | None:
    """Resolve the text caption attached to a PictureItem, if any."""
    parts: list[str] = []
    for ref in item.captions:
        try:
            cap_item = ref.resolve(doc)
            txt = getattr(cap_item, "text", None)
            if txt and str(txt).strip():
                parts.append(str(txt).strip())
        except Exception:
            continue
    return " ".join(parts).strip() or None


def _get_doclang_child_texts(doc: DoclingDocument, item: PictureItem) -> list[str]:
    """Collect any text items nested inside PictureItem by Granite-Docling V2 500M."""
    caption_refs = {c.cref for c in item.captions}
    texts: list[str] = []
    for child_ref in item.children:
        if child_ref.cref in caption_refs:
            continue
        try:
            child = child_ref.resolve(doc)
            txt = getattr(child, "text", None)
            if txt and str(txt).strip():
                texts.append(str(txt).strip())
        except Exception:
            continue
    return texts


def _clean_caption_title(caption: str | None) -> str | None:
    """Extract a clean title string from a figure caption such as 'Figure 4: ...'."""
    if not caption:
        return None
    cleaned = re.sub(
        r"^\s*(?:Figure|Fig\.?)\s*\d+\s*[:.\-]\s*", "", caption, flags=re.IGNORECASE
    ).strip()
    if len(cleaned) > 160:
        first_sentence = cleaned.split(".")[0].strip()
        return first_sentence or cleaned[:160]
    return cleaned or caption


def _parse_numeric_token(text: str) -> tuple[float | None, bool]:
    """Parse a tick label string into (numeric_value, is_explicit_power_of_10)."""
    raw = text.strip().replace(",", "").replace(" ", "").rstrip("%")

    # Detect Unicode superscript powers (e.g. '10⁻1', '10⁻2', '10¹', '10²') BEFORE flattening
    sup_map = str.maketrans("−⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹", "--+0123456789")
    m_sup = re.fullmatch(r"10([−⁻⁺⁰¹²³⁴⁵⁶⁷⁸⁹]+[+-]?\d*)", raw)
    if m_sup:
        exp_str = m_sup.group(1).translate(sup_map)
        if re.fullmatch(r"[+-]?\d+", exp_str):
            try:
                return float(10.0 ** int(exp_str)), True
            except Exception:
                return None, False

    s = raw.translate(sup_map)

    # Match 10^k, 10^{k}, 10^{k (missing closing brace), or 10-1 / 10-2
    m_pow = re.fullmatch(r"10\^\{?([+-]?\d+)\}?", s) or re.fullmatch(r"10(-\d+)", s)
    if m_pow:
        try:
            return float(10.0 ** int(m_pow.group(1))), True
        except Exception:
            return None, False

    m_num = re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s)
    if m_num:
        try:
            return float(s), False
        except Exception:
            return None, False
    return None, False


def _normalize_log_ticks(
    raw_ticks: list[tuple[float, str]],
) -> tuple[list[tuple[float, float]], bool]:
    """Convert raw (pixel, text) ticks into numeric ticks, handling OCR'd '10^k' -> '10k'."""
    parsed: list[tuple[float, str, float | None, bool]] = []
    for px, txt in raw_ticks:
        val, is_pow = _parse_numeric_token(txt)
        if val is not None:
            parsed.append((px, txt.strip(), val, is_pow))

    has_explicit_pow = any(is_pow for _, _, _, is_pow in parsed)
    if not has_explicit_pow:
        vals = [v for _, _, v, _ in parsed if v is not None]
        if len(vals) >= 3 and all(re.fullmatch(r"10[+-]?\d", t) for _, t, _, _ in parsed):
            has_explicit_pow = True

    out: list[tuple[float, float]] = []
    for px, txt, val, is_pow in parsed:
        assert val is not None
        if has_explicit_pow and not is_pow:
            s = txt.replace(" ", "").replace("−", "-").replace("⁻", "-")
            m = re.fullmatch(r"10([+-]?\d)", s)
            if m:
                val = float(10.0 ** int(m.group(1)))
        out.append((px, val))
    return out, has_explicit_pow


def _fit_axis_scale(ticks: list[tuple[float, float]], *, is_log10: bool) -> AxisScale | None:
    """Fit a linear or log10 scale from (pixel_coord, numeric_value) ticks."""
    usable: list[tuple[float, float]] = []
    for px, val in ticks:
        if is_log10:
            if val <= 0:
                continue
            usable.append((px, math.log10(val)))
        else:
            usable.append((px, val))

    if len(usable) < 2:
        return None

    xs = np.array([p for p, _ in usable], dtype=np.float64)
    ys = np.array([v for _, v in usable], dtype=np.float64)
    if np.ptp(xs) < 1e-3:
        return None

    slope, intercept = np.polyfit(xs, ys, 1)
    if len(usable) >= 4:
        res = np.abs(ys - (slope * xs + intercept))
        med = float(np.median(res))
        if np.max(res) > max(0.25, 3.0 * med):
            keep = res < np.max(res)
            if np.sum(keep) >= 2:
                slope, intercept = np.polyfit(xs[keep], ys[keep], 1)

    return AxisScale(
        is_log10=is_log10,
        slope=float(slope),
        intercept=float(intercept),
        ticks=[(float(px), float(v)) for px, v in ticks],
    )


def _format_num(val: float) -> str:
    """Format extracted numeric values compactly for tables and JSON."""
    if not math.isfinite(val):
        return ""
    if abs(val) >= 100:
        return f"{val:.1f}".rstrip("0").rstrip(".")
    if abs(val) >= 10:
        return f"{val:.2f}".rstrip("0").rstrip(".")
    if abs(val) >= 0.1:
        return f"{val:.2f}".rstrip("0").rstrip(".")
    return f"{val:.3g}"


def _detect_plot_boxes(img_bgr: np.ndarray) -> list[tuple[int, int, int, int]]:
    """Detect rectangular plot frames (x0, y0, x1, y1) inside a chart image."""
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

    # Axes spines are dark lines (even on slightly compressed scanned JPEG)
    dark = (gray < 145).astype(np.uint8) * 255
    horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(25, w // 10), 1))
    vert_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(25, h // 10)))
    horiz = cv2.morphologyEx(dark, cv2.MORPH_OPEN, horiz_kernel)
    vert = cv2.morphologyEx(dark, cv2.MORPH_OPEN, vert_kernel)
    grid = cv2.bitwise_or(horiz, vert)

    contours, _ = cv2.findContours(grid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    boxes: list[tuple[int, int, int, int]] = []
    min_area = 0.08 * w * h
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw * bh >= min_area and bw >= 0.2 * w and bh >= 0.25 * h:
            boxes.append((x, y, x + bw, y + bh))

    if not boxes:
        edges = cv2.Canny(gray, 40, 140)
        contours2, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours2:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if bw * bh >= min_area and bw >= 0.25 * w and bh >= 0.3 * h:
                boxes.append((x, y, x + bw, y + bh))

    # Deduplicate overlapping boxes (keep outermost enclosing box when one contains another)
    boxes.sort(key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]))
    merged: list[tuple[int, int, int, int]] = []
    for box in boxes:
        x0, y0, x1, y1 = box
        overlapped = False
        for mx0, my0, mx1, my1 in merged:
            ix0, iy0 = max(x0, mx0), max(y0, my0)
            ix1, iy1 = min(x1, mx1), min(y1, my1)
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                area = (x1 - x0) * (y1 - y0)
                if inter > 0.5 * area:
                    overlapped = True
                    break
        if not overlapped:
            merged.append(box)
    merged.sort(key=lambda b: (b[1] // 40, b[0]))
    return merged


def _sample_swatch_color(img_bgr: np.ndarray, box: OcrBox) -> np.ndarray | None:
    """Sample a vibrant colored legend swatch just to the left of a legend text box."""
    h, w = img_bgr.shape[:2]
    sx1 = max(0, int(box.x0) - 2)
    sx0 = max(0, sx1 - max(22, int(box.height * 2.4)))
    sy0 = max(0, int(box.y0) - 2)
    sy1 = min(h, int(box.y1) + 2)
    if sx1 <= sx0 or sy1 <= sy0:
        return None

    patch = img_bgr[sy0:sy1, sx0:sx1]
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    mask = (hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 40)
    if np.sum(mask) < 6:
        return None
    pixels = patch[mask]
    return np.median(pixels, axis=0).astype(np.float64)


def _is_valid_legend_text(ob: OcrBox) -> bool:
    """Filter out vertical axis labels, numbers, and single-char OCR artifacts."""
    txt = ob.text.strip()
    if len(txt) < 2 or len(txt) > 40:
        return False
    # Exclude rotated vertical labels (like y-axis 'sec/page')
    if ob.height > ob.width * 1.15:
        return False
    # Require at least one ASCII letter/digit
    if not re.search(r"[A-Za-z0-9]", txt):
        return False
    val, is_pow = _parse_numeric_token(txt)
    if val is not None or is_pow:
        return False
    return True


def _extract_legends_from_boxes(
    img_bgr: np.ndarray,
    ocr_boxes: list[OcrBox],
    region: tuple[int, int, int, int],
) -> list[tuple[str, np.ndarray]]:
    """Detect legend entries (label, bgr_color) inside/near a chart region."""
    rx0, ry0, rx1, ry1 = region
    candidates: list[tuple[str, np.ndarray, float, float]] = []
    for ob in ocr_boxes:
        if not (rx0 - 20 <= ob.cx <= rx1 + 20 and ry0 - 15 <= ob.cy <= ry1 + 25):
            continue
        if not _is_valid_legend_text(ob):
            continue
        color = _sample_swatch_color(img_bgr, ob)
        if color is not None:
            candidates.append((ob.text.strip(), color, ob.x0, ob.y0))

    candidates.sort(key=lambda c: (round(c[3] / 12.0), c[2]))
    seen: set[str] = set()
    legends: list[tuple[str, np.ndarray]] = []
    for label, color, _, _ in candidates:
        if label not in seen:
            seen.add(label)
            legends.append((label, color))
    return legends


def _color_mask(patch_bgr: np.ndarray, target_bgr: np.ndarray, tol: float = 48.0) -> np.ndarray:
    """Return boolean mask of pixels close in BGR & hue to target_bgr (ignoring grays)."""
    diff = np.linalg.norm(patch_bgr.astype(np.float32) - target_bgr.astype(np.float32), axis=2)
    hsv = cv2.cvtColor(patch_bgr, cv2.COLOR_BGR2HSV)
    return (diff <= tol) & (hsv[:, :, 1] >= 50) & (hsv[:, :, 2] >= 40)


def _infer_distinct_colors(plot_bgr: np.ndarray, max_colors: int = 6) -> list[tuple[str, np.ndarray]]:
    """Fallback color clustering when a chart has no detected legend."""
    hsv = cv2.cvtColor(plot_bgr, cv2.COLOR_BGR2HSV)
    mask = (hsv[:, :, 1] >= 65) & (hsv[:, :, 2] >= 45)
    pixels = plot_bgr[mask]
    if len(pixels) < 50:
        return []
    quant = (pixels // 24) * 24 + 12
    uniq, counts = np.unique(quant, axis=0, return_counts=True)
    order = np.argsort(-counts)
    top_count = int(counts[order[0]])
    chosen: list[np.ndarray] = []
    for idx in order:
        c = uniq[idx].astype(np.float64)
        if counts[idx] < max(30, int(0.08 * top_count)):
            continue
        if all(np.linalg.norm(c - prev) > 85.0 for prev in chosen):
            chosen.append(c)
            if len(chosen) >= max_colors:
                break
    return [(f"Series {i + 1}", c) for i, c in enumerate(chosen)]


def _extract_axes_and_categories(
    ocr_boxes: list[OcrBox],
    plot_box: tuple[int, int, int, int],
    panel_x_bounds: tuple[int, int],
) -> tuple[AxisScale | None, AxisScale | None, str | None, str | None, list[OcrBox]]:
    """Extract Y scale, optional X numeric scale, axis labels, and X category boxes."""
    px0, py0, px1, py1 = plot_box
    panel_left, panel_right = panel_x_bounds

    raw_y_ticks: list[tuple[float, str]] = []
    y_label_candidates: list[OcrBox] = []
    for ob in ocr_boxes:
        if ob.x1 <= px0 + 10 and ob.x0 >= panel_left - 12 and (py0 - 18) <= ob.cy <= (py1 + 18):
            val, is_pow = _parse_numeric_token(ob.text)
            if val is not None or is_pow:
                raw_y_ticks.append((ob.cy, ob.text))
            elif ob.height > ob.width * 1.2 or ob.x1 < px0 - 14:
                y_label_candidates.append(ob)

    y_ticks, y_is_log = _normalize_log_ticks(raw_y_ticks)
    y_scale = _fit_axis_scale(y_ticks, is_log10=y_is_log)
    y_axis_label = (
        " ".join(b.text.strip() for b in sorted(y_label_candidates, key=lambda b: b.cy))
        if y_label_candidates
        else None
    )

    below_boxes = [
        ob
        for ob in ocr_boxes
        if ob.y0 >= py1 - 10 and ob.cx >= px0 - 30 and ob.cx <= min(panel_right + 15, px1 + 30)
    ]
    below_boxes.sort(key=lambda b: (b.y0, b.cx))

    raw_x_ticks: list[tuple[float, str]] = []
    category_boxes: list[OcrBox] = []
    x_label_candidates: list[OcrBox] = []

    if below_boxes:
        first_row_y = below_boxes[0].y0
        for ob in below_boxes:
            val, is_pow = _parse_numeric_token(ob.text)
            if (val is not None or is_pow) and ob.y0 <= py1 + 30:
                raw_x_ticks.append((ob.cx, ob.text))
            elif ob.y0 <= first_row_y + 14:
                category_boxes.append(ob)
            else:
                x_label_candidates.append(ob)

    x_ticks, x_is_log = _normalize_log_ticks(raw_x_ticks)
    x_scale = _fit_axis_scale(x_ticks, is_log10=x_is_log)

    if x_scale is not None and not x_label_candidates and category_boxes:
        x_label_candidates = category_boxes
        category_boxes = []

    category_boxes.sort(key=lambda b: b.cx)
    x_axis_label = (
        " ".join(b.text.strip() for b in sorted(x_label_candidates, key=lambda b: b.cx))
        if x_label_candidates
        else None
    )
    return y_scale, x_scale, x_axis_label, y_axis_label, category_boxes


def _category_anchor_x(cb: OcrBox) -> float:
    """Estimate the x-axis tick anchor for a horizontal or rotated category label.

    Rotated matplotlib labels (typically ~45° counter-clockwise) anchor at their
    top-right corner near ``y0``, whereas upright labels anchor at ``cx``.
    """
    if cb.height > 22 and cb.width > 24:
        return cb.x0 + 0.72 * cb.width
    return cb.cx


def _compute_category_bounds(
    category_boxes: list[OcrBox],
    px0: int,
    pw: int,
) -> tuple[list[str], list[tuple[float, float]]]:
    """Compute horizontal slot boundaries inside a plot frame for each category."""
    if not category_boxes:
        return ["All"], [(0.0, float(pw))]

    categories = [cb.text.strip() for cb in category_boxes]
    n = len(categories)

    # Blend anchor estimate with uniform matplotlib category spacing to resist rotated-bbox drift
    anchors = [_category_anchor_x(cb) - px0 for cb in category_boxes]
    uniform = [(i + 0.5) * pw / n for i in range(n)]
    centers = [0.5 * a + 0.5 * u for a, u in zip(anchors, uniform)]

    bounds: list[tuple[float, float]] = []
    for idx, cx in enumerate(centers):
        left = 0.0 if idx == 0 else 0.5 * (centers[idx - 1] + cx)
        right = float(pw) if idx == n - 1 else 0.5 * (cx + centers[idx + 1])
        bounds.append((left, right))
    return categories, bounds


def _extract_bar_panel(
    img_bgr: np.ndarray,
    plot_box: tuple[int, int, int, int],
    legends: list[tuple[str, np.ndarray]],
    y_scale: AxisScale,
    x_axis_label: str | None,
    y_axis_label: str | None,
    category_boxes: list[OcrBox],
    title: str | None,
) -> ChartPanelDetails:
    """Extract bars and numerical values from a bar/grouped-bar chart panel."""
    px0, py0, px1, py1 = plot_box
    plot_patch = img_bgr[py0:py1, px0:px1]
    ph, pw = plot_patch.shape[:2]

    active_legends = legends or _infer_distinct_colors(plot_patch)
    categories, bounds = _compute_category_bounds(category_boxes, px0, pw)

    # Quick heuristic: if colored components sit mostly floating above baseline (box-and-whisker),
    # route to _extract_box_panel rather than treating baseline-adjacent boxes as bars.
    floating_count = 0
    baseline_count = 0
    for _lbl, bgr in active_legends:
        m = _color_mask(plot_patch, bgr, tol=52.0).astype(np.uint8) * 255
        n_lbl, _l, st, _c = cv2.connectedComponentsWithStats(m)
        for cid in range(1, n_lbl):
            x, y, cw, ch, area = st[cid]
            if area < 10 or cw < 3 or ch < 3:
                continue
            if y < 0.25 * ph and ch <= 15 and cw <= 30:
                continue
            if (y + ch) >= ph * 0.90:
                baseline_count += 1
            else:
                floating_count += 1
    if floating_count >= 4 and floating_count > baseline_count * 2:
        return _extract_box_panel(
            img_bgr, plot_box, active_legends, y_scale, x_axis_label, y_axis_label, category_boxes, title
        )

    series_map: dict[str, dict[str, Any]] = {lbl: {} for lbl, _ in active_legends}
    for lbl, bgr in active_legends:
        mask = _color_mask(plot_patch, bgr, tol=52.0).astype(np.uint8) * 255
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        num_labels, _labels, stats, centroids = cv2.connectedComponentsWithStats(mask)

        for comp_id in range(1, num_labels):
            x, y, cw, ch, area = stats[comp_id]
            if area < 6 or cw < 2 or ch < 2:
                continue
            # Filter out legend swatches in top region that don't touch baseline
            if y < 0.30 * ph and ch <= 16 and cw <= 34 and (y + ch) < ph - 15:
                continue
            # A vertical bar rests near the bottom baseline
            if (y + ch) < ph * 0.72:
                continue
            bar_cx = float(centroids[comp_id][0])
            bar_top_y = float(py0 + y)
            val = y_scale.pixel_to_value(bar_top_y)
            if val < 0 and min(v for _, v in y_scale.ticks) >= 0:
                val = 0.0

            cat_idx = min(
                range(len(bounds)),
                key=lambda i: 0.0
                if bounds[i][0] <= bar_cx <= bounds[i][1]
                else abs(bar_cx - 0.5 * (bounds[i][0] + bounds[i][1])),
            )
            cat_name = categories[cat_idx]
            prev = series_map[lbl].get(cat_name)
            if prev is None or val > prev:
                series_map[lbl][cat_name] = round(val, 3)

    populated = sum(len(v) for v in series_map.values())
    if populated == 0 and active_legends:
        return _extract_box_panel(
            img_bgr, plot_box, active_legends, y_scale, x_axis_label, y_axis_label, category_boxes, title
        )

    legend_names = [lbl for lbl, _ in active_legends]
    is_pct_axis = bool(y_axis_label and ("%" in y_axis_label or "percent" in y_axis_label.lower()))
    percentages: dict[str, dict[str, float]] = {}
    for lbl in legend_names:
        vals = series_map.get(lbl, {})
        numeric_vals = {
            k: float(v) for k, v in vals.items() if isinstance(v, (int, float)) and v >= 0
        }
        if not numeric_vals:
            continue
        if is_pct_axis:
            percentages[lbl] = {k: round(v, 2) for k, v in numeric_vals.items()}
        else:
            total = sum(numeric_vals.values())
            if total > 0:
                percentages[lbl] = {k: round(100.0 * v / total, 1) for k, v in numeric_vals.items()}

    first_col = x_axis_label or "Category"
    headers = [first_col, *legend_names]
    rows: list[list[str]] = []
    for cat in categories:
        row = [cat]
        for lbl in legend_names:
            val = series_map[lbl].get(cat)
            row.append(_format_num(val) if val is not None else "N/A")
        rows.append(row)

    return ChartPanelDetails(
        chart_type="bar_chart",
        title=title,
        x_axis_label=x_axis_label,
        y_axis_label=y_axis_label,
        legends=legend_names,
        categories=categories,
        series=series_map,
        percentages=percentages,
        headers=headers,
        rows=rows,
    )


def _extract_value_labeled_bar_panel(
    ocr_boxes: list[OcrBox],
    plot_box: tuple[int, int, int, int],
    x_axis_label: str | None,
    y_axis_label: str | None,
    category_boxes: list[OcrBox],
    title: str | None,
) -> ChartPanelDetails | None:
    """Extract bar values when bars have numeric labels printed above them (no Y-axis ticks)."""
    px0, py0, px1, py1 = plot_box
    pw = max(1, px1 - px0)
    categories, bounds = _compute_category_bounds(category_boxes, px0, pw)

    inside_nums: list[tuple[OcrBox, float]] = []
    for ob in ocr_boxes:
        if not (px0 <= ob.cx <= px1 and py0 <= ob.cy <= py1 - 4):
            continue
        val, is_pow = _parse_numeric_token(ob.text)
        if val is not None and not is_pow:
            inside_nums.append((ob, val))

    if not inside_nums:
        return None

    series_vals: dict[str, Any] = {}
    has_pct_tokens = False
    for ob, val in inside_nums:
        if "%" in ob.text:
            has_pct_tokens = True
        local_cx = ob.cx - px0
        cat_idx = min(
            range(len(bounds)),
            key=lambda i: 0.0
            if bounds[i][0] <= local_cx <= bounds[i][1]
            else abs(local_cx - 0.5 * (bounds[i][0] + bounds[i][1])),
        )
        cat_name = categories[cat_idx]
        if cat_name not in series_vals:
            series_vals[cat_name] = val

    if not series_vals:
        return None

    series_name = y_axis_label or "Value"
    is_pct = has_pct_tokens or bool(
        y_axis_label and ("%" in y_axis_label or "percent" in y_axis_label.lower())
    )
    total_val = sum(float(v) for v in series_vals.values() if isinstance(v, (int, float)) and v >= 0)
    percentages: dict[str, dict[str, float]] = {}
    if is_pct:
        percentages[series_name] = {k: round(float(v), 2) for k, v in series_vals.items()}
    elif total_val > 0:
        percentages[series_name] = {
            k: round(100.0 * float(v) / total_val, 1)
            for k, v in series_vals.items()
            if isinstance(v, (int, float)) and v >= 0
        }

    headers = [x_axis_label or "Category", series_name]
    rows = [
        [cat, _format_num(series_vals[cat]) if cat in series_vals else "N/A"]
        for cat in categories
    ]
    return ChartPanelDetails(
        chart_type="bar_chart",
        title=title,
        x_axis_label=x_axis_label,
        y_axis_label=y_axis_label,
        legends=[series_name],
        categories=categories,
        series={series_name: series_vals},
        percentages=percentages,
        headers=headers,
        rows=rows,
    )


def _extract_box_panel(
    img_bgr: np.ndarray,
    plot_box: tuple[int, int, int, int],
    legends: list[tuple[str, np.ndarray]],
    y_scale: AxisScale,
    x_axis_label: str | None,
    y_axis_label: str | None,
    category_boxes: list[OcrBox],
    title: str | None,
) -> ChartPanelDetails:
    """Extract box-plot interquartile ranges (Q1-Q3) per category and series."""
    px0, py0, px1, py1 = plot_box
    plot_patch = img_bgr[py0:py1, px0:px1]
    ph, pw = plot_patch.shape[:2]

    active_legends = legends or _infer_distinct_colors(plot_patch)
    categories, bounds = _compute_category_bounds(category_boxes, px0, pw)

    series_map: dict[str, dict[str, Any]] = {lbl: {} for lbl, _ in active_legends}
    for lbl, bgr in active_legends:
        mask = _color_mask(plot_patch, bgr, tol=52.0).astype(np.uint8) * 255
        num_labels, _labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
        for comp_id in range(1, num_labels):
            x, y, cw, ch, area = stats[comp_id]
            if area < 15 or cw < 3 or ch < 3:
                continue
            if y < 0.25 * ph and ch <= 15 and cw <= 30:
                continue
            cx = float(centroids[comp_id][0])
            cat_idx = min(
                range(len(bounds)),
                key=lambda i: 0.0
                if bounds[i][0] <= cx <= bounds[i][1]
                else abs(cx - 0.5 * (bounds[i][0] + bounds[i][1])),
            )
            cat_name = categories[cat_idx]
            q3 = y_scale.pixel_to_value(float(py0 + y))
            q1 = y_scale.pixel_to_value(float(py0 + y + ch))
            med = y_scale.pixel_to_value(float(py0 + y + 0.5 * ch))
            series_map[lbl][cat_name] = {
                "q1": round(q1, 4),
                "median_est": round(med, 4),
                "q3": round(q3, 4),
            }

    legend_names = [lbl for lbl, _ in active_legends]
    headers = [x_axis_label or "Category", *legend_names]
    rows: list[list[str]] = []
    for cat in categories:
        row = [cat]
        for lbl in legend_names:
            item = series_map[lbl].get(cat)
            if item:
                row.append(f"{_format_num(item['q1'])}–{_format_num(item['q3'])}")
            else:
                row.append("N/A")
        rows.append(row)

    return ChartPanelDetails(
        chart_type="box_plot",
        title=title,
        x_axis_label=x_axis_label,
        y_axis_label=y_axis_label,
        legends=legend_names,
        categories=categories,
        series=series_map,
        headers=headers,
        rows=rows,
        notes=["Box plot values represent estimated Q1–Q3 ranges from box boundaries."],
    )


def _extract_xy_panel(
    img_bgr: np.ndarray,
    plot_box: tuple[int, int, int, int],
    legends: list[tuple[str, np.ndarray]],
    x_scale: AxisScale,
    y_scale: AxisScale,
    x_axis_label: str | None,
    y_axis_label: str | None,
    chart_type: str,
    title: str | None,
) -> ChartPanelDetails:
    """Extract numerical series/points from scatter or line charts."""
    px0, py0, px1, py1 = plot_box
    plot_patch = img_bgr[py0:py1, px0:px1]
    ph, pw = plot_patch.shape[:2]

    active_legends = legends or _infer_distinct_colors(plot_patch)
    legend_names = [lbl for lbl, _ in active_legends]
    series_map: dict[str, Any] = {}

    if chart_type == "line_chart":
        sample_xs = np.linspace(int(0.06 * pw), int(0.94 * pw), num=6, dtype=int)
        x_labels = [_format_num(x_scale.pixel_to_value(float(px0 + sx))) for sx in sample_xs]
        for lbl, bgr in active_legends:
            mask = _color_mask(plot_patch, bgr, tol=52.0)
            pts: dict[str, Any] = {}
            for sx, xl in zip(sample_xs, x_labels):
                col_slice = mask[:, max(0, sx - 2) : min(pw, sx + 3)]
                ys = np.where(col_slice)[0]
                if len(ys) > 0:
                    y_val = y_scale.pixel_to_value(float(py0 + np.median(ys)))
                    pts[xl] = round(y_val, 3)
            series_map[lbl] = pts

        headers = [x_axis_label or "X", *legend_names]
        rows = [
            [
                xl,
                *[
                    _format_num(series_map[lbl][xl]) if xl in series_map[lbl] else "N/A"
                    for lbl in legend_names
                ],
            ]
            for xl in x_labels
        ]
        return ChartPanelDetails(
            chart_type="line_chart",
            title=title,
            x_axis_label=x_axis_label,
            y_axis_label=y_axis_label,
            legends=legend_names,
            categories=x_labels,
            series=series_map,
            headers=headers,
            rows=rows,
        )

    headers = [
        "Series",
        "Points Detected",
        f"{x_axis_label or 'X'} Range",
        f"{y_axis_label or 'Y'} Min",
        f"{y_axis_label or 'Y'} Median",
        f"{y_axis_label or 'Y'} Max",
    ]
    rows = []
    for lbl, bgr in active_legends:
        mask = _color_mask(plot_patch, bgr, tol=52.0).astype(np.uint8) * 255
        num_labels, _labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
        coords: list[tuple[float, float]] = []
        for comp_id in range(1, num_labels):
            x, y, cw, ch, area = stats[comp_id]
            if area < 4 or area > 0.03 * pw * ph:
                continue
            if y < 0.25 * ph and x < 0.45 * pw and cw <= 20 and ch <= 20:
                continue
            cx, cy = float(centroids[comp_id][0]), float(centroids[comp_id][1])
            xv = x_scale.pixel_to_value(float(px0 + cx))
            yv = y_scale.pixel_to_value(float(py0 + cy))
            coords.append((round(xv, 3), round(yv, 3)))

        if coords:
            xs = [c[0] for c in coords]
            ys = [c[1] for c in coords]
            series_map[lbl] = {
                "point_count": len(coords),
                "x_min": min(xs),
                "x_max": max(xs),
                "y_min": min(ys),
                "y_median": round(float(np.median(ys)), 3),
                "y_max": max(ys),
                "sample_points": coords[:15],
            }
            rows.append(
                [
                    lbl,
                    str(len(coords)),
                    f"{_format_num(min(xs))}–{_format_num(max(xs))}",
                    _format_num(min(ys)),
                    _format_num(float(np.median(ys))),
                    _format_num(max(ys)),
                ]
            )
        else:
            series_map[lbl] = {"point_count": 0, "sample_points": []}
            rows.append([lbl, "0", "N/A", "N/A", "N/A", "N/A"])

    return ChartPanelDetails(
        chart_type="scatter_chart",
        title=title,
        x_axis_label=x_axis_label,
        y_axis_label=y_axis_label,
        legends=legend_names,
        categories=[],
        series=series_map,
        headers=headers,
        rows=rows,
    )


def _detect_pie_circles(img_bgr: np.ndarray) -> list[tuple[int, int, int]]:
    """Detect circular pie chart regions (cx, cy, radius)."""
    h, w = img_bgr.shape[:2]
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    color_mask = ((hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 40)).astype(np.uint8) * 255
    color_mask = cv2.morphologyEx(color_mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

    contours, _ = cv2.findContours(color_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    pies: list[tuple[int, int, int]] = []
    min_dim = min(w, h)
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 0.03 * w * h:
            continue
        x, y, bw, bh = cv2.boundingRect(cnt)
        aspect = min(bw, bh) / max(bw, bh)
        if aspect < 0.72 or min(bw, bh) < 0.18 * min_dim:
            continue
        (cx, cy), r = cv2.minEnclosingCircle(cnt)
        pies.append((int(round(cx)), int(round(cy)), int(round(r))))

    pies.sort(key=lambda c: (c[1], c[0]))
    return pies


def _sample_background_color_around_box(
    img_bgr: np.ndarray, ob: OcrBox, pad: int = 5
) -> np.ndarray | None:
    """Sample saturated slice background color immediately surrounding a printed number."""
    h, w = img_bgr.shape[:2]
    x0 = max(0, int(ob.x0) - pad)
    y0 = max(0, int(ob.y0) - pad)
    x1 = min(w, int(ob.x1) + pad)
    y1 = min(h, int(ob.y1) + pad)
    if x1 <= x0 or y1 <= y0:
        return None
    patch = img_bgr[y0:y1, x0:x1]
    hsv = cv2.cvtColor(patch, cv2.COLOR_BGR2HSV)
    # Exclude dark text pixels (low V) and white/gray background (low S)
    mask = (hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 65)
    if np.sum(mask) < 6:
        return None
    return np.median(patch[mask], axis=0).astype(np.float64)


def _extract_pie_charts(
    img_bgr: np.ndarray,
    ocr_boxes: list[OcrBox],
    fallback_title: str | None,
) -> list[ChartPanelDetails]:
    """Extract titles, legends, categories, and slice values from one or more pie charts."""
    h, w = img_bgr.shape[:2]
    circles = _detect_pie_circles(img_bgr)
    if not circles:
        return []

    legend_y_start = int(circles[-1][1] + circles[-1][2] + 18)
    legend_entries = _extract_legends_from_boxes(
        img_bgr, ocr_boxes, (0, max(0, legend_y_start), w, h)
    )
    if len(legend_entries) < 2:
        # Check side legends, filtering out any candidate whose left swatch is near a pie perimeter
        cand_legends = _extract_legends_from_boxes(img_bgr, ocr_boxes, (0, 0, w, h))
        box_by_lbl = {ob.text.strip(): ob for ob in ocr_boxes}
        filtered_legends: list[tuple[str, np.ndarray]] = []
        for lbl, col in cand_legends:
            ob = box_by_lbl.get(lbl)
            if ob is None:
                continue
            sx = max(0.0, ob.x0 - 8.0)
            sy = ob.cy
            touches_pie = any(math.hypot(sx - pcx, sy - pcy) <= pr + 24 for pcx, pcy, pr in circles)
            if not touches_pie:
                filtered_legends.append((lbl, col))
        legend_entries = filtered_legends
    if len(legend_entries) < 2:
        legend_entries = []
    legend_names = [lbl for lbl, _ in legend_entries]

    panels: list[ChartPanelDetails] = []
    for idx, (cx, cy, r) in enumerate(circles):
        prev_bottom = 0 if idx == 0 else circles[idx - 1][1] + circles[idx - 1][2] + 8
        next_top = (
            circles[idx + 1][1] - circles[idx + 1][2] - 8
            if idx + 1 < len(circles)
            else min(h, cy + r + 55)
        )

        title_boxes = [
            ob
            for ob in ocr_boxes
            if prev_bottom <= ob.cy <= cy - r + 4
            and abs(ob.cx - cx) <= r * 0.65
            and _parse_numeric_token(ob.text)[0] is None
            and ob.text.strip().lower() not in {ln.lower() for ln in legend_names}
        ]
        title_boxes.sort(key=lambda b: abs((cy - r) - b.y1))
        pie_title = title_boxes[0].text.strip() if title_boxes else fallback_title

        num_boxes: list[tuple[OcrBox, float]] = []
        label_boxes: list[OcrBox] = []
        for ob in ocr_boxes:
            if not (prev_bottom <= ob.cy <= next_top):
                continue
            if pie_title and ob.text.strip() == pie_title:
                continue
            dist = math.hypot(ob.cx - cx, ob.cy - cy)
            val, is_pow = _parse_numeric_token(ob.text)
            if val is not None and not is_pow and dist <= r * 1.15:
                num_boxes.append((ob, val))
            elif dist <= r * 2.2 and ob.text.strip().lower() not in {"categories", "legend"}:
                label_boxes.append(ob)

        slice_rows: list[list[str]] = []
        series_vals: dict[str, Any] = {}
        pct_map: dict[str, float] = {}
        categories_found: list[str] = []

        if legend_entries:
            yy, xx = np.ogrid[:h, :w]
            circle_mask = ((xx - cx) ** 2 + (yy - cy) ** 2) <= max(1, (r - 2) ** 2)
            total_colored = 0
            wedge_info: list[tuple[str, np.ndarray, float, tuple[float, float] | None]] = []
            for lbl, bgr in legend_entries:
                cmask = _color_mask(img_bgr, bgr, tol=48.0) & circle_mask
                px_cnt = int(np.sum(cmask))
                total_colored += px_cnt
                cent = None
                if px_cnt > 10:
                    ys_w, xs_w = np.where(cmask)
                    cent = (float(np.mean(xs_w)), float(np.mean(ys_w)))
                wedge_info.append((lbl, bgr, float(px_cnt), cent))

            # Precompute best-matching wedge for each printed number via underlying slice RGB
            num_bg_colors = [_sample_background_color_around_box(img_bgr, nob) for nob, _ in num_boxes]
            used_nums: set[int] = set()

            # Match strongest color affinities first
            candidate_pairs: list[tuple[float, int, int]] = []
            for w_i, (lbl, bgr, px_cnt, cent) in enumerate(wedge_info):
                for n_i, (nob, _nval) in enumerate(num_boxes):
                    bg_col = num_bg_colors[n_i]
                    if bg_col is not None:
                        color_dist = float(np.linalg.norm(bg_col - bgr))
                        if color_dist < 58.0:
                            candidate_pairs.append((color_dist, w_i, n_i))
                    if cent is not None:
                        spatial_dist = math.hypot(nob.cx - cent[0], nob.cy - cent[1])
                        if spatial_dist < r * 0.45:
                            candidate_pairs.append((60.0 + spatial_dist, w_i, n_i))

            candidate_pairs.sort(key=lambda t: t[0])
            assigned_num_idx: dict[int, int] = {}
            for _score, w_i, n_i in candidate_pairs:
                if w_i in assigned_num_idx or n_i in used_nums:
                    continue
                assigned_num_idx[w_i] = n_i
                used_nums.add(n_i)

            raw_vals = [
                num_boxes[assigned_num_idx[w_i]][1] if w_i in assigned_num_idx else None
                for w_i in range(len(wedge_info))
            ]
            has_pct_symbol = any(
                "%" in num_boxes[assigned_num_idx[w_i]][0].text
                for w_i in assigned_num_idx
            )
            all_pos = all(v is not None and v > 0 for v in raw_vals)
            val_sum = sum(v for v in raw_vals if v is not None) if all_pos else 0.0

            for w_i, (lbl, _bgr, px_cnt, _cent) in enumerate(wedge_info):
                area_pct = round(100.0 * px_cnt / total_colored, 1) if total_colored > 0 else 0.0
                matched_val = raw_vals[w_i]
                if matched_val is not None and has_pct_symbol:
                    effective_pct = round(float(matched_val), 1)
                elif matched_val is not None and val_sum > 0:
                    effective_pct = round(100.0 * float(matched_val) / val_sum, 1)
                else:
                    effective_pct = area_pct
                categories_found.append(lbl)
                pct_map[lbl] = effective_pct
                series_vals[lbl] = {
                    "value": matched_val if matched_val is not None else area_pct,
                    "share_pct_est": area_pct,
                    "percentage": effective_pct,
                }
                slice_rows.append(
                    [
                        lbl,
                        _format_num(matched_val) if matched_val is not None else "N/A",
                        f"{effective_pct:.1f}%",
                    ]
                )
        else:
            # Match outer slice labels to inner numeric labels using polar angle from pie center
            def _angle_diff(a: float, b: float) -> float:
                d = abs(a - b) % (2.0 * math.pi)
                return min(d, 2.0 * math.pi - d)

            yy, xx = np.ogrid[:h, :w]
            circle_mask = ((xx - cx) ** 2 + (yy - cy) ** 2) <= max(1, (r - 2) ** 2)
            hsv_full = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
            total_colored = int(
                np.sum(circle_mask & (hsv_full[:, :, 1] >= 55) & (hsv_full[:, :, 2] >= 40))
            )

            sorted_lbs = sorted(label_boxes, key=lambda b: math.atan2(b.cy - cy, b.cx - cx))
            pair_scores: list[tuple[float, int, int]] = []
            for l_i, lb in enumerate(sorted_lbs):
                ang_l = math.atan2(lb.cy - cy, lb.cx - cx)
                for n_i, (nob, _val) in enumerate(num_boxes):
                    ang_n = math.atan2(nob.cy - cy, nob.cx - cx)
                    ang_d = _angle_diff(ang_l, ang_n)
                    dist_d = math.hypot(nob.cx - lb.cx, nob.cy - lb.cy) / max(1.0, float(r))
                    pair_scores.append((ang_d * 2.0 + 0.35 * dist_d, l_i, n_i))

            pair_scores.sort(key=lambda t: t[0])
            used_nums = set()
            assigned_num: dict[int, int] = {}
            for _sc, l_i, n_i in pair_scores:
                if l_i in assigned_num or n_i in used_nums:
                    continue
                assigned_num[l_i] = n_i
                used_nums.add(n_i)

            has_pct_symbol = any(
                "%" in num_boxes[n_i][0].text for n_i in assigned_num.values()
            )
            raw_vals = [
                num_boxes[assigned_num[l_i]][1] if l_i in assigned_num else None
                for l_i in range(len(sorted_lbs))
            ]
            all_pos = all(v is not None and v > 0 for v in raw_vals)
            val_sum = sum(v for v in raw_vals if v is not None) if all_pos else 0.0

            for l_i, lb in enumerate(sorted_lbs):
                lbl = lb.text.strip()
                val = raw_vals[l_i]
                area_pct = None
                if l_i in assigned_num:
                    nob, _val = num_boxes[assigned_num[l_i]]
                    bg = _sample_background_color_around_box(img_bgr, nob)
                    if bg is not None and total_colored > 0:
                        cmask = _color_mask(img_bgr, bg, tol=48.0) & circle_mask
                        area_pct = round(100.0 * float(np.sum(cmask)) / total_colored, 1)
                if val is not None and has_pct_symbol:
                    effective_pct = round(float(val), 1)
                elif val is not None and val_sum > 0:
                    effective_pct = round(100.0 * float(val) / val_sum, 1)
                else:
                    effective_pct = area_pct
                categories_found.append(lbl)
                if effective_pct is not None:
                    pct_map[lbl] = effective_pct
                series_vals[lbl] = {
                    "value": val,
                    "share_pct_est": area_pct,
                    "percentage": effective_pct,
                }
                slice_rows.append(
                    [
                        lbl,
                        _format_num(val) if val is not None else "N/A",
                        f"{effective_pct:.1f}%" if effective_pct is not None else "N/A",
                    ]
                )

        panels.append(
            ChartPanelDetails(
                chart_type="pie_chart",
                title=pie_title,
                legends=legend_names or categories_found,
                categories=categories_found,
                series={"slices": series_vals},
                percentages={"slices": pct_map} if pct_map else {},
                headers=["Category", "Value", "Percentage (%)"],
                rows=slice_rows,
            )
        )
    return panels


def _tabledata_from_headers_rows(headers: list[str], rows: list[list[str]]) -> TableData | None:
    """Build Docling TableData from headers and string rows."""
    if not headers or not rows:
        return None
    num_cols = len(headers)
    cells: list[TableCell] = []
    for c_idx, h_text in enumerate(headers):
        cells.append(
            TableCell(
                text=str(h_text),
                start_row_offset_idx=0,
                end_row_offset_idx=1,
                start_col_offset_idx=c_idx,
                end_col_offset_idx=c_idx + 1,
                row_span=1,
                col_span=1,
                column_header=True,
                row_header=False,
                row_section=False,
                fillable=False,
            )
        )
    for r_idx, row in enumerate(rows, start=1):
        padded = list(row[:num_cols]) + [""] * max(0, num_cols - len(row))
        for c_idx, val in enumerate(padded):
            cells.append(
                TableCell(
                    text=str(val),
                    start_row_offset_idx=r_idx,
                    end_row_offset_idx=r_idx + 1,
                    start_col_offset_idx=c_idx,
                    end_col_offset_idx=c_idx + 1,
                    row_span=1,
                    col_span=1,
                    column_header=False,
                    row_header=(c_idx == 0),
                    row_section=False,
                    fillable=False,
                )
            )
    return TableData(
        table_cells=cells,
        num_rows=len(rows) + 1,
        num_cols=num_cols,
    )


def _merge_panel_tables(panels: list[ChartPanelDetails]) -> TableData | None:
    """Combine one or more chart panels into a single structured TableData."""
    if not panels:
        return None
    if len(panels) == 1:
        return _tabledata_from_headers_rows(panels[0].headers, panels[0].rows)

    first_headers = panels[0].headers
    if first_headers and all(p.headers == first_headers for p in panels):
        headers = ["Panel", *first_headers]
        rows = [
            [p.title or f"Panel {idx}", *row]
            for idx, p in enumerate(panels, start=1)
            for row in p.rows
        ]
        return _tabledata_from_headers_rows(headers, rows)

    headers = ["Panel", "Chart Type", "Item / Category", "Details / Values"]
    rows = []
    for idx, p in enumerate(panels, start=1):
        p_name = p.title or f"Panel {idx}"
        for r in p.rows:
            if len(r) >= 2:
                vals = ", ".join(f"{h}={v}" for h, v in zip(p.headers[1:], r[1:]))
                rows.append([p_name, p.chart_type, r[0], vals])
    return _tabledata_from_headers_rows(headers, rows)


def _detect_circle_nodes(
    img_bgr: np.ndarray, exclude_boxes: list[tuple[int, int, int, int]] | None = None
) -> list[tuple[int, int, int]]:
    """Detect circular/elliptical diagram nodes (cx, cy, radius) dynamically."""
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    min_dim = min(h, w)
    min_r = max(10, int(0.03 * min_dim))
    max_r = max(24, int(0.18 * min_dim))
    min_dist = max(28, int(0.08 * min_dim))
    edges_map = cv2.Canny(gray, 45, 135)

    def _overlaps_box(cx: int, cy: int, r: int) -> bool:
        if not exclude_boxes:
            return False
        for bx0, by0, bx1, by1 in exclude_boxes:
            if bx0 - 6 <= cx <= bx1 + 6 and by0 - 6 <= cy <= by1 + 6:
                return True
        return False

    def _circle_quality(cx: int, cy: int, r: int) -> float | None:
        yy, xx = np.ogrid[:h, :w]
        dist2 = (xx - cx) ** 2 + (yy - cy) ** 2
        inner = dist2 <= max(1, (r - 3) ** 2)
        outer = (dist2 <= (r + 6) ** 2) & (dist2 >= (r + 2) ** 2)
        if not np.any(inner) or not np.any(outer):
            return None
        inner_vals = gray[inner]
        outer_vals = gray[outer]
        # Reject textured photos/icons with high interior variance
        if float(np.std(inner_vals)) > 36.0:
            return None
        # Check edge presence around the circle rim
        rim_hits = 0
        samples = 24
        for k in range(samples):
            ang = 2.0 * math.pi * k / samples
            rx = int(round(cx + r * math.cos(ang)))
            ry = int(round(cy + r * math.sin(ang)))
            patch = edges_map[max(0, ry - 2) : min(h, ry + 3), max(0, rx - 2) : min(w, rx + 3)]
            if np.any(patch > 0):
                rim_hits += 1
        rim_ratio = rim_hits / samples
        contrast = abs(float(np.mean(outer_vals)) - float(np.mean(inner_vals)))
        if rim_ratio < 0.45 and contrast < 20.0:
            return None
        return contrast + 40.0 * rim_ratio

    candidates: list[tuple[int, int, int, float]] = []
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.2)
    hough = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=min_dist,
        param1=100,
        param2=23,
        minRadius=min_r,
        maxRadius=max_r,
    )
    if hough is not None:
        for cx, cy, r in np.round(hough[0]).astype(int):
            if r <= 0 or cx < 0 or cy < 0 or cx >= w or cy >= h:
                continue
            if _overlaps_box(int(cx), int(cy), int(r)):
                continue
            score = _circle_quality(int(cx), int(cy), int(r))
            if score is not None:
                candidates.append((int(cx), int(cy), int(r), score))

    # Also check filled/outlined circular contours
    dark = (gray < 175).astype(np.uint8) * 255
    contours, _ = cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < math.pi * (min_r**2) or area > math.pi * (max_r**2):
            continue
        perim = cv2.arcLength(cnt, True)
        if perim <= 0:
            continue
        circularity = 4.0 * math.pi * area / (perim * perim)
        x, y, bw, bh = cv2.boundingRect(cnt)
        aspect = min(bw, bh) / max(1, max(bw, bh))
        if circularity >= 0.70 and aspect >= 0.75:
            (cx, cy), r = cv2.minEnclosingCircle(cnt)
            icx, icy, ir = int(round(cx)), int(round(cy)), int(round(r))
            if not _overlaps_box(icx, icy, ir):
                score = _circle_quality(icx, icy, ir)
                if score is not None:
                    candidates.append((icx, icy, ir, score + circularity * 20.0))

    candidates.sort(key=lambda c: -c[3])
    kept: list[tuple[int, int, int]] = []
    for cx, cy, r, _score in candidates:
        if any(math.hypot(cx - kx, cy - ky) < max(r, kr) * 1.55 for kx, ky, kr in kept):
            continue
        kept.append((cx, cy, r))
    kept.sort(key=lambda c: (c[1] // 35, c[0]))
    return kept


def _merge_ocr_boxes(existing: list[OcrBox], extra: list[OcrBox]) -> list[OcrBox]:
    """Merge OCR boxes while deduplicating overlapping detections."""
    merged = list(existing)
    for nb in extra:
        dup = False
        for eb in merged:
            ix0, iy0 = max(nb.x0, eb.x0), max(nb.y0, eb.y0)
            ix1, iy1 = min(nb.x1, eb.x1), min(nb.y1, eb.y1)
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                min_area = min(nb.width * nb.height, eb.width * eb.height)
                if inter >= 0.35 * max(1.0, min_area):
                    dup = True
                    break
            if math.hypot(nb.cx - eb.cx, nb.cy - eb.cy) < 16.0 and (
                nb.text.strip().lower() == eb.text.strip().lower()
            ):
                dup = True
                break
        if not dup:
            merged.append(nb)
    return merged


def _enrich_diagram_ocr(
    analyzer: "ChartDetailAnalyzer",
    img_bgr: np.ndarray,
    base_boxes: list[OcrBox],
    circles: list[tuple[int, int, int]],
) -> list[OcrBox]:
    """Run diagram-aware upscaled and circle-masked local OCR to capture small node labels."""
    h, w = img_bgr.shape[:2]
    boxes = list(base_boxes)

    # 1. Full-image 2x upscale pass for small/dense diagram text
    if max(h, w) < 1100 or len(boxes) < 4:
        up = cv2.resize(img_bgr, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        up_pil = Image.fromarray(cv2.cvtColor(up, cv2.COLOR_BGR2RGB))
        scaled_boxes = [
            OcrBox(
                text=ob.text,
                score=ob.score,
                x0=ob.x0 * 0.5,
                y0=ob.y0 * 0.5,
                x1=ob.x1 * 0.5,
                y1=ob.y1 * 0.5,
            )
            for ob in analyzer.run_ocr(up_pil)
        ]
        boxes = _merge_ocr_boxes(boxes, scaled_boxes)

    # 2. Targeted local OCR around any circle node missing a nearby label
    if circles:
        masked_img = img_bgr.copy()
        for cx, cy, r in circles:
            cv2.circle(masked_img, (cx, cy), r + 2, (255, 255, 255), -1)

        for cx, cy, r in circles:
            has_label = any(
                math.hypot(ob.cx - cx, ob.cy - cy) <= r + 32
                and re.search(r"[A-Za-z0-9]", ob.text)
                for ob in boxes
            )
            if has_label:
                continue

            x0 = max(0, cx + r - 3)
            y0 = max(0, cy - r - 8)
            x1 = min(w, cx + r + 54)
            y1 = min(h, cy + r + 8)
            found_local = False
            if x1 > x0 and y1 > y0:
                crop = cv2.resize(
                    masked_img[y0:y1, x0:x1], None, fx=3.0, fy=3.0, interpolation=cv2.INTER_CUBIC
                )
                crop_pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                local_boxes = [
                    OcrBox(
                        text=ob.text,
                        score=ob.score,
                        x0=x0 + ob.x0 / 3.0,
                        y0=y0 + ob.y0 / 3.0,
                        x1=x0 + ob.x1 / 3.0,
                        y1=y0 + ob.y1 / 3.0,
                    )
                    for ob in analyzer.run_ocr(crop_pil)
                    if re.search(r"[A-Za-z]", ob.text)
                ]
                if local_boxes:
                    boxes = _merge_ocr_boxes(boxes, local_boxes)
                    found_local = True

            if not found_local:
                wx0 = max(0, cx - r - 36)
                wy0 = max(0, cy - r - 18)
                wx1 = min(w, cx + r + 52)
                wy1 = min(h, cy + r + 18)
                if wx1 > wx0 and wy1 > wy0:
                    crop = cv2.resize(
                        masked_img[wy0:wy1, wx0:wx1], None, fx=3.0, fy=3.0, interpolation=cv2.INTER_CUBIC
                    )
                    crop_pil = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
                    local_boxes = [
                        OcrBox(
                            text=ob.text,
                            score=ob.score,
                            x0=wx0 + ob.x0 / 3.0,
                            y0=wy0 + ob.y0 / 3.0,
                            x1=wx0 + ob.x1 / 3.0,
                            y1=wy0 + ob.y1 / 3.0,
                        )
                        for ob in analyzer.run_ocr(crop_pil)
                        if re.search(r"[A-Za-z]", ob.text)
                    ]
                    if local_boxes:
                        boxes = _merge_ocr_boxes(boxes, local_boxes)

    return boxes


def _detect_diagram_boxes(
    img_bgr: np.ndarray,
) -> tuple[list[tuple[int, int, int, int]], list[tuple[int, int, int, int]]]:
    """Detect leaf node boxes and larger container boxes in a diagram image."""
    h, w = img_bgr.shape[:2]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    dark = (gray < 170).astype(np.uint8) * 255
    edges = cv2.Canny(gray, 40, 130)
    combined = cv2.bitwise_or(dark, edges)

    contours, _ = cv2.findContours(combined, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    raw_boxes: list[tuple[int, int, int, int]] = []
    for cnt in contours:
        x, y, bw, bh = cv2.boundingRect(cnt)
        if bw < 26 or bh < 18:
            continue
        if bw > 0.94 * w and bh > 0.94 * h:
            continue
        area = cv2.contourArea(cnt)
        rect_ratio = area / max(1.0, float(bw * bh))
        if rect_ratio < 0.68:
            continue
        raw_boxes.append((x, y, x + bw, y + bh))

    # Deduplicate near-identical boxes
    raw_boxes.sort(key=lambda b: -(b[2] - b[0]) * (b[3] - b[1]))
    deduped: list[tuple[int, int, int, int]] = []
    for x0, y0, x1, y1 in raw_boxes:
        area = (x1 - x0) * (y1 - y0)
        dup = False
        for dx0, dy0, dx1, dy1 in deduped:
            ix0, iy0 = max(x0, dx0), max(y0, dy0)
            ix1, iy1 = min(x1, dx1), min(y1, dy1)
            if ix1 > ix0 and iy1 > iy0:
                inter = (ix1 - ix0) * (iy1 - iy0)
                d_area = (dx1 - dx0) * (dy1 - dy0)
                if inter / max(1.0, float(area + d_area - inter)) > 0.72:
                    dup = True
                    break
        if not dup:
            deduped.append((x0, y0, x1, y1))

    containers: list[tuple[int, int, int, int]] = []
    leaves: list[tuple[int, int, int, int]] = []
    for idx, box in enumerate(deduped):
        bx0, by0, bx1, by1 = box
        inner_count = sum(
            1
            for j, ob in enumerate(deduped)
            if j != idx
            and ob[0] >= bx0 + 4
            and ob[1] >= by0 + 4
            and ob[2] <= bx1 - 4
            and ob[3] <= by1 - 4
        )
        if inner_count >= 2 or ((bx1 - bx0) * (by1 - by0) >= 0.14 * w * h and inner_count >= 1):
            containers.append(box)
        else:
            leaves.append(box)
    return leaves, containers


def _cluster_ocr_into_text_blocks(
    ocr_boxes: list[OcrBox],
    leaf_boxes: list[tuple[int, int, int, int]],
) -> tuple[dict[int, str], list[tuple[str, tuple[int, int, int, int]]]]:
    """Group OCR detections into per-box labels and standalone multi-line text blocks."""
    filtered = [
        ob
        for ob in ocr_boxes
        if re.search(r"[A-Za-z0-9]", ob.text) or ob.text.strip() == "..."
    ]

    box_groups: dict[int, list[OcrBox]] = {}
    free_boxes: list[OcrBox] = []
    for ob in filtered:
        matched_idx = None
        for b_idx, (bx0, by0, bx1, by1) in enumerate(leaf_boxes):
            if bx0 <= ob.cx <= bx1 and by0 <= ob.cy <= by1:
                matched_idx = b_idx
                break
        if matched_idx is not None:
            box_groups.setdefault(matched_idx, []).append(ob)
        else:
            free_boxes.append(ob)

    box_texts: dict[int, str] = {}
    for b_idx, grp in box_groups.items():
        grp.sort(key=lambda b: (round(b.cy / 10.0), b.cx))
        box_texts[b_idx] = " ".join(b.text.strip() for b in grp)

    # Cluster nearby vertical/horizontal lines among free OCR boxes
    free_boxes.sort(key=lambda b: (b.y0, b.x0))
    used = [False] * len(free_boxes)
    text_blocks: list[tuple[str, tuple[int, int, int, int]]] = []
    for i, seed in enumerate(free_boxes):
        if used[i]:
            continue
        used[i] = True
        cluster = [seed]
        changed = True
        while changed:
            changed = False
            cx0 = min(b.x0 for b in cluster)
            cy0 = min(b.y0 for b in cluster)
            cx1 = max(b.x1 for b in cluster)
            cy1 = max(b.y1 for b in cluster)
            avg_h = sum(b.height for b in cluster) / len(cluster)
            for j, cand in enumerate(free_boxes):
                if used[j]:
                    continue
                gap_y = max(0.0, cand.y0 - cy1, cy0 - cand.y1)
                horiz_overlap = min(cx1, cand.x1) - max(cx0, cand.x0)
                gap_x = max(0.0, cand.x0 - cx1, cx0 - cand.x1)
                if gap_y <= max(10.0, 0.85 * avg_h) and (
                    horiz_overlap >= -max(10.0, 0.55 * avg_h) or gap_x <= max(10.0, 0.55 * avg_h)
                ):
                    used[j] = True
                    cluster.append(cand)
                    changed = True

        cluster.sort(key=lambda b: (round(b.cy / max(8.0, 0.6 * b.height)), b.x0))
        label = " ".join(b.text.strip() for b in cluster)
        bbox = (
            int(math.floor(min(b.x0 for b in cluster))),
            int(math.floor(min(b.y0 for b in cluster))),
            int(math.ceil(max(b.x1 for b in cluster))),
            int(math.ceil(max(b.y1 for b in cluster))),
        )
        text_blocks.append((label, bbox))

    return box_texts, text_blocks


def _closest_bbox_points(
    a: tuple[int, int, int, int], b: tuple[int, int, int, int]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Find closest points on the boundary of two axis-aligned bounding boxes."""
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    acx, acy = 0.5 * (ax0 + ax1), 0.5 * (ay0 + ay1)
    bcx, bcy = 0.5 * (bx0 + bx1), 0.5 * (by0 + by1)

    px_a = min(max(bcx, ax0), ax1)
    py_a = min(max(bcy, ay0), ay1)
    px_b = min(max(acx, bx0), bx1)
    py_b = min(max(acy, by0), by1)
    return (float(px_a), float(py_a)), (float(px_b), float(py_b))


def _closest_node_points(
    u: dict[str, Any], v: dict[str, Any]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Find closest boundary points between two nodes (circle perimeter or box boundary)."""
    if u.get("shape") == "circle" and v.get("shape") == "circle":
        ux0, uy0, ux1, uy1 = u["bbox"]
        vx0, vy0, vx1, vy1 = v["bbox"]
        ucx, ucy = 0.5 * (ux0 + ux1), 0.5 * (uy0 + uy1)
        vcx, vcy = 0.5 * (vx0 + vx1), 0.5 * (vy0 + vy1)
        ur = 0.5 * (ux1 - ux0)
        vr = 0.5 * (vx1 - vx0)
        dx, dy = vcx - ucx, vcy - ucy
        d = max(1e-3, math.hypot(dx, dy))
        return (
            (ucx + ur * dx / d, ucy + ur * dy / d),
            (vcx - vr * dx / d, vcy - vr * dy / d),
        )
    return _closest_bbox_points(u["anchor_bbox"], v["anchor_bbox"])


def _segment_intersects_bbox(
    p0: tuple[float, float],
    p1: tuple[float, float],
    bbox: tuple[int, int, int, int],
    shrink: int = 3,
) -> bool:
    """Return True if the interior of segment [p0, p1] passes through bbox."""
    bx0, by0, bx1, by1 = (
        bbox[0] + shrink,
        bbox[1] + shrink,
        bbox[2] - shrink,
        bbox[3] - shrink,
    )
    if bx1 <= bx0 or by1 <= by0:
        return False
    for t in np.linspace(0.08, 0.92, 17):
        x = p0[0] + t * (p1[0] - p0[0])
        y = p0[1] + t * (p1[1] - p0[1])
        if bx0 <= x <= bx1 and by0 <= y <= by1:
            return True
    return False


def _detect_arrow_direction(
    connector_mask: np.ndarray,
    p_u: tuple[float, float],
    p_v: tuple[float, float],
    *,
    strict_circle_ends: bool = False,
) -> tuple[bool, bool]:
    """Detect whether a connector between p_u and p_v has an arrowhead pointing to v or u.

    Returns (directed, u_to_v).
    """
    h, w = connector_mask.shape[:2]
    dx = p_v[0] - p_u[0]
    dy = p_v[1] - p_u[1]
    dist = math.hypot(dx, dy)
    if dist < 14.0:
        return False, True

    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux  # perpendicular unit vector

    steps = max(16, int(dist / 2.0))
    widths: list[int] = []
    for s in range(steps):
        t = (s + 0.5) / steps
        cx = p_u[0] + t * dx
        cy = p_u[1] + t * dy
        hit_offsets: list[int] = []
        for off in range(-12, 13):
            px = int(round(cx + off * nx))
            py = int(round(cy + off * ny))
            if 0 <= px < w and 0 <= py < h and connector_mask[py, px] > 0:
                hit_offsets.append(off)
        widths.append((max(hit_offsets) - min(hit_offsets) + 1) if hit_offsets else 0)

    # Trim leading/trailing white-space gaps so arrow shape is measured on the stroke itself
    nz = [idx for idx, val in enumerate(widths) if val > 0]
    if len(nz) < 6:
        return False, True
    active = widths[nz[0] : nz[-1] + 1]
    if strict_circle_ends and len(active) >= 10:
        # Ignore 2 steps immediately touching circle rims where crossing edges thicken
        active = active[2:-2]
    n = len(active)
    if n < 6:
        return False, True

    q1 = max(2, n // 4)
    start_max = max(active[:q1])
    mid_vals = sorted(w_i for w_i in active[q1 : n - q1] if w_i > 0)
    mid_med = mid_vals[len(mid_vals) // 2] if mid_vals else 0
    end_max = max(active[n - q1 :])

    flare_mult = 2.1 if strict_circle_ends else 1.55
    flare_add = 6 if strict_circle_ends else 3
    if mid_med > 0:
        end_flare = end_max >= max(mid_med + flare_add, int(mid_med * flare_mult))
        start_flare = start_max >= max(mid_med + flare_add, int(mid_med * flare_mult))
        if end_flare and not start_flare:
            return True, True
        if start_flare and not end_flare:
            return True, False
    elif not strict_circle_ends:
        if end_max >= 7 and start_max < 5:
            return True, True
        if start_max >= 7 and end_max < 5:
            return True, False

    return False, True


def _extract_diagram_details(
    analyzer: "ChartDetailAnalyzer",
    img_bgr: np.ndarray,
    base_ocr_boxes: list[OcrBox],
    initial_label: str,
    fallback_title: str | None,
    doclang_texts: list[str] | None,
) -> dict[str, Any] | None:
    """Dynamically extract nodes, text, connections, and relationships from flowcharts & network diagrams."""
    h, w = img_bgr.shape[:2]
    leaf_boxes, container_boxes = _detect_diagram_boxes(img_bgr)
    circles = _detect_circle_nodes(img_bgr, exclude_boxes=leaf_boxes)
    ocr_boxes = _enrich_diagram_ocr(analyzer, img_bgr, base_ocr_boxes, circles)
    box_texts, text_blocks = _cluster_ocr_into_text_blocks(ocr_boxes, leaf_boxes)

    nodes: list[dict[str, Any]] = []
    # 1. Leaf box nodes (require meaningful text >= 2 chars so icon boxes aren't mistaken for nodes)
    for b_idx, bbox in enumerate(leaf_boxes):
        txt = box_texts.get(b_idx, "").strip()
        if len(txt) < 2:
            continue
        nodes.append(
            {
                "text": txt,
                "shape": "box",
                "bbox": bbox,
                "anchor_bbox": bbox,
            }
        )

    # 2. Circle nodes matched to nearest text block
    used_text_blocks: set[int] = set()
    for cx, cy, r in circles:
        best_tb: int | None = None
        best_dist = float("inf")
        for tb_idx, (_txt, (tx0, ty0, tx1, ty1)) in enumerate(text_blocks):
            if tb_idx in used_text_blocks:
                continue
            tcx, tcy = 0.5 * (tx0 + tx1), 0.5 * (ty0 + ty1)
            dist = math.hypot(tcx - cx, tcy - cy)
            if dist <= r + 48 and dist < best_dist:
                best_dist = dist
                best_tb = tb_idx
        lbl = ""
        if best_tb is not None:
            used_text_blocks.add(best_tb)
            lbl = text_blocks[best_tb][0]
        c_bbox = (max(0, cx - r), max(0, cy - r), min(w, cx + r), min(h, cy + r))
        nodes.append(
            {
                "text": lbl or f"Node {len(nodes) + 1}",
                "shape": "circle",
                "bbox": c_bbox,
                "anchor_bbox": c_bbox,
            }
        )

    # 3. Remaining text blocks become text/icon nodes (excluding container headers)
    container_header_indices: set[int] = set()
    for cx0, cy0, cx1, cy1 in container_boxes:
        for tb_idx, (_txt, (tx0, ty0, tx1, ty1)) in enumerate(text_blocks):
            if tb_idx in used_text_blocks:
                continue
            tcx, tcy = 0.5 * (tx0 + tx1), 0.5 * (ty0 + ty1)
            if cx0 <= tcx <= cx1 and (abs(tcy - cy0) <= 28 or abs(tcy - cy1) <= 28):
                # Header or footer label of a container band
                if tcy <= cy0 + 36 or tcy >= cy1 - 32:
                    container_header_indices.add(tb_idx)

    for tb_idx, (txt, bbox) in enumerate(text_blocks):
        if tb_idx in used_text_blocks or tb_idx in container_header_indices:
            continue
        nodes.append(
            {
                "text": txt,
                "shape": "text",
                "bbox": bbox,
                "anchor_bbox": bbox,
            }
        )

    # Expand text-node anchor_bbox to include an adjacent central/icon emblem if present
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    emblem_mask = ((hsv[:, :, 1] >= 75) & (hsv[:, :, 2] >= 45)).astype(np.uint8) * 255
    emblem_mask = cv2.morphologyEx(emblem_mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    emb_cnts, _ = cv2.findContours(emblem_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in emb_cnts:
        ex, ey, ebw, ebh = cv2.boundingRect(cnt)
        if ebw * ebh < 0.015 * w * h or ebw < 25 or ebh < 25:
            continue
        ebbox = (ex, ey, ex + ebw, ey + ebh)
        for node in nodes:
            if node["shape"] != "text":
                continue
            nx0, ny0, nx1, ny1 = node["bbox"]
            # Text label sits right below or above the icon emblem
            horiz_ov = min(nx1, ebbox[2]) - max(nx0, ebbox[0])
            vert_gap = min(abs(ny0 - ebbox[3]), abs(ey - ny1))
            if horiz_ov > 0 and vert_gap <= 24:
                node["anchor_bbox"] = (
                    min(nx0, ebbox[0]),
                    min(ny0, ebbox[1]),
                    max(nx1, ebbox[2]),
                    max(ny1, ebbox[3]),
                )

    nodes.sort(key=lambda n: (n["bbox"][1] // 35, n["bbox"][0]))
    for idx, node in enumerate(nodes, start=1):
        node["node_id"] = f"N{idx}"

    # Build clean connector mask (dark or saturated strokes minus node interiors & text boxes)
    connector_mask = (
        ((gray < 178) | ((hsv[:, :, 1] >= 55) & (hsv[:, :, 2] >= 40))).astype(np.uint8) * 255
    )
    for node in nodes:
        if node["shape"] == "circle":
            bx0, by0, bx1, by1 = node["bbox"]
            cx_n = int(round(0.5 * (bx0 + bx1)))
            cy_n = int(round(0.5 * (by0 + by1)))
            r_n = max(1, int(round(0.5 * (bx1 - bx0))) - 1)
            cv2.circle(connector_mask, (cx_n, cy_n), r_n, 0, -1)
        elif node["shape"] == "box":
            bx0, by0, bx1, by1 = node["bbox"]
            cv2.rectangle(
                connector_mask,
                (bx0 + 3, by0 + 3),
                (max(bx0 + 3, bx1 - 3), max(by0 + 3, by1 - 3)),
                0,
                -1,
            )
        else:
            bx0, by0, bx1, by1 = node["anchor_bbox"]
            cv2.rectangle(
                connector_mask,
                (max(0, bx0 - 1), max(0, by0 - 1)),
                (min(w, bx1 + 1), min(h, by1 + 1)),
                0,
                -1,
            )
    for _txt, (tx0, ty0, tx1, ty1) in text_blocks:
        cv2.rectangle(
            connector_mask,
            (max(0, tx0 - 1), max(0, ty0 - 1)),
            (min(w, tx1 + 1), min(h, ty1 + 1)),
            0,
            -1,
        )

    # Suppress thin horizontal page/footer rules spanning >78% of width
    horiz_lines = cv2.morphologyEx(
        connector_mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, int(0.65 * w)), 1))
    )
    hl_cnts, _ = cv2.findContours(horiz_lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in hl_cnts:
        hx, hy, hbw, hbh = cv2.boundingRect(cnt)
        if hbw >= 0.72 * w and hbh <= 6 and (hy >= 0.85 * h or hy <= 0.08 * h):
            cv2.rectangle(connector_mask, (hx, max(0, hy - 2)), (hx + hbw, min(h, hy + hbh + 2)), 0, -1)

    connections: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            u, v = nodes[i], nodes[j]
            p_u, p_v = _closest_node_points(u, v)
            dist = math.hypot(p_v[0] - p_u[0], p_v[1] - p_u[1])
            if dist < 6.0:
                continue

            blocked = any(
                _segment_intersects_bbox(p_u, p_v, nodes[k]["anchor_bbox"])
                for k in range(len(nodes))
                if k != i and k != j
            )
            if blocked:
                continue

            dx, dy = p_v[0] - p_u[0], p_v[1] - p_u[1]
            ux, uy = dx / dist, dy / dist
            nx, ny = -uy, ux
            steps = max(12, int(dist / 2.5))
            hits = 0
            cur_gap = 0
            max_gap = 0
            for s in range(steps):
                t = (s + 0.5) / steps
                sx = p_u[0] + t * dx
                sy = p_u[1] + t * dy
                found = False
                for off in range(-7, 8):
                    px = int(round(sx + off * nx))
                    py = int(round(sy + off * ny))
                    if 0 <= px < w and 0 <= py < h and connector_mask[py, px] > 0:
                        found = True
                        break
                if found:
                    hits += 1
                    cur_gap = 0
                else:
                    cur_gap += 1
                    max_gap = max(max_gap, cur_gap)

            coverage = hits / steps
            gap_ratio = max_gap / steps
            if u["shape"] == "box" and v["shape"] == "box":
                min_cov, max_gap_allow = 0.25, 0.45
            elif u["shape"] == "text" or v["shape"] == "text":
                min_cov, max_gap_allow = 0.26, 0.52
            else:
                min_cov, max_gap_allow = (0.42 if dist > 90 else 0.50), 0.34
            if coverage >= min_cov and gap_ratio <= max_gap_allow:
                strict_circles = u["shape"] == "circle" or v["shape"] == "circle"
                directed, u_to_v = _detect_arrow_direction(
                    connector_mask, p_u, p_v, strict_circle_ends=strict_circles
                )
                src_node, dst_node = (u, v) if u_to_v else (v, u)
                pair_key = (src_node["node_id"], dst_node["node_id"])
                if pair_key not in seen_pairs:
                    seen_pairs.add(pair_key)
                    connections.append(
                        {
                            "source_id": src_node["node_id"],
                            "source_text": src_node["text"],
                            "target_id": dst_node["node_id"],
                            "target_text": dst_node["text"],
                            "directed": directed,
                            "relation": "leads_to" if directed else "connected_to",
                        }
                    )

    labeled_nodes = [n for n in nodes if not n["text"].startswith("Node ")]
    if initial_label in {"illustration", "photograph", "picture"} and (
        len(connections) < 2 or len(labeled_nodes) < 2
    ):
        return None

    is_diagram = bool(connections) or (
        len(labeled_nodes) >= 2
        and (
            len([n for n in nodes if n["shape"] == "box"]) >= 2
            or len(circles) >= 2
            or initial_label in {"flow_chart", "diagram"}
        )
    )
    if not is_diagram:
        return None

    has_directed = any(c["directed"] for c in connections)
    if has_directed or len(leaf_boxes) >= 2 or initial_label == "flow_chart":
        diagram_type = "flow_chart"
    else:
        diagram_type = "network_diagram"

    relationships = [
        f"{c['source_text']} {'->' if c['directed'] else '--'} {c['target_text']} ({c['relation']})"
        for c in connections
    ]
    extracted_text = list(
        dict.fromkeys([*(doclang_texts or []), *(n["text"] for n in nodes), *(b.text for b in ocr_boxes)])
    )

    table_data = None
    if connections:
        table_data = _tabledata_from_headers_rows(
            ["Source", "Relationship", "Target"],
            [[c["source_text"], c["relation"], c["target_text"]] for c in connections],
        )
    elif nodes:
        table_data = _tabledata_from_headers_rows(
            ["Node ID", "Node Text", "Shape"],
            [[n["node_id"], n["text"], n["shape"]] for n in nodes],
        )

    return {
        "is_chart": False,
        "is_diagram": True,
        "chart_type": diagram_type,
        "diagram_type": diagram_type,
        "title": fallback_title,
        "x_axis_label": None,
        "y_axis_label": None,
        "legends": [],
        "categories": [n["text"] for n in nodes],
        "labels_detected": extracted_text,
        "extracted_text": extracted_text,
        "nodes": [
            {
                "node_id": n["node_id"],
                "node_text": n["text"],
                "node_shape": n["shape"],
                "x0": int(n["bbox"][0]),
                "y0": int(n["bbox"][1]),
                "x1": int(n["bbox"][2]),
                "y1": int(n["bbox"][3]),
            }
            for n in nodes
        ],
        "connections": connections,
        "relationships": relationships,
        "panels": [],
        "table_data": table_data,
    }


def _build_panel_from_vlm(vlm_res: dict[str, Any], fallback_title: str | None) -> ChartPanelDetails | None:
    """Construct a ChartPanelDetails dynamically from VLM chart output when OpenCV had no panel."""
    subtype = str(vlm_res.get("subtype") or "chart").strip()
    title = vlm_res.get("title") or fallback_title
    x_lbl = vlm_res.get("x_axis_label")
    y_lbl = vlm_res.get("y_axis_label")
    legends = [str(x).strip() for x in (vlm_res.get("legends") or []) if str(x).strip()]
    categories = [str(x).strip() for x in (vlm_res.get("categories") or []) if str(x).strip()]
    raw_series = vlm_res.get("data_series") or []

    series_map: dict[str, dict[str, Any]] = {}
    pct_map: dict[str, dict[str, float]] = {}
    for s_item in raw_series:
        if not isinstance(s_item, dict):
            continue
        s_name = str(s_item.get("series_name") or "Series 1").strip()
        pts = s_item.get("points") or []
        s_dict: dict[str, Any] = {}
        p_dict: dict[str, float] = {}
        for pt in pts:
            if not isinstance(pt, dict):
                continue
            lbl = str(pt.get("point_label") or "").strip()
            if not lbl:
                continue
            if lbl not in categories:
                categories.append(lbl)
            val = pt.get("point_value")
            pct = pt.get("percentage")
            if val is not None:
                s_dict[lbl] = val
            if isinstance(pct, (int, float)):
                p_dict[lbl] = round(float(pct), 2)
        if s_dict or p_dict:
            series_map[s_name] = s_dict
            if p_dict:
                pct_map[s_name] = p_dict
            if s_name not in legends and s_name != "slices":
                legends.append(s_name)

    if not series_map and not categories:
        return None

    col_names = list(series_map.keys()) or legends or ["Value"]
    has_pct = any(pct_map.get(cn) for cn in col_names)
    if len(col_names) == 1 and has_pct:
        headers = [x_lbl or "Category", col_names[0], "Percentage (%)"]
        rows = [
            [
                cat,
                _format_num(float(series_map[col_names[0]][cat]))
                if isinstance(series_map.get(col_names[0], {}).get(cat), (int, float))
                else str(series_map.get(col_names[0], {}).get(cat, "N/A")),
                f"{pct_map[col_names[0]][cat]:.1f}%"
                if cat in pct_map.get(col_names[0], {})
                else "N/A",
            ]
            for cat in categories
        ]
    else:
        headers = [x_lbl or "Category", *col_names]
        rows = []
        for cat in categories:
            row = [cat]
            for cn in col_names:
                val = series_map.get(cn, {}).get(cat)
                if isinstance(val, (int, float)):
                    row.append(_format_num(float(val)))
                elif val is not None:
                    row.append(str(val))
                else:
                    row.append("N/A")
            rows.append(row)

    return ChartPanelDetails(
        chart_type=subtype,
        title=title,
        x_axis_label=x_lbl,
        y_axis_label=y_lbl,
        legends=legends or col_names,
        categories=categories,
        series=series_map,
        percentages=pct_map,
        headers=headers,
        rows=rows,
        notes=[str(n) for n in (vlm_res.get("notes") or []) if str(n).strip()],
    )


def _normalize_vlm_nodes(raw_nodes: list[Any]) -> list[dict[str, Any]]:
    """Normalize VLM node objects into XML-safe dictionaries."""
    out: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_nodes or [], start=1):
        if not isinstance(item, dict):
            continue
        txt = str(item.get("node_text") or "").strip()
        if not txt:
            continue
        out.append(
            {
                "node_id": str(item.get("node_id") or f"N{idx}"),
                "node_text": txt,
                "node_shape": str(item.get("node_shape") or "box"),
                "confidence": round(float(item.get("confidence", 0.85)), 3)
                if isinstance(item.get("confidence"), (int, float))
                else 0.85,
            }
        )
    return out


def _normalize_vlm_connections(raw_conns: list[Any]) -> list[dict[str, Any]]:
    """Normalize VLM connection objects into XML-safe dictionaries."""
    out: list[dict[str, Any]] = []
    for item in raw_conns or []:
        if not isinstance(item, dict):
            continue
        src = str(item.get("source_text") or item.get("source_id") or "").strip()
        dst = str(item.get("target_text") or item.get("target_id") or "").strip()
        if not src or not dst:
            continue
        directed = bool(item.get("directed", True))
        out.append(
            {
                "source_id": str(item.get("source_id") or ""),
                "source_text": src,
                "target_id": str(item.get("target_id") or ""),
                "target_text": dst,
                "directed": directed,
                "relation": str(item.get("relation") or ("leads_to" if directed else "connected_to")),
                "connector_type": str(item.get("connector_type") or ("arrow" if directed else "line")),
                "confidence": round(float(item.get("confidence", 0.85)), 3)
                if isinstance(item.get("confidence"), (int, float))
                else 0.85,
            }
        )
    return out


def _normalize_visual_elements(raw_elems: list[Any]) -> list[dict[str, Any]]:
    """Normalize VLM visual element descriptors into XML-safe dictionaries."""
    out: list[dict[str, Any]] = []
    for item in raw_elems or []:
        if not isinstance(item, dict):
            continue
        elem = str(item.get("element") or "").strip()
        if not elem:
            continue
        out.append(
            {
                "element": elem,
                "role": str(item.get("role") or ""),
                "confidence": round(float(item.get("confidence", 0.85)), 3)
                if isinstance(item.get("confidence"), (int, float))
                else 0.85,
            }
        )
    return out


def _normalize_shapes(raw_shapes: list[Any]) -> list[dict[str, Any]]:
    """Normalize diagram shape descriptors into XML-safe dictionaries."""
    out: list[dict[str, Any]] = []
    for item in raw_shapes or []:
        if not isinstance(item, dict):
            continue
        st = str(item.get("shape_type") or "").strip()
        txt = str(item.get("text") or "").strip()
        if not st and not txt:
            continue
        out.append({"shape_type": st or "shape", "text": txt})
    return out


class ChartDetailAnalyzer:
    """Extracts structured chart, diagram, and image details using RapidOCR + OpenCV + VLM."""

    def __init__(self, *, use_vlm: bool = True) -> None:
        self._ocr: RapidOCR | None = None
        self._vlm: GeminiVisionAnalyzer | None = GeminiVisionAnalyzer() if use_vlm else None

    def _get_ocr(self) -> RapidOCR:
        if self._ocr is None:
            self._ocr = RapidOCR(
                params={
                    "Det.engine_type": EngineType.TORCH,
                    "Cls.engine_type": EngineType.TORCH,
                    "Rec.engine_type": EngineType.TORCH,
                }
            )
        return self._ocr

    def run_ocr(self, image: Image.Image) -> list[OcrBox]:
        """Run RapidOCR on a PIL image and return bounding-box text detections."""
        rgb = np.array(image.convert("RGB"))
        ocr = self._get_ocr()
        res = ocr(rgb)
        boxes: list[OcrBox] = []
        if res and res.boxes is not None and res.txts is not None:
            scores = res.scores if res.scores is not None else [1.0] * len(res.txts)
            for box, txt, score in zip(res.boxes, res.txts, scores):
                xs = [float(pt[0]) for pt in box]
                ys = [float(pt[1]) for pt in box]
                clean_txt = str(txt).strip()
                if clean_txt:
                    boxes.append(
                        OcrBox(
                            text=clean_txt,
                            score=float(score),
                            x0=min(xs),
                            y0=min(ys),
                            x1=max(xs),
                            y1=max(ys),
                        )
                    )
        return boxes

    def analyze_picture(
        self,
        image: Image.Image,
        *,
        initial_label: str | None = None,
        caption: str | None = None,
        doclang_texts: list[str] | None = None,
    ) -> dict[str, Any]:
        """Analyze a cropped figure/chart image and return structured graph details."""
        img_rgb = np.array(image.convert("RGB"))
        img_bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
        h, w = img_bgr.shape[:2]

        ocr_boxes = self.run_ocr(image)
        fallback_title = _clean_caption_title(caption)
        label = (initial_label or "other").lower()

        panels: list[ChartPanelDetails] = []
        plot_boxes = _detect_plot_boxes(img_bgr)

        if label == "pie_chart" or (not plot_boxes and _detect_pie_circles(img_bgr)):
            panels = _extract_pie_charts(img_bgr, ocr_boxes, fallback_title)
            if panels and label == "other":
                label = "pie_chart"
        elif plot_boxes:
            # Share legend across side-by-side panels if one panel holds the legend box
            shared_legends: list[tuple[str, np.ndarray]] = []
            for p_idx, plot_box in enumerate(plot_boxes):
                left_b = 0 if p_idx == 0 else plot_boxes[p_idx - 1][2]
                right_b = w if p_idx + 1 >= len(plot_boxes) else plot_boxes[p_idx + 1][0]
                lgs = _extract_legends_from_boxes(
                    img_bgr, ocr_boxes, (max(0, left_b), 0, min(w, right_b), plot_box[3] + 25)
                )
                if len(lgs) > len(shared_legends):
                    shared_legends = lgs

            for p_idx, plot_box in enumerate(plot_boxes):
                px0, py0, px1, py1 = plot_box
                left_bound = 0 if p_idx == 0 else plot_boxes[p_idx - 1][2]
                right_bound = w if p_idx + 1 >= len(plot_boxes) else plot_boxes[p_idx + 1][0]
                y_scale, x_scale, x_lbl, y_lbl, cat_boxes = _extract_axes_and_categories(
                    ocr_boxes, plot_box, (left_bound, right_bound)
                )
                legends = _extract_legends_from_boxes(
                    img_bgr,
                    ocr_boxes,
                    (max(0, left_bound), 0, min(w, right_bound), py1 + 25),
                ) or shared_legends

                above_texts = [
                    ob.text.strip()
                    for ob in ocr_boxes
                    if ob.y1 <= py0 + 2
                    and px0 - 15 <= ob.cx <= px1 + 15
                    and _parse_numeric_token(ob.text)[0] is None
                ]
                panel_title = (
                    " ".join(above_texts)
                    if above_texts
                    else (
                        f"{fallback_title} (Panel {p_idx + 1})"
                        if len(plot_boxes) > 1 and fallback_title
                        else fallback_title
                    )
                )

                if y_scale is not None:
                    if label == "scatter_chart" or (
                        x_scale is not None and not cat_boxes and label != "line_chart"
                    ):
                        panel = _extract_xy_panel(
                            img_bgr,
                            plot_box,
                            legends,
                            x_scale or AxisScale(False, 1.0, 0.0),
                            y_scale,
                            x_lbl,
                            y_lbl,
                            "line_chart" if label == "line_chart" else "scatter_chart",
                            panel_title,
                        )
                    elif label == "line_chart" and x_scale is not None:
                        panel = _extract_xy_panel(
                            img_bgr,
                            plot_box,
                            legends,
                            x_scale,
                            y_scale,
                            x_lbl,
                            y_lbl,
                            "line_chart",
                            panel_title,
                        )
                    else:
                        panel = _extract_bar_panel(
                            img_bgr,
                            plot_box,
                            legends,
                            y_scale,
                            x_lbl,
                            y_lbl,
                            cat_boxes,
                            panel_title,
                        )
                    panels.append(panel)
                elif cat_boxes:
                    panel = _extract_value_labeled_bar_panel(
                        ocr_boxes,
                        plot_box,
                        x_lbl,
                        y_lbl,
                        cat_boxes,
                        panel_title,
                    )
                    if panel is not None:
                        panels.append(panel)

        if not panels:
            diagram_res = _extract_diagram_details(
                self,
                img_bgr,
                ocr_boxes,
                label,
                fallback_title,
                doclang_texts,
            )
            ocr_conf = (
                round(sum(b.score for b in ocr_boxes) / len(ocr_boxes), 3) if ocr_boxes else 0.0
            )
            ocr_detections = [
                {
                    "text": b.text,
                    "score": round(b.score, 3),
                    "bbox": [round(b.x0, 1), round(b.y0, 1), round(b.x1, 1), round(b.y1, 1)],
                }
                for b in ocr_boxes
            ]
            cv_summary: dict[str, Any] = {}
            if diagram_res is not None:
                cv_summary = {
                    "detected_as": diagram_res.get("diagram_type"),
                    "node_count": len(diagram_res.get("nodes") or []),
                    "connection_count": len(diagram_res.get("connections") or []),
                    "nodes": [n.get("node_text") for n in (diagram_res.get("nodes") or [])],
                }
            vlm_res = (
                self._vlm.analyze_image(
                    image,
                    initial_label=label,
                    caption=caption,
                    ocr_detections=ocr_detections,
                    cv_summary=cv_summary,
                )
                if self._vlm and self._vlm.is_available
                else None
            )

            # Case 1: VLM identifies a chart that OpenCV geometry did not frame
            if vlm_res and vlm_res.get("kind") == "chart":
                vlm_panel = _build_panel_from_vlm(vlm_res, fallback_title)
                if vlm_panel is not None:
                    vlm_conf = vlm_res.get("confidence")
                    fused_conf = (
                        round(float(vlm_conf), 3)
                        if isinstance(vlm_conf, (int, float))
                        else (ocr_conf or 0.8)
                    )
                    sources = (["rapidocr"] if ocr_boxes else []) + ["gemini_vlm"]
                    return {
                        "is_chart": True,
                        "is_diagram": False,
                        "is_general_image": False,
                        "chart_type": vlm_panel.chart_type,
                        "title": vlm_panel.title or fallback_title,
                        "description": str(vlm_res.get("description") or "").strip(),
                        "x_axis_label": vlm_panel.x_axis_label,
                        "y_axis_label": vlm_panel.y_axis_label,
                        "legends": vlm_panel.legends,
                        "categories": vlm_panel.categories,
                        "confidence": fused_conf,
                        "extraction_sources": sources,
                        "extracted_text": list(
                            dict.fromkeys(
                                [
                                    *(doclang_texts or []),
                                    *(b.text for b in ocr_boxes),
                                    *(str(t) for t in (vlm_res.get("extracted_text") or [])),
                                ]
                            )
                        ),
                        "notes": vlm_panel.notes,
                        "panels": [vlm_panel.to_dict()],
                        "table_data": _merge_panel_tables([vlm_panel]),
                    }

            # Case 2: Diagram or flowchart (fuse OpenCV + RapidOCR + VLM)
            if diagram_res is not None or (vlm_res and vlm_res.get("kind") == "diagram"):
                cv_nodes = (diagram_res or {}).get("nodes") or []
                cv_conns = (diagram_res or {}).get("connections") or []
                cv_rels = (diagram_res or {}).get("relationships") or []
                cv_texts = (diagram_res or {}).get("extracted_text") or []

                vlm_nodes = _normalize_vlm_nodes(vlm_res.get("nodes") or []) if vlm_res else []
                vlm_conns = (
                    _normalize_vlm_connections(vlm_res.get("connections") or []) if vlm_res else []
                )
                vlm_shapes = _normalize_shapes(vlm_res.get("shapes") or []) if vlm_res else []
                vlm_rels = (
                    [str(r).strip() for r in (vlm_res.get("relationships") or []) if str(r).strip()]
                    if vlm_res
                    else []
                )
                vlm_texts = (
                    [str(t).strip() for t in (vlm_res.get("extracted_text") or []) if str(t).strip()]
                    if vlm_res
                    else []
                )

                final_nodes = vlm_nodes if len(vlm_nodes) >= len(cv_nodes) or vlm_nodes else cv_nodes
                final_conns = vlm_conns if vlm_conns else cv_conns
                final_rels = (
                    vlm_rels
                    if vlm_rels
                    else (
                        [
                            f"{c['source_text']} {'->' if c['directed'] else '--'} {c['target_text']} ({c['relation']})"
                            for c in final_conns
                        ]
                        or cv_rels
                    )
                )
                final_shapes = vlm_shapes or [
                    {"shape_type": n.get("node_shape", "shape"), "text": n.get("node_text", "")}
                    for n in final_nodes
                    if n.get("node_text")
                ]
                merged_texts = list(
                    dict.fromkeys([*(doclang_texts or []), *cv_texts, *vlm_texts, *(b.text for b in ocr_boxes)])
                )
                diagram_type = (
                    (str(vlm_res.get("subtype")).strip() if vlm_res and vlm_res.get("subtype") else None)
                    or (diagram_res or {}).get("diagram_type")
                    or ("flow_chart" if any(c.get("directed") for c in final_conns) else "network_diagram")
                )

                table_data = None
                if final_conns:
                    table_data = _tabledata_from_headers_rows(
                        ["Source", "Relationship", "Target"],
                        [[c["source_text"], c["relation"], c["target_text"]] for c in final_conns],
                    )
                elif final_nodes:
                    table_data = _tabledata_from_headers_rows(
                        ["Node ID", "Node Text", "Shape"],
                        [[n["node_id"], n["node_text"], n["node_shape"]] for n in final_nodes],
                    )

                sources = []
                if ocr_boxes:
                    sources.append("rapidocr")
                if diagram_res is not None:
                    sources.append("opencv")
                if vlm_res is not None:
                    sources.append("gemini_vlm")
                vlm_conf = vlm_res.get("confidence") if vlm_res else None
                confs = [c for c in (ocr_conf or None, vlm_conf) if isinstance(c, (int, float))]
                fused_conf = round(sum(float(c) for c in confs) / len(confs), 3) if confs else 0.75

                return {
                    "is_chart": False,
                    "is_diagram": True,
                    "is_general_image": False,
                    "chart_type": diagram_type,
                    "diagram_type": diagram_type,
                    "title": (vlm_res.get("title") if vlm_res else None) or fallback_title,
                    "description": str(vlm_res.get("description") or "").strip() if vlm_res else "",
                    "x_axis_label": None,
                    "y_axis_label": None,
                    "legends": [],
                    "categories": [n["node_text"] for n in final_nodes],
                    "labels_detected": merged_texts,
                    "extracted_text": merged_texts,
                    "shapes": final_shapes,
                    "nodes": final_nodes,
                    "connections": final_conns,
                    "relationships": final_rels,
                    "confidence": fused_conf,
                    "extraction_sources": sources or ["opencv"],
                    "notes": [str(n) for n in (vlm_res.get("notes") or [])] if vlm_res else [],
                    "panels": [],
                    "table_data": table_data,
                }

            # Case 3: General image / photograph / illustration
            vlm_texts = (
                [str(t).strip() for t in (vlm_res.get("extracted_text") or []) if str(t).strip()]
                if vlm_res
                else []
            )
            unique_texts = list(dict.fromkeys([*(doclang_texts or []), *(b.text for b in ocr_boxes), *vlm_texts]))
            visual_elems = _normalize_visual_elements(vlm_res.get("visual_elements") or []) if vlm_res else []
            vlm_desc = str(vlm_res.get("description") or "").strip() if vlm_res else ""
            img_subtype = (
                (str(vlm_res.get("subtype")).strip() if vlm_res and vlm_res.get("subtype") else None)
                or label
            )
            sources = []
            if ocr_boxes:
                sources.append("rapidocr")
            if vlm_res is not None:
                sources.append("gemini_vlm")
            vlm_conf = vlm_res.get("confidence") if vlm_res else None
            fused_conf = (
                round(float(vlm_conf), 3)
                if isinstance(vlm_conf, (int, float))
                else (ocr_conf or 0.7)
            )
            return {
                "is_chart": label in CHART_CLASS_LABELS,
                "is_diagram": False,
                "is_general_image": True,
                "chart_type": img_subtype,
                "title": (vlm_res.get("title") if vlm_res else None) or fallback_title,
                "description": vlm_desc,
                "x_axis_label": None,
                "y_axis_label": None,
                "legends": [],
                "categories": [],
                "labels_detected": unique_texts,
                "extracted_text": unique_texts,
                "visual_elements": visual_elems,
                "shapes": [],
                "nodes": [],
                "connections": [],
                "relationships": [],
                "confidence": fused_conf,
                "extraction_sources": sources or ["granite_docling"],
                "notes": [str(n) for n in (vlm_res.get("notes") or [])] if vlm_res else [],
                "panels": [],
                "table_data": None,
            }

        all_legends = list(dict.fromkeys(lg for p in panels for lg in p.legends))
        all_categories = list(dict.fromkeys(ct for p in panels for ct in p.categories))
        x_labels = list(dict.fromkeys(p.x_axis_label for p in panels if p.x_axis_label))
        y_labels = list(dict.fromkeys(p.y_axis_label for p in panels if p.y_axis_label))
        panel_types = list(dict.fromkeys(p.chart_type for p in panels))
        primary_type = panel_types[0] if len(panel_types) == 1 else " + ".join(panel_types)

        ocr_conf = round(sum(b.score for b in ocr_boxes) / len(ocr_boxes), 3) if ocr_boxes else 0.0
        ocr_detections = [
            {
                "text": b.text,
                "score": round(b.score, 3),
                "bbox": [round(b.x0, 1), round(b.y0, 1), round(b.x1, 1), round(b.y1, 1)],
            }
            for b in ocr_boxes
        ]
        cv_summary = {
            "chart_type": primary_type,
            "panel_count": len(panels),
            "title": fallback_title or panels[0].title,
            "x_axis_label": ", ".join(x_labels) if x_labels else None,
            "y_axis_label": ", ".join(y_labels) if y_labels else None,
            "legends": all_legends,
            "categories": all_categories,
        }
        vlm_res = (
            self._vlm.analyze_image(
                image,
                initial_label=label,
                caption=caption,
                ocr_detections=ocr_detections,
                cv_summary=cv_summary,
            )
            if self._vlm and self._vlm.is_available
            else None
        )
        # Supplement missing chart metadata from VLM without overwriting valid OpenCV measurements
        if vlm_res and vlm_res.get("kind") == "chart":
            if not fallback_title and not panels[0].title and vlm_res.get("title"):
                panels[0].title = str(vlm_res["title"]).strip()
            if not x_labels and vlm_res.get("x_axis_label"):
                x_labels = [str(vlm_res["x_axis_label"]).strip()]
                panels[0].x_axis_label = x_labels[0]
            if not y_labels and vlm_res.get("y_axis_label"):
                y_labels = [str(vlm_res["y_axis_label"]).strip()]
                panels[0].y_axis_label = y_labels[0]
            if not all_legends and vlm_res.get("legends"):
                all_legends = [str(x).strip() for x in vlm_res["legends"] if str(x).strip()]
            if not all_categories and vlm_res.get("categories"):
                all_categories = [str(x).strip() for x in vlm_res["categories"] if str(x).strip()]

        table_data = _merge_panel_tables(panels)
        sources = ["rapidocr", "opencv"]
        if vlm_res is not None:
            sources.append("gemini_vlm")
        vlm_conf = vlm_res.get("confidence") if vlm_res else None
        confs = [c for c in (ocr_conf or None, 0.88, vlm_conf) if isinstance(c, (int, float))]
        fused_conf = round(sum(float(c) for c in confs) / len(confs), 3) if confs else 0.85

        return {
            "is_chart": True,
            "is_diagram": False,
            "is_general_image": False,
            "chart_type": primary_type,
            "title": fallback_title or panels[0].title,
            "description": str(vlm_res.get("description") or "").strip() if vlm_res else "",
            "x_axis_label": ", ".join(x_labels) if x_labels else None,
            "y_axis_label": ", ".join(y_labels) if y_labels else None,
            "legends": all_legends,
            "categories": all_categories,
            "confidence": fused_conf,
            "extraction_sources": sources,
            "extracted_text": list(dict.fromkeys([*(doclang_texts or []), *(b.text for b in ocr_boxes)])),
            "notes": [str(n) for n in (vlm_res.get("notes") or [])] if vlm_res else [],
            "panels": [p.to_dict() for p in panels],
            "table_data": table_data,
        }


def _serialize_panels_for_meta(panels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert panel dictionaries into XML-safe structures for DocLang <custom> serialization.

    DocLangMetaSerializer turns every dict key into an XML tag name, so dict keys must
    be fixed ASCII identifiers (never free-form legend or category names with spaces).
    """
    safe_panels: list[dict[str, Any]] = []
    for p in panels:
        series_list: list[dict[str, Any]] = []
        raw_series = p.get("series") or {}
        raw_pcts = p.get("percentages") or {}
        if isinstance(raw_series, dict):
            # Pie charts store {"slices": {cat: {"value": ..., "share_pct_est": ..., "percentage": ...}}}
            if "slices" in raw_series and isinstance(raw_series["slices"], dict):
                points = []
                for cat_name, s_info in raw_series["slices"].items():
                    pt = {"point_label": str(cat_name)}
                    if isinstance(s_info, dict):
                        if s_info.get("value") is not None:
                            pt["point_value"] = str(s_info["value"])
                        if s_info.get("percentage") is not None:
                            pt["percentage"] = str(s_info["percentage"])
                        if s_info.get("share_pct_est") is not None:
                            pt["share_pct_est"] = str(s_info["share_pct_est"])
                    points.append(pt)
                series_list.append({"series_name": "slices", "points": points})
            else:
                for s_name, s_val in raw_series.items():
                    s_pct_map = raw_pcts.get(s_name) if isinstance(raw_pcts, dict) else None
                    points = []
                    if isinstance(s_val, dict) and "point_count" in s_val:
                        points.append(
                            {
                                "point_label": "summary",
                                "point_count": str(s_val.get("point_count", 0)),
                                "x_min": str(s_val.get("x_min", "")),
                                "x_max": str(s_val.get("x_max", "")),
                                "y_min": str(s_val.get("y_min", "")),
                                "y_median": str(s_val.get("y_median", "")),
                                "y_max": str(s_val.get("y_max", "")),
                            }
                        )
                    elif isinstance(s_val, dict):
                        for cat_name, val in s_val.items():
                            if isinstance(val, dict):
                                points.append(
                                    {
                                        "point_label": str(cat_name),
                                        "q1": str(val.get("q1", "")),
                                        "median_est": str(val.get("median_est", "")),
                                        "q3": str(val.get("q3", "")),
                                    }
                                )
                            else:
                                pt = {"point_label": str(cat_name), "point_value": str(val)}
                                if isinstance(s_pct_map, dict) and cat_name in s_pct_map:
                                    pt["percentage"] = str(s_pct_map[cat_name])
                                points.append(pt)
                    series_list.append({"series_name": str(s_name), "points": points})

        safe_panels.append(
            {
                "chart_type": str(p.get("chart_type") or ""),
                "title": str(p.get("title") or ""),
                "x_axis_label": str(p.get("x_axis_label") or ""),
                "y_axis_label": str(p.get("y_axis_label") or ""),
                "legends": [str(x) for x in (p.get("legends") or [])],
                "categories": [str(x) for x in (p.get("categories") or [])],
                "data_series": series_list,
            }
        )
    return safe_panels


def format_chart_description(details: dict[str, Any]) -> str:
    """Format a concise human-readable Markdown/DocLang description of extracted graph details."""
    lines: list[str] = []
    chart_type = details.get("chart_type") or "unknown"
    title = details.get("title")
    x_lbl = details.get("x_axis_label")
    y_lbl = details.get("y_axis_label")
    legends = details.get("legends") or []
    categories = details.get("categories") or []

    lines.append(f"Chart Type: {chart_type}")
    if title:
        lines.append(f"Title: {title}")
    if x_lbl:
        lines.append(f"X-Axis: {x_lbl}")
    if y_lbl:
        lines.append(f"Y-Axis: {y_lbl}")
    if legends:
        lines.append(f"Legends: {', '.join(legends)}")
    if categories:
        lines.append(f"Categories: {', '.join(categories)}")
    if not details.get("is_chart"):
        if details.get("is_diagram"):
            nodes = details.get("nodes") or []
            rels = details.get("relationships") or []
            if nodes:
                lines.append(f"Nodes: {', '.join(n.get('node_text', '') for n in nodes[:15] if n.get('node_text'))}")
            if rels:
                lines.append(f"Relationships: {'; '.join(rels[:15])}")
        else:
            if details.get("description"):
                lines.append(f"Description: {details['description']}")
            elems = details.get("visual_elements") or []
            if elems:
                lines.append(
                    f"Visual Elements: {', '.join(e.get('element', '') for e in elems[:12] if e.get('element'))}"
                )
            elif details.get("labels_detected"):
                lines.append(f"Labels: {', '.join(details['labels_detected'][:20])}")
    if details.get("confidence") is not None:
        lines.append(f"Confidence: {details['confidence']}")
    return " | ".join(lines)


class ChartDetailEnrichmentModel(BaseItemAndImageEnrichmentModel):
    """Docling enrichment model attaching structured graph details to PictureItems."""

    progress_step = EnrichmentStep.CHART_EXTRACTION

    def __init__(self, *, enabled: bool = True, use_vlm: bool = True) -> None:
        self.enabled = enabled
        self.analyzer = ChartDetailAnalyzer(use_vlm=use_vlm)

    def is_processable(self, doc: DoclingDocument, element: NodeItem) -> bool:
        return self.enabled and isinstance(element, PictureItem)

    def __call__(
        self,
        doc: DoclingDocument,
        element_batch: Iterable[ItemAndImageEnrichmentElement],
    ) -> Iterable[NodeItem]:
        for el in element_batch:
            item = el.item
            if not isinstance(item, PictureItem):
                yield item
                continue
            self.enrich_picture(doc, item, el.image)
            yield item

    def enrich_picture(
        self,
        doc: DoclingDocument,
        item: PictureItem,
        image: Image.Image | None = None,
    ) -> dict[str, Any] | None:
        """Analyze one PictureItem image and attach structured chart fields to item.meta."""
        pil_img = image
        if pil_img is None and item.image is not None:
            pil_img = item.image.pil_image
        if pil_img is None:
            pil_img = item.get_image(doc=doc)
        if pil_img is None:
            return None

        initial_label = None
        if item.meta and item.meta.classification:
            initial_label = item.meta.classification.get_main_prediction().class_name

        caption = _get_caption_text(doc, item)
        doclang_texts = _get_doclang_child_texts(doc, item)
        details = self.analyzer.analyze_picture(
            pil_img,
            initial_label=initial_label,
            caption=caption,
            doclang_texts=doclang_texts,
        )

        if item.meta is None or not isinstance(item.meta, PictureMeta):
            item.meta = PictureMeta()

        chart_type = details["chart_type"]
        if details["is_chart"]:
            mapped_label = _map_to_picture_classification_label(chart_type, initial_label)
            if mapped_label is not None and item.meta.classification is None:
                item.meta.classification = PictureClassificationMetaField(
                    predictions=[
                        PictureClassificationPrediction(
                            class_name=mapped_label.value,
                            confidence=0.9,
                        )
                    ]
                )

        table_data = details.pop("table_data", None)
        if table_data is not None:
            item.meta.tabular_chart = TabularChartMetaField(chart_data=table_data)

        item.meta.description = DescriptionMetaField(text=format_chart_description(details))

        serializable_details = {
            "is_chart": bool(details.get("is_chart")),
            "is_diagram": bool(details.get("is_diagram")),
            "is_general_image": bool(details.get("is_general_image")),
            "chart_type": details.get("chart_type") or "other",
            "title": details.get("title") or "",
            "description": details.get("description") or "",
            "x_axis_label": details.get("x_axis_label") or "",
            "y_axis_label": details.get("y_axis_label") or "",
            "legends": details.get("legends") or [],
            "categories": details.get("categories") or [],
            "confidence": str(details.get("confidence")) if details.get("confidence") is not None else "",
            "extraction_sources": details.get("extraction_sources") or [],
            "panels": _serialize_panels_for_meta(details.get("panels") or []),
        }
        if details.get("is_diagram"):
            serializable_details["diagram_type"] = details.get("diagram_type") or chart_type
            serializable_details["extracted_text"] = details.get("extracted_text") or []
            serializable_details["shapes"] = details.get("shapes") or []
            serializable_details["nodes"] = details.get("nodes") or []
            serializable_details["connections"] = details.get("connections") or []
            serializable_details["relationships"] = details.get("relationships") or []
        if details.get("visual_elements"):
            serializable_details["visual_elements"] = details["visual_elements"]
        if details.get("extracted_text") and not details.get("is_diagram"):
            serializable_details["extracted_text"] = details["extracted_text"]
        if details.get("notes"):
            serializable_details["notes"] = details["notes"]
        if details.get("labels_detected"):
            serializable_details["labels_detected"] = details["labels_detected"]

        meta_dict = item.meta.model_dump()
        meta_dict["graph__details"] = serializable_details
        item.meta = PictureMeta.model_validate(meta_dict)
        return serializable_details


def _map_to_picture_classification_label(
    chart_type: str, initial_label: str | None
) -> PictureClassificationLabel | None:
    """Resolve a PictureClassificationLabel matching the detected chart type."""
    for candidate in (initial_label, chart_type.split("+")[0].strip()):
        if not candidate:
            continue
        try:
            return PictureClassificationLabel(candidate)
        except ValueError:
            continue
    return PictureClassificationLabel.BAR_CHART if "bar" in chart_type else None
