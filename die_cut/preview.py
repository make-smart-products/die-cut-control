from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from die_cut.image_io import ImageData


def save_preview_overlay(
    image: ImageData,
    contours_px: list[np.ndarray],
    output_path: str | Path,
) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    overlay = image.bgr.copy()
    for contour in contours_px:
        if len(contour) < 3:
            continue
        pts = contour.astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(overlay, [pts], isClosed=True, color=(0, 0, 255), thickness=2)

    cv2.imwrite(str(output), overlay)
