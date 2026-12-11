# -*- coding: utf-8 -*-
"""
通用测试图片生成器
用途：生成不同分辨率、文件大小、格式的图片，用于图片上传或处理功能的边界测试

输出目录: 命令行指定的目录
"""

import os
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

from PIL import Image, ImageDraw, ImageFont

if len(sys.argv) < 2:
    raise SystemExit('用法: python generate_test_images.py <输出目录>')
OUTPUT_DIR = sys.argv[1]

# ============================================================
# 测试矩阵
# ============================================================

TEST_CASES = [
    # (名称, 分辨率 w×h, 格式, 备注)
    # --- 超小分辨率 (预期拦截) ---
    ("01-极小-1x1",        (1, 1),       "PNG",  "极限最小值"),
    ("02-极小-10x10",      (10, 10),     "PNG",  "极小方形"),
    ("03-极小-50x50",      (50, 50),     "PNG",  "小图标级"),
    ("04-极小-100x50",     (100, 50),    "PNG",  "极小横图"),
    ("05-极小-50x100",     (50, 100),    "PNG",  "极小竖图"),
    ("06-示例边界-143x99", (143, 99),    "PNG",  "示例边界分辨率，预期由当前需求决定"),
    ("07-示例边界-143x99", (143, 99),    "JPG",  "同上 JPG 格式"),

    # --- 小分辨率 (边界区域) ---
    ("08-边界-200x200",    (200, 200),   "PNG",  "小方形"),
    ("09-边界-256x256",    (256, 256),   "PNG",  "经典小尺寸"),
    ("10-边界-300x300",    (300, 300),   "PNG",  "接近常见最小值"),
    ("11-边界-400x300",    (400, 300),   "PNG",  "小横图"),

    # --- 中等分辨率 (可能通过) ---
    ("12-中等-512x512",    (512, 512),   "PNG",  "常见最小要求"),
    ("13-中等-640x480",    (640, 480),   "PNG",  "VGA"),
    ("14-中等-800x600",    (800, 600),   "PNG",  "SVGA"),
    ("15-中等-720x720",    (720, 720),   "JPG",  "Instagram 方形"),

    # --- 标准分辨率 (正常通过) ---
    ("16-标准-1024x768",   (1024, 768),  "PNG",  "XGA"),
    ("17-标准-1024x1024",  (1024, 1024), "PNG",  "标准方形"),
    ("18-标准-1280x720",   (1280, 720),  "PNG",  "HD"),
    ("19-标准-1920x1080",  (1920, 1080), "PNG",  "Full HD"),
    ("20-标准-1920x1080",  (1920, 1080), "JPG",  "Full HD JPG"),

    # --- 大分辨率 (可能超限) ---
    ("21-大图-2048x2048",  (2048, 2048), "PNG",  "2K 方形"),
    ("22-大图-2560x1440",  (2560, 1440), "PNG",  "2K"),
    ("23-大图-3840x2160",  (3840, 2160), "JPG",  "4K JPG 压缩"),
    ("24-大图-4096x4096",  (4096, 4096), "PNG",  "4K 方形 (可能超限)"),
    ("25-大图-7680x4320",  (7680, 4320), "JPG",  "8K (大概率超限)"),

    # --- 极端宽高比 ---
    ("26-极端横-2000x100", (2000, 100),  "PNG",  "超宽横幅"),
    ("27-极端竖-100x2000", (100, 2000),  "PNG",  "超高竖幅"),
]

# ============================================================
# 带文件大小控制的测试用例（20MB 边界）
# ============================================================
FILESIZE_CASES = [
    ("28-文件大小-1MB",    1 * 1024 * 1024,    "JPG"),
    ("29-文件大小-5MB",    5 * 1024 * 1024,    "JPG"),
    ("30-文件大小-10MB",   10 * 1024 * 1024,   "JPG"),
    ("31-文件大小-15MB",   15 * 1024 * 1024,   "JPG"),
    ("32-文件大小-19MB",   19 * 1024 * 1024,   "JPG"),
    ("33-文件大小-20MB",   20 * 1024 * 1024,   "JPG"),
    ("34-文件大小-21MB",   21 * 1024 * 1024,   "JPG"),
    ("35-文件大小-5MB",    5 * 1024 * 1024,    "PNG"),
    ("36-文件大小-15MB",   15 * 1024 * 1024,   "PNG"),
]


