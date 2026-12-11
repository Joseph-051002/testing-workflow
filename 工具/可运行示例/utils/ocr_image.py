"""OCR images using an optional local engine; never uploads images."""

import argparse
from pathlib import Path


EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as exc:
        parser.error(f"需要 rapidocr-onnxruntime：{exc}")
    files = ([args.path] if args.path.is_file() else sorted(p for p in args.path.rglob("*") if p.is_file())) if args.path.exists() else []
    files = [path for path in files if path.suffix.lower() in EXTENSIONS]
    if not files:
        parser.error("没有可识别的图片")
    engine = RapidOCR()
    blocks = []
    for path in files:
        result, _ = engine(str(path))
        rows = []
        for box, value, confidence in result or []:
            y = min(point[1] for point in box)
            x = min(point[0] for point in box)
            rows.append((y, x, str(value), float(confidence)))
        rows.sort(key=lambda row: (round(row[0] / 15), row[1]))
        blocks.append(f"## {path.name}\n" + "\n".join(f"{value} [置信度 {score:.2f}]" for _, _, value, score in rows))
    output = "\n\n".join(blocks)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
