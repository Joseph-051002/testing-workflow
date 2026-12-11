"""Convert a bounded subset of Markdown reports/manuals to DOCX."""

import argparse
import re
from pathlib import Path


IMAGE = re.compile(r"^!\[([^]]*)\]\(([^)]+)\)$")
LINK = re.compile(r"\[([^]]+)\]\([^)]+\)")


def plain(value):
    value = LINK.sub(r"\1", value)
    return re.sub(r"\*\*|`", "", value)


def convert(source, destination):
    from docx import Document
    from docx.shared import Inches

    lines = source.read_text(encoding="utf-8").splitlines()
    doc = Document()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        match = IMAGE.fullmatch(line)
        if match:
            path = (source.parent / match.group(2)).resolve()
            if not path.is_file():
                raise FileNotFoundError(f"图片不存在：{path}")
            doc.add_picture(str(path), width=Inches(5.7))
            if match.group(1):
                doc.add_paragraph(match.group(1))
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            if level <= 4 and line[level:level + 1] == " ":
                doc.add_heading(plain(line[level + 1:]), level=min(level, 4))
            else:
                doc.add_paragraph(plain(line))
        elif line.startswith("| ") and index + 1 < len(lines) and re.match(r"^\|[\s|:-]+\|$", lines[index + 1].strip()):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                    rows.append(cells)
                index += 1
            if rows:
                width = max(map(len, rows))
                table = doc.add_table(rows=0, cols=width)
                table.style = "Table Grid"
                for row in rows:
                    cells = table.add_row().cells
                    for column, value in enumerate(row):
                        cells[column].text = plain(value)
            continue
        elif re.match(r"^[-*] ", line):
            doc.add_paragraph(plain(line[2:]), style="List Bullet")
        elif re.match(r"^\d+\. ", line):
            doc.add_paragraph(plain(re.sub(r"^\d+\. ", "", line)), style="List Number")
        else:
            doc.add_paragraph(plain(line.lstrip("> ")))
        index += 1
    destination.parent.mkdir(parents=True, exist_ok=True)
    doc.save(destination)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    if not args.source.is_file() or args.source.suffix.lower() != ".md":
        parser.error("输入必须是现有 Markdown 文件")
    if args.destination.suffix.lower() != ".docx":
        parser.error("输出必须是 .docx")
    try:
        convert(args.source, args.destination)
    except ImportError as exc:
        parser.error(f"需要 python-docx：{exc}")
    print(args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
