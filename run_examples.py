#!/usr/bin/env python3
"""Process all images in examples/ and write PDF + preview to out/."""

from __future__ import annotations

import sys
from pathlib import Path

from die_cut.pipeline import process_image

EXAMPLES_DIR = Path(__file__).resolve().parent / "examples"
OUT_DIR = Path(__file__).resolve().parent / "out"


def main() -> int:
    if not EXAMPLES_DIR.is_dir():
        print(f"Examples directory not found: {EXAMPLES_DIR}", file=sys.stderr)
        return 1

    images = sorted(
        p for p in EXAMPLES_DIR.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if not images:
        print(f"No images found in {EXAMPLES_DIR}", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0

    for image_path in images:
        stem = image_path.stem.replace(" ", "_")
        pdf_path = OUT_DIR / f"{stem}_cut.pdf"
        preview_path = OUT_DIR / f"{stem}_preview.png"
        print(f"\n=== {image_path.name} ===")
        try:
            result = process_image(
                image_path,
                output_pdf=pdf_path,
                preview_path=preview_path,
            )
            for idx, contour in enumerate(result.contours, start=1):
                print(f"  contour {idx}: {contour.mode}, {len(contour.contour_px)} pts")
            print(f"  -> {pdf_path.name}, {preview_path.name}")
        except Exception as exc:
            print(f"  FAILED: {exc}", file=sys.stderr)
            failed += 1

    print(f"\nDone: {len(images) - failed}/{len(images)} succeeded, output in {OUT_DIR}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
