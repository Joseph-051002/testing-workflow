"""Create neutral image fixtures at requested sizes."""

import argparse
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--sizes", default="1x1,100x100,1920x1080")
    args = parser.parse_args()
    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        parser.error(f"需要 Pillow：{exc}")
    sizes = []
    for item in args.sizes.split(","):
        try:
            width, height = (int(x) for x in item.lower().split("x"))
        except ValueError:
            parser.error(f"尺寸格式错误：{item}")
        if not (1 <= width <= 8000 and 1 <= height <= 8000):
            parser.error(f"尺寸超出 1–8000：{item}")
        sizes.append((width, height))
    args.output.mkdir(parents=True, exist_ok=True)
    for width, height in sizes:
        image = Image.new("RGB", (width, height), "#3b82f6")
        if width >= 120 and height >= 40:
            ImageDraw.Draw(image).text((10, 10), f"{width} x {height}", fill="white")
        target = args.output / f"fixture-{width}x{height}.png"
        image.save(target)
        print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
