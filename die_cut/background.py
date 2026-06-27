from __future__ import annotations

import cv2
import numpy as np


def estimate_background_color(bgr: np.ndarray, margin_ratio: float = 0.08) -> np.ndarray:
    """Median BGR color sampled from corners and image edges."""
    h, w = bgr.shape[:2]
    margin_x = max(1, int(w * margin_ratio))
    margin_y = max(1, int(h * margin_ratio))

    strips = [
        bgr[:margin_y, :margin_x],
        bgr[:margin_y, w - margin_x :],
        bgr[h - margin_y :, :margin_x],
        bgr[h - margin_y :, w - margin_x :],
        bgr[:margin_y, :],
        bgr[h - margin_y :, :],
        bgr[:, :margin_x],
        bgr[:, w - margin_x :],
    ]
    samples = np.vstack([s.reshape(-1, 3) for s in strips if s.size])
    return np.median(samples, axis=0).astype(np.float32)


def lab_distance_from_background(bgr: np.ndarray, bg_bgr: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    bg_lab = cv2.cvtColor(
        np.uint8([[bg_bgr.astype(np.uint8)]]), cv2.COLOR_BGR2LAB
    ).astype(np.float32)[0, 0]
    return np.linalg.norm(lab - bg_lab, axis=2)
