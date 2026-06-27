#!/usr/bin/env python3
"""Generate die-cut CutContour PDF from a raster image."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from die_cut.pipeline import process_image


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Build vector die-cut contours (CutContour spot color) from a raster image.",
    )
    parser.add_argument("input", type=Path, help="Input PNG/JPG image")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output PDF path")
    parser.add_argument("--preview", type=Path, help="Optional PNG preview with contour overlay")
    parser.add_argument("--width-mm", type=float, help="Physical width in mm (overrides metadata)")
    parser.add_argument("--height-mm", type=float, help="Physical height in mm (overrides metadata)")
    parser.add_argument("--dpi", type=float, default=300.0, help="Fallback DPI when metadata is missing")
    parser.add_argument("--offset-mm", type=float, default=3.0, help="Outward offset for silhouette mode")
    parser.add_argument(
        "--min-area-ratio",
        type=float,
        default=0.001,
        help="Minimum design area as fraction of image area",
    )
    parser.add_argument(
        "--kiss-cut-min-coverage",
        type=float,
        default=0.45,
        help="Minimum white-halo coverage to use kiss-cut mode",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.input.is_file():
        print(f"Error: input file not found: {args.input}", file=sys.stderr)
        return 1

    try:
        result = process_image(
            args.input,
            output_pdf=args.output,
            preview_path=args.preview,
            width_mm=args.width_mm,
            height_mm=args.height_mm,
            fallback_dpi=args.dpi,
            offset_mm=args.offset_mm,
            min_area_ratio=args.min_area_ratio,
            kiss_cut_min_coverage=args.kiss_cut_min_coverage,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Input:  {args.input}")
    print(f"Size:   {result.image.width_mm:.2f} x {result.image.height_mm:.2f} mm")
    print(f"DPI:    {result.image.dpi:.1f}")
    print(f"Output: {args.output}")
    for idx, contour in enumerate(result.contours, start=1):
        print(f"  Contour {idx}: {contour.mode}, {len(contour.contour_px)} points")
    if args.preview:
        print(f"Preview: {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
