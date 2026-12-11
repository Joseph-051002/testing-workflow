"""Word 文档读取工具 —— 将 .docx 内容导出为 Markdown/纯文本"""
import argparse
import sys
from pathlib import Path

try:
    from docx import Document
except ImportError:
    print("❌ 缺少 python-docx 库，请运行: pip install python-docx")
    sys.exit(1)


def sanitize(text: str) -> str:
    """移除无法编码的字符（Wingdings/私有使用区/控制字符）"""
    if not text:
        return text
    result = []
    for ch in text:
        cp = ord(ch)
        # 跳过私有使用区 (U+E000-U+F8FF)
        if 0xE000 <= cp <= 0xF8FF:
            continue
        # 跳过 C0 控制字符(除 \t \n \r)
        if cp < 0x20 and cp not in (0x09, 0x0A, 0x0D):
            continue
        result.append(ch)
    return ''.join(result)


def read_docx(filepath: str, output_format: str = "markdown") -> str:
    """
    读取 .docx 文件并返回格式化内容。

    Args:
        filepath: .docx 文件路径
        output_format: "markdown" | "text" | "json"

    Returns:
        格式化后的文档内容字符串
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {filepath}")
    if path.suffix.lower() != ".docx":
        raise ValueError(f"仅支持 .docx 文件，当前: {path.suffix}")

    doc = Document(filepath)

    if output_format == "json":
        return _to_json(doc, path.name)

    lines = []
    if output_format == "markdown":
        lines.append(f"# {sanitize(path.stem)}\n")

    for para in doc.paragraphs:
        text = sanitize(para.text).strip()
        if not text:
            lines.append("")
            continue

        style = para.style.name.lower() if para.style else ""

        if output_format == "markdown":
            if "heading 1" in style or style == "heading1":
                lines.append(f"## {text}\n")
            elif "heading 2" in style or style == "heading2":
                lines.append(f"### {text}\n")
            elif "heading 3" in style or style == "heading3":
                lines.append(f"#### {text}\n")
            elif "heading" in style:
                lines.append(f"**{text}**\n")
            elif "list" in style:
                lines.append(f"- {text}")
            else:
                lines.append(text)
        else:
            lines.append(text)

    # 处理表格
    for table in doc.tables:
        if output_format == "markdown":
            lines.append("")
            header = "| " + " | ".join(sanitize(cell.text).strip() for cell in table.rows[0].cells) + " |"
            sep = "|" + "|".join("---" for _ in table.rows[0].cells) + "|"
            lines.append(header)
            lines.append(sep)
            for row in table.rows[1:]:
                lines.append("| " + " | ".join(sanitize(cell.text).strip() for cell in row.cells) + " |")
            lines.append("")
        else:
            for row in table.rows:
                lines.append("\t".join(sanitize(cell.text).strip() for cell in row.cells))

    return "\n".join(lines)


def _to_json(doc, filename: str) -> str:
    """导出为 JSON 结构"""
    import json

    paragraphs = []
    for para in doc.paragraphs:
        text = sanitize(para.text).strip()
        if text:
            paragraphs.append({
                "text": text,
                "style": para.style.name if para.style else "Normal"
            })

    tables = []
    for table in doc.tables:
        rows = []
        for row in table.rows:
            rows.append([sanitize(cell.text).strip() for cell in row.cells])
        tables.append(rows)

    return json.dumps({
        "filename": sanitize(filename),
        "paragraphs": paragraphs,
        "tables": tables
    }, ensure_ascii=False, indent=2)


def main():
    # 强制 UTF-8 输出，避免 GBK 编码错误
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="读取 Word (.docx) 文件")
    parser.add_argument("filepath", help=".docx 文件路径")
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "text", "json"],
        default="markdown",
        help="输出格式 (默认: markdown)"
    )
    args = parser.parse_args()

    try:
        content = read_docx(args.filepath, args.format)
        print(content)
    except Exception as e:
        print(f"❌ 读取失败: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
