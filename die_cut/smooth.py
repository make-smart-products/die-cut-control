from __future__ import annotations

import numpy as np
from scipy.interpolate import splprep, splev
from shapely.geometry import LineString, Polygon


def _chaikin(points: np.ndarray, iterations: int) -> np.ndarray:
    result = points.copy()
    for _ in range(iterations):
        if len(result) < 3:
            break
        new_pts: list[np.ndarray] = []
        closed = np.vstack([result, result[0]])
        for i in range(len(closed) - 1):
            p0 = closed[i]
            p1 = closed[i + 1]
            new_pts.append(0.75 * p0 + 0.25 * p1)
            new_pts.append(0.25 * p0 + 0.75 * p1)
        result = np.array(new_pts)
    return result


def _resample_closed(points: np.ndarray, count: int) -> np.ndarray:
    line = LineString(np.vstack([points, points[0]]))
    if line.length == 0:
        return points
    distances = np.linspace(0, line.length, count, endpoint=False)
    sampled = [line.interpolate(d).coords[0] for d in distances]
    return np.array(sampled, dtype=np.float64)


def smooth_contour_px(
    contour_px: np.ndarray,
    mm_per_px: float,
    *,
    simplify_mm: float = 0.15,
    chaikin_iterations: int = 2,
    spline_points: int = 240,
) -> np.ndarray:
    if len(contour_px) < 4:
        return contour_px

    points_mm = contour_px * mm_per_px
    polygon = Polygon(points_mm)
    if not polygon.is_valid or polygon.area <= 0:
        return contour_px

    simplified = polygon.simplify(simplify_mm, preserve_topology=True)
    if simplified.is_empty:
        return contour_px

    if simplified.geom_type == "Polygon":
        coords = np.array(simplified.exterior.coords[:-1], dtype=np.float64)
    else:
        return contour_px

    if len(coords) < 4:
        return contour_px / mm_per_px

    smoothed = _chaikin(coords, chaikin_iterations)
    if len(smoothed) < 8:
        return smoothed / mm_per_px

    closed = np.vstack([smoothed, smoothed[0]])
    try:
        tck, _ = splprep(
            [closed[:, 0], closed[:, 1]],
            s=len(smoothed) * simplify_mm * 0.35,
            per=True,
            k=3,
        )
        u_fine = np.linspace(0, 1, spline_points, endpoint=False)
        x, y = splev(u_fine, tck)
        spline_pts = np.column_stack([x, y])
    except Exception:
        spline_pts = _resample_closed(smoothed, spline_points)

    final_poly = Polygon(spline_pts).simplify(simplify_mm * 0.5, preserve_topology=True)
    if final_poly.is_empty or final_poly.geom_type != "Polygon":
        return spline_pts / mm_per_px

    final_coords = np.array(final_poly.exterior.coords[:-1], dtype=np.float64)
    return final_coords / mm_per_px


def contour_px_to_mm(contour_px: np.ndarray, mm_per_px: float) -> np.ndarray:
    return contour_px * mm_per_px
