"""Read user-supplied DOCX/XLSX/CSV into bounded Markdown for AI review."""

import argparse
import csv
import json
from pathlib import Path


def markdown_table(rows):
    if not rows:
        return "（空表）"
    width = max(map(len, rows))
    normalized = [[str(row[i] if i < len(row) and row[i] is not None else "").replace("|", "\\|").replace("\n", " ") for i in range(width)] for row in rows]
    return "\n".join(["| " + " | ".join(normalized[0]) + " |", "| " + " | ".join("---" for _ in range(width)) + " |", *("| " + " | ".join(row) + " |" for row in normalized[1:])])


def read_csv(path, max_rows, max_cols):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source)
        return markdown_table([row[:max_cols] for _, row in zip(range(max_rows), reader)])


def read_excel(path, sheet, max_rows, max_cols):
    if path.suffix.lower() == ".xls":
        import xlrd
        workbook = xlrd.open_workbook(path)
        target = workbook.sheet_by_name(sheet) if sheet else workbook.sheet_by_index(0)
        rows = [target.row_values(i, 0, min(max_cols, target.ncols)) for i in range(min(max_rows, target.nrows))]
        return f"# {target.name}\n\n{markdown_table(rows)}"
    import openpyxl
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        target = workbook[sheet] if sheet else workbook.active
        rows = [list(row)[:max_cols] for _, row in zip(range(max_rows), target.values)]
        return f"# {target.title}\n\n{markdown_table(rows)}"
    finally:
        workbook.close()


def read_docx(path, max_rows, max_cols=None):
    from docx import Document
    doc = Document(path)
    lines = []
    for paragraph in doc.paragraphs[:max_rows]:
        value = paragraph.text.strip()
        if not value:
            continue
        style = paragraph.style.name.lower() if paragraph.style else ""
        level = 2 if "heading 1" in style else (3 if "heading 2" in style else 0)
        lines.append(f"{'#' * level} {value}" if level else value)
    for table in doc.tables[:max_rows]:
        rows = [[cell.text for cell in row.cells[:max_cols]] for row in table.rows[:max_rows]]
        lines.append(markdown_table(rows))
    return "\n\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--sheet")
    parser.add_argument("--max-rows", type=int, default=200)
    parser.add_argument("--max-cols", type=int, default=30)
    parser.add_argument("--json", action="store_true", help="把结果包装为 JSON 对象")
    args = parser.parse_args()
    if not args.path.is_file():
        parser.error("文件不存在")
    if args.max_rows < 1 or args.max_cols < 1:
        parser.error("行列上限须大于零")
    suffix = args.path.suffix.lower()
    try:
        if suffix == ".csv":
            content = read_csv(args.path, args.max_rows, args.max_cols)
        elif suffix in {".xlsx", ".xlsm", ".xls"}:
            content = read_excel(args.path, args.sheet, args.max_rows, args.max_cols)
        elif suffix == ".docx":
            content = read_docx(args.path, args.max_rows, args.max_cols)
        else:
            parser.error("只支持 .docx/.xlsx/.xlsm/.xls/.csv")
    except ImportError as exc:
        parser.error(f"缺少可选依赖：{exc}")
    print(json.dumps({"file": args.path.name, "content": content}, ensure_ascii=False, indent=2) if args.json else content)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
