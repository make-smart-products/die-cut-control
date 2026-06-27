from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


@dataclass
class ImageData:
    bgr: np.ndarray
    rgba: np.ndarray | None
    width_px: int
    height_px: int
    width_mm: float
    height_mm: float
    mm_per_px: float
    dpi: float
    source_path: Path


def _read_dpi(path: Path) -> float | None:
    with Image.open(path) as img:
        dpi_x, dpi_y = img.info.get("dpi", (None, None))
        if dpi_x and dpi_y:
            return float((dpi_x + dpi_y) / 2.0)
        if hasattr(img, "info"):
            for key in ("x_resolution", "y_resolution"):
                val = img.info.get(key)
                if val:
                    return float(val)
    return None


def _resolve_physical_size(
    width_px: int,
    height_px: int,
    dpi: float | None,
    fallback_dpi: float,
    width_mm: float | None,
    height_mm: float | None,
) -> tuple[float, float, float]:
    aspect = width_px / height_px

    if width_mm is not None and height_mm is not None:
        return width_mm, height_mm, width_mm / width_px

    if width_mm is not None:
        w_mm = width_mm
        h_mm = width_mm / aspect
        return w_mm, h_mm, w_mm / width_px

    if height_mm is not None:
        h_mm = height_mm
        w_mm = height_mm * aspect
        return w_mm, h_mm, w_mm / width_px

    effective_dpi = dpi if dpi and dpi > 0 else fallback_dpi
    w_mm = width_px / effective_dpi * 25.4
    h_mm = height_px / effective_dpi * 25.4
    return w_mm, h_mm, w_mm / width_px


def load_image(
    path: str | Path,
    *,
    width_mm: float | None = None,
    height_mm: float | None = None,
    fallback_dpi: float = 300.0,
) -> ImageData:
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(f"Input image not found: {source}")

    rgba = cv2.imread(str(source), cv2.IMREAD_UNCHANGED)
    if rgba is None:
        raise ValueError(f"Unable to read image: {source}")

    if rgba.ndim == 2:
        bgr = cv2.cvtColor(rgba, cv2.COLOR_GRAY2BGR)
        rgba4 = None
    elif rgba.shape[2] == 4:
        bgr = cv2.cvtColor(rgba, cv2.COLOR_BGRA2BGR)
        rgba4 = rgba
    else:
        bgr = rgba
        rgba4 = None

    height_px, width_px = bgr.shape[:2]
    dpi = _read_dpi(source)
    w_mm, h_mm, mm_per_px = _resolve_physical_size(
        width_px, height_px, dpi, fallback_dpi, width_mm, height_mm
    )

    return ImageData(
        bgr=bgr,
        rgba=rgba4,
        width_px=width_px,
        height_px=height_px,
        width_mm=w_mm,
        height_mm=h_mm,
        mm_per_px=mm_per_px,
        dpi=dpi or fallback_dpi,
        source_path=source,
    )
