from __future__ import annotations

import cv2
import numpy as np

from die_cut.image_io import ImageData
from die_cut.segment import DesignRegion


def _white_halo_mask(l_channel: np.ndarray, a_channel: np.ndarray, b_channel: np.ndarray) -> np.ndarray:
    chroma = np.sqrt((a_channel.astype(np.float32) - 128.0) ** 2 + (b_channel.astype(np.float32) - 128.0) ** 2)
    return ((l_channel.astype(np.float32) > 210.0) & (chroma < 18.0)).astype(np.uint8) * 255


def has_kiss_cut_halo(
    design: DesignRegion,
    image: ImageData,
    *,
    min_coverage: float = 0.45,
) -> bool:
    lab = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)

    h, w = design.mask.shape
    ring_size = max(3, int(min(h, w) * 0.006) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ring_size, ring_size))

    dilated = cv2.dilate(design.mask, kernel, iterations=2)
    eroded = cv2.erode(design.mask, kernel, iterations=1)
    ring = cv2.subtract(dilated, eroded)

    if cv2.countNonZero(ring) == 0:
        return False

    white = _white_halo_mask(l_ch, a_ch, b_ch)
    white_in_ring = cv2.bitwise_and(white, ring)
    coverage = cv2.countNonZero(white_in_ring) / max(1, cv2.countNonZero(ring))
    return coverage >= min_coverage


def extract_kiss_cut_contour(
    design: DesignRegion,
    image: ImageData,
) -> np.ndarray:
    lab = cv2.cvtColor(image.bgr, cv2.COLOR_BGR2LAB)
    l_ch, a_ch, b_ch = cv2.split(lab)
    white = _white_halo_mask(l_ch, a_ch, b_ch)

    h, w = design.mask.shape
    expand_size = max(3, int(min(h, w) * 0.008) | 1)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (expand_size, expand_size))

    halo_region = cv2.dilate(design.mask, kernel, iterations=3)
    halo_region = cv2.bitwise_and(halo_region, white)
    combined = cv2.bitwise_or(design.mask, halo_region)
    combined = cv2.dilate(combined, kernel, iterations=1)

    contours, _ = cv2.findContours(combined, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError("Kiss-cut contour not found")

    contour = max(contours, key=cv2.contourArea)
    return contour.reshape(-1, 2).astype(np.float64)
