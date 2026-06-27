from __future__ import annotations

from pathlib import Path

import numpy as np
from reportlab.lib.colors import PCMYKColor
from reportlab.pdfgen import canvas

CUT_CONTOUR_COLOR = PCMYKColor(0, 1, 0, 0, spotName="CutContour", density=100)


def export_cut_contour_pdf(
    contours_mm: list[np.ndarray],
    *,
    page_width_mm: float,
    page_height_mm: float,
    output_path: str | Path,
    stroke_width_mm: float = 0.1,
) -> None:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    pdf = canvas.Canvas(str(output), pagesize=(page_width_mm, page_height_mm))
    pdf.setStrokeColor(CUT_CONTOUR_COLOR)
    pdf.setFillColor(CUT_CONTOUR_COLOR)
    pdf.setLineWidth(stroke_width_mm)

    for contour in contours_mm:
        if len(contour) < 3:
            continue
        path = pdf.beginPath()
        x0, y0 = contour[0]
        pdf_y0 = page_height_mm - y0
        path.moveTo(x0, pdf_y0)
        for x, y in contour[1:]:
            path.lineTo(x, page_height_mm - y)
        path.close()
        pdf.drawPath(path, stroke=1, fill=0)

    pdf.save()
