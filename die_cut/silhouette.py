from __future__ import annotations

import cv2
import numpy as np
from shapely.geometry import Polygon
from shapely.validation import make_valid

from die_cut.segment import DesignRegion


def _largest_external_contour(mask: np.ndarray) -> np.ndarray:
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        raise ValueError("Silhouette contour not found")
    contour = max(contours, key=cv2.contourArea)
    return contour.reshape(-1, 2).astype(np.float64)


def extract_silhouette_contour(
    design: DesignRegion,
    *,
    offset_mm: float,
    mm_per_px: float,
) -> np.ndarray:
    contour_px = _largest_external_contour(design.mask)
    if len(contour_px) < 3:
        raise ValueError("Silhouette contour too small")

    points_mm = contour_px * mm_per_px
    polygon = Polygon(points_mm)
    if not polygon.is_valid:
        polygon = make_valid(polygon)
        if polygon.geom_type == "MultiPolygon":
            polygon = max(polygon.geoms, key=lambda g: g.area)
        elif polygon.geom_type == "GeometryCollection":
            polys = [g for g in polygon.geoms if g.geom_type == "Polygon"]
            if not polys:
                raise ValueError("Unable to build valid silhouette polygon")
            polygon = max(polys, key=lambda g: g.area)

    offset_px = offset_mm / mm_per_px
    buffered = polygon.buffer(
        offset_mm,
        join_style=1,
        resolution=32,
    )
    if not buffered.is_valid:
        buffered = buffered.buffer(0)

    exterior = np.array(buffered.exterior.coords[:-1], dtype=np.float64)
    return exterior / mm_per_px
