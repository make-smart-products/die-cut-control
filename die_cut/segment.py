from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage

from die_cut.background import estimate_background_color, lab_distance_from_background
from die_cut.image_io import ImageData


@dataclass
class DesignRegion:
    label_id: int
    mask: np.ndarray
    bbox: tuple[int, int, int, int]


def _morph_kernel(size: int) -> np.ndarray:
    size = max(3, size | 1)
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))


def _flood_background_mask(bgr: np.ndarray, bg_bgr: np.ndarray, tolerance: float) -> np.ndarray:
    """Mark background pixels reachable from image borders via color similarity."""
    h, w = bgr.shape[:2]
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_lab = cv2.cvtColor(
        np.uint8([[bg_bgr.astype(np.uint8)]]), cv2.COLOR_BGR2LAB
    ).astype(np.float32)[0, 0]

    dist = np.linalg.norm(lab - bg_lab, axis=2)
    similar = dist <= tolerance

    bg = np.zeros((h, w), dtype=np.uint8)
    queue: list[tuple[int, int]] = []

    for x in range(w):
        queue.append((0, x))
        queue.append((h - 1, x))
    for y in range(h):
        queue.append((y, 0))
        queue.append((y, w - 1))

    visited = np.zeros((h, w), dtype=np.uint8)
    while queue:
        y, x = queue.pop()
        if visited[y, x] or not similar[y, x]:
            continue
        visited[y, x] = 1
        bg[y, x] = 255
        if y > 0:
            queue.append((y - 1, x))
        if y + 1 < h:
            queue.append((y + 1, x))
        if x > 0:
            queue.append((y, x - 1))
        if x + 1 < w:
            queue.append((y, x + 1))

    return bg


def _background_tolerance(bg_bgr: np.ndarray) -> float:
    luminance = 0.114 * bg_bgr[0] + 0.587 * bg_bgr[1] + 0.299 * bg_bgr[2]
    if luminance > 200:
        return 22.0
    if luminance > 120:
        return 16.0
    return 12.0


def _build_raw_mask(image: ImageData, bg_bgr: np.ndarray) -> np.ndarray:
    h, w = image.bgr.shape[:2]

    if image.rgba is not None and image.rgba.shape[2] == 4:
        alpha = image.rgba[:, :, 3]
        if np.any(alpha < 250):
            return (alpha > 10).astype(np.uint8) * 255

    tolerance = _background_tolerance(bg_bgr)
    bg_mask = _flood_background_mask(image.bgr, bg_bgr, tolerance)
    mask = cv2.bitwise_not(bg_mask)

    dist = lab_distance_from_background(image.bgr, bg_bgr)
    threshold = max(6.0, tolerance * 0.55)
    color_mask = (dist > threshold).astype(np.uint8) * 255
    orphan_color = cv2.bitwise_and(color_mask, cv2.bitwise_not(bg_mask))
    mask = cv2.bitwise_or(mask, orphan_color)

    gray = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    bg_gray = 0.114 * bg_bgr[0] + 0.587 * bg_bgr[1] + 0.299 * bg_bgr[2]
    dark_lines = (bg_gray - gray) > max(18.0, threshold)
    dark_lines_mask = (dark_lines.astype(np.uint8) * 255)
    orphan_dark = cv2.bitwise_and(dark_lines_mask, cv2.bitwise_not(bg_mask))
    mask = cv2.bitwise_or(mask, orphan_dark)

    close_size = max(5, int(min(h, w) * 0.012) | 1)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, _morph_kernel(close_size), iterations=1)
    return mask


def _solidify_component(
    component_mask: np.ndarray,
    *,
    line_art: bool,
    image_min_dim: int,
) -> np.ndarray:
    fill_size = max(7, int(image_min_dim * (0.035 if line_art else 0.02)) | 1)
    fill_kernel = _morph_kernel(fill_size)
    fill_iters = 3 if line_art else 2

    solid = cv2.dilate(component_mask, fill_kernel, iterations=fill_iters)
    solid = ndimage.binary_fill_holes(solid > 0).astype(np.uint8) * 255

    open_size = max(3, int(image_min_dim * 0.003) | 1)
    solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN, _morph_kernel(open_size), iterations=1)
    return solid


def segment_designs(
    image: ImageData,
    *,
    min_area_ratio: float = 0.001,
) -> tuple[list[DesignRegion], np.ndarray]:
    bg_bgr = estimate_background_color(image.bgr)
    raw_mask = _build_raw_mask(image, bg_bgr)

    h, w = raw_mask.shape
    min_area = max(64, int(h * w * min_area_ratio), int(h * w * 0.003))
    bg_gray = 0.114 * bg_bgr[0] + 0.587 * bg_bgr[1] + 0.299 * bg_bgr[2]
    line_art = bg_gray > 200 and cv2.countNonZero(raw_mask) < h * w * 0.05

    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(raw_mask, connectivity=8)
    designs: list[DesignRegion] = []

    for label_id in range(1, num_labels):
        area = stats[label_id, cv2.CC_STAT_AREA]
        if area < min_area:
            continue
        x = stats[label_id, cv2.CC_STAT_LEFT]
        y = stats[label_id, cv2.CC_STAT_TOP]
        bw = stats[label_id, cv2.CC_STAT_WIDTH]
        bh = stats[label_id, cv2.CC_STAT_HEIGHT]

        pad = max(8, int(min(h, w) * 0.03))
        x0 = max(0, x - pad)
        y0 = max(0, y - pad)
        x1 = min(w, x + bw + pad)
        y1 = min(h, y + bh + pad)

        crop = (labels[y0:y1, x0:x1] == label_id).astype(np.uint8) * 255
        solid_crop = _solidify_component(
            crop,
            line_art=line_art,
            image_min_dim=min(h, w),
        )

        full_mask = np.zeros((h, w), dtype=np.uint8)
        full_mask[y0:y1, x0:x1] = solid_crop
        designs.append(DesignRegion(label_id=label_id, mask=full_mask, bbox=(x, y, bw, bh)))

    designs.sort(key=lambda d: (d.bbox[1], d.bbox[0]))
    return designs, bg_bgr
