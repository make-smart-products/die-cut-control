from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from die_cut.image_io import ImageData, load_image
from die_cut.kiss_cut import extract_kiss_cut_contour, has_kiss_cut_halo
from die_cut.pdf_export import export_cut_contour_pdf
from die_cut.preview import save_preview_overlay
from die_cut.segment import segment_designs
from die_cut.silhouette import extract_silhouette_contour
from die_cut.smooth import contour_px_to_mm, smooth_contour_px


@dataclass
class ContourResult:
    contour_px: np.ndarray
    contour_mm: np.ndarray
    mode: str


@dataclass
class ProcessResult:
    image: ImageData
    contours: list[ContourResult]


def process_image(
    input_path: str | Path,
    *,
    output_pdf: str | Path,
    preview_path: str | Path | None = None,
    width_mm: float | None = None,
    height_mm: float | None = None,
    fallback_dpi: float = 300.0,
    offset_mm: float = 3.0,
    min_area_ratio: float = 0.001,
    kiss_cut_min_coverage: float = 0.45,
) -> ProcessResult:
    image = load_image(
        input_path,
        width_mm=width_mm,
        height_mm=height_mm,
        fallback_dpi=fallback_dpi,
    )
    designs, _ = segment_designs(image, min_area_ratio=min_area_ratio)
    if not designs:
        raise ValueError(f"No designs detected in {input_path}")

    results: list[ContourResult] = []
    for design in designs:
        if has_kiss_cut_halo(design, image, min_coverage=kiss_cut_min_coverage):
            contour_px = extract_kiss_cut_contour(design, image)
            mode = "kiss-cut"
        else:
            contour_px = extract_silhouette_contour(
                design,
                offset_mm=offset_mm,
                mm_per_px=image.mm_per_px,
            )
            mode = "silhouette"

        smoothed_px = smooth_contour_px(contour_px, image.mm_per_px)
        results.append(
            ContourResult(
                contour_px=smoothed_px,
                contour_mm=contour_px_to_mm(smoothed_px, image.mm_per_px),
                mode=mode,
            )
        )

    export_cut_contour_pdf(
        [r.contour_mm for r in results],
        page_width_mm=image.width_mm,
        page_height_mm=image.height_mm,
        output_path=output_pdf,
    )

    if preview_path:
        save_preview_overlay(image, [r.contour_px for r in results], preview_path)

    return ProcessResult(image=image, contours=results)
