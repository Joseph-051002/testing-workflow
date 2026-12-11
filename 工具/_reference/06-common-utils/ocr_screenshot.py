#!/usr/bin/env python3
"""OCR 截图文字提取工具 —— 图片转文字，纯文本模型也能"看"截图。

背景:
    当前 AI 模型（DeepSeek）不支持图片输入，一贴图就报 400。
    测试截图基本是 App 界面/报错弹窗/日志，都是文字。
    本工具用 RapidOCR 把图片里的文字提出来，贴给模型即可。

用法:
    python ocr_screenshot.py <图片路径或文件夹> [选项]

    单张图:
        python ocr_screenshot.py app截图.png
    整个文件夹（按顺序识别所有图片）:
        python ocr_screenshot.py ./截图/
    识别后复制到剪贴板（Windows 直接 Ctrl+V）:
        python ocr_screenshot.py app截图.png --clip
    识别结果保存到文件:
        python ocr_screenshot.py app截图.png -o 结果.txt

    Windows 快捷: 把图片直接拖到同目录的 ocr_screenshot.bat 上。

依赖:
    pip install -i https://pypi.tuna.tsinghua.edu.cn/simple rapidocr-onnxruntime pyperclip
"""
import argparse
import sys
from pathlib import Path

# 支持的图片扩展名
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif", ".tif", ".tiff"}


def build_engine():
    """初始化 OCR 引擎（首次加载模型较慢，只初始化一次）"""
    from rapidocr_onnxruntime import RapidOCR
    return RapidOCR()


def ocr_image(engine, img_path: Path) -> list:
    """识别单张图片，返回 [(文字, 置信度, y坐标, x坐标), ...] 按阅读顺序排序"""
    result, _ = engine(str(img_path))
    if not result:
        return []
    # result 每行: [box(4点坐标), 文字, 置信度]
    rows = []
    for box, text, score in result:
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        rows.append((text.strip(), float(score), min(ys), min(xs)))
    # 按阅读顺序：先从上到下，再从左到右（同一行的 y 差在 15px 内视为同行）
    rows.sort(key=lambda r: (round(r[2] / 15), r[3]))
    return rows


def collect_images(path: Path) -> list:
    """收集要识别的图片列表（文件 → 单张；文件夹 → 递归收集）"""
    if path.is_file():
        if path.suffix.lower() in IMAGE_EXTS:
            return [path]
        print(f"[跳过] 不是支持的图片格式: {path}")
        return []
    if path.is_dir():
        imgs = sorted(
            p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS
        )
        return imgs
    return []


def format_block(rows: list) -> str:
    """把识别结果拼成文本块（带置信度 < 0.8 的标记，方便人工复核）"""
    lines = []
    for text, score, _y, _x in rows:
        mark = "" if score >= 0.8 else f"  ⚠({score:.2f})"
        lines.append(f"{text}{mark}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="OCR 截图文字提取：图片转文字，供纯文本模型使用",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__.split("背景:")[1].split("依赖:")[0],
    )
    parser.add_argument("path", help="图片文件或文件夹路径（支持拖拽）")
    parser.add_argument("--clip", action="store_true", help="识别后复制到剪贴板")
    parser.add_argument("-o", "--output", help="把识别结果写入文本文件")
    parser.add_argument("--quiet", action="store_true", help="只输出识别文字，不打印日志")
    args = parser.parse_args(argv)

    target = Path(args.path)
    images = collect_images(target)
    if not images:
        print("[失败] 没有找到可识别的图片。")
        return 1

    if not args.quiet:
        print(f"[OCR] 共 {len(images)} 张图片，加载模型中（首次约 3~10 秒）...")
    engine = build_engine()

    all_text = []
    for i, img in enumerate(images, 1):
        rows = ocr_image(engine, img)
        block = format_block(rows)
        if not args.quiet:
            print(f"\n{'='*60}")
            print(f"[{i}/{len(images)}] {img.name}  识别到 {len(rows)} 行文字")
            print("=" * 60)
        print(block)
        all_text.append(f"### {img.name}\n{block}")

    combined = "\n\n".join(all_text)

    if args.clip:
        try:
            import pyperclip
            pyperclip.copy(combined)
            print(f"\n[已复制] {len(combined)} 字符已写入剪贴板，直接 Ctrl+V 粘贴。")
        except Exception as e:
            print(f"\n[剪贴板失败] {e}（结果仍显示在上方）")

    if args.output:
        Path(args.output).write_text(combined, encoding="utf-8")
        print(f"[已保存] {args.output}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