def create_pattern_image(w, h):
    """生成带渐变+文字标注的测试图片"""
    img = Image.new("RGB", (w, h), color=(45, 85, 155))
    draw = ImageDraw.Draw(img)

    # 简单的对角线分割作为视觉内容
    for i in range(0, max(w, h), max(1, max(w, h) // 200)):
        r = (45 + i % 30) % 256
        g = (85 + i % 50) % 256
        b = (155 + i % 70) % 256
        if i < w and i < h:
            draw.line([(i, 0), (0, i)], fill=(r, g, b), width=2)
        if i < w:
            y2 = h - 1 - i if i < h else 0
            draw.line([(i, h - 1), (w - 1, y2)], fill=(r, g, b), width=2)

    # 中央标注分辨率
    try:
        font_size = max(10, min(w, h) // 15)
        font = ImageFont.truetype("arial.ttf", size=font_size)
    except Exception:
        font = ImageFont.load_default()

    text = f"{w} x {h}"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pos = ((w - tw) // 2, (h - th) // 2)
    # 描边
    for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        draw.text((pos[0] + dx, pos[1] + dy), text, fill="white", font=font)
    draw.text(pos, text, fill="black", font=font)

    return img


def generate_all():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    generated = []

    print("=" * 60)
    print("Generating resolution boundary test images...")
    print("=" * 60)

    for name, size, fmt, note in TEST_CASES:
        w, h = size
        img = create_pattern_image(w, h)
        filename = f"{name}.{fmt.lower()}"
        filepath = os.path.join(OUTPUT_DIR, filename)
        save_fmt = "JPEG" if fmt == "JPG" else fmt
        img.save(filepath, format=save_fmt, quality=95 if fmt == "JPG" else None)
        filesize = os.path.getsize(filepath)
        print(f"  [OK] {filename:<42s} {w:>5d}x{h:<5d} {fmt:>4s}  {filesize/1024:>8.1f}KB  {note}")
        generated.append((filename, w, h, fmt, filesize, note))

    # 文件大小测试
    print()
    print("=" * 60)
    print("Generating filesize boundary test images...")
    print("=" * 60)

    for name, target_bytes, fmt in FILESIZE_CASES:
        filename = f"{name}.{fmt.lower()}"
        filepath = os.path.join(OUTPUT_DIR, filename)

        base_w, base_h = 1024, 1024
        # 用更密集的图案来增大文件
        save_fmt = "JPEG" if fmt == "JPG" else fmt
        img = create_pattern_image(base_w, base_h)
        img.save(filepath, format=save_fmt, quality=95 if fmt == "JPG" else None)

        # 逐步增大分辨率来逼近目标大小
        while os.path.getsize(filepath) < target_bytes * 0.85:
            base_w = int(base_w * 1.25)
            base_h = int(base_h * 1.25)
            if base_w > 12000:
                img = create_pattern_image(base_w // 2, base_h // 2)
                img.save(filepath, format=save_fmt, quality=100 if fmt == "JPG" else None)
                break
            img = create_pattern_image(base_w, base_h)
            img.save(filepath, format=save_fmt, quality=95 if fmt == "JPG" else None)

        filesize = os.path.getsize(filepath)
        target_mb = target_bytes / (1024 * 1024)
        actual_mb = filesize / (1024 * 1024)
        print(f"  [OK] {filename:<42s} target ~{target_mb:.0f}MB -> actual {actual_mb:.2f}MB  ({base_w}x{base_h})")
        generated.append((filename, base_w, base_h, fmt, filesize, f"target ~{target_mb:.0f}MB"))

    # 输出汇总
    print()
    print("=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Output: {OUTPUT_DIR}")
    print(f"Total: {len(generated)} files")
    print()
    print(f"{'#':<4} {'Filename':<45} {'Resolution':<14} {'Format':<6} {'Size':<10} Note")
    print("-" * 110)
    for i, (fn, w, h, fmt, fs, note) in enumerate(generated, 1):
        print(f"{i:<4} {fn:<45} {w}x{h:<8} {fmt:<6} {fs/1024:>7.1f}KB  {note}")

    return generated


if __name__ == "__main__":
    generate_all()
