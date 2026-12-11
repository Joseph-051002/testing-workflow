"""Excel 表格读取工具 —— 将 .xlsx/.xls 内容导出为 Markdown/CSV/JSON"""
import argparse
import sys
from pathlib import Path

try:
    import openpyxl
except ImportError:
    openpyxl = None

try:
    import xlrd
except ImportError:
    xlrd = None

try:
    import pandas as pd
except ImportError:
    pd = None


def read_xlsx(filepath: str, sheet: str = None, output_format: str = "markdown",
              max_rows: int = 200, max_cols: int = 30) -> str:
    """
    读取 Excel 文件并返回格式化内容。

    Args:
        filepath: .xlsx 或 .xls 文件路径
        sheet: 工作表名称或索引 (默认第一个)
        output_format: "markdown" | "csv" | "json" | "summary"
        max_rows: 最大行数（防止大文件撑爆上下文）
        max_cols: 最大列数

    Returns:
        格式化后的表格内容字符串
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {filepath}")

    suffix = path.suffix.lower()

    if pd is not None:
        return _read_with_pandas(filepath, sheet, output_format, max_rows, max_cols)

    if suffix in (".xlsx", ".xlsm") and openpyxl is not None:
        return _read_with_openpyxl(filepath, sheet, output_format, max_rows, max_cols)
    elif suffix == ".xls" and xlrd is not None:
        return _read_with_xlrd(filepath, sheet, output_format, max_rows, max_cols)
    else:
        raise RuntimeError(
            f"缺少必要的库。请安装: pip install openpyxl xlrd pandas\n"
            f"当前: openpyxl={'✓' if openpyxl else '✗'}, xlrd={'✓' if xlrd else '✗'}, pandas={'✓' if pd else '✗'}"
        )


def _resolve_sheet(available_names: list, sheet):
    """统一解析 sheet 参数: None→第一个, int→索引, str→按名称匹配"""
    if sheet is None:
        return available_names[0]
    if isinstance(sheet, int):
        return available_names[sheet]
    return sheet if sheet in available_names else available_names[0]


def _rows_to_json(rows: list, sheet_name: str) -> str:
    """纯行数据 → JSON 字符串"""
    import json
    headers = rows[0] if rows else []
    data = [dict(zip(headers, r)) for r in rows[1:]]
    return json.dumps({"sheet": sheet_name, "rows": data}, ensure_ascii=False, indent=2)


def _read_with_pandas(filepath, sheet, output_format, max_rows, max_cols):
    """使用 pandas 读取（功能最强）"""
    import pandas as pd

    suffix = Path(filepath).suffix.lower()
    engine = "xlrd" if suffix == ".xls" else "openpyxl"
    xls = pd.ExcelFile(filepath, engine=engine)
    target_sheet = _resolve_sheet(xls.sheet_names, sheet)

    if output_format == "summary":
        return _build_summary(xls.sheet_names, xls, max_rows)

    df = xls.parse(sheet_name=target_sheet)
    df = df.iloc[:max_rows, :max_cols]

    if output_format == "json":
        return df.to_json(orient="records", force_ascii=False, indent=2)

    if output_format == "csv":
        import io
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        return buf.getvalue()

    return _df_to_markdown(df, target_sheet)


def _read_with_openpyxl(filepath, sheet, output_format, max_rows, max_cols):
    """使用 openpyxl 读取 .xlsx"""
    wb = openpyxl.load_workbook(filepath, read_only=True, data_only=True)
    target_sheet = _resolve_sheet(wb.sheetnames, sheet)

    if output_format == "summary":
        summary = []
        for name in wb.sheetnames:
            ws = wb[name]
            summary.append(f"- **{name}**: {ws.max_row} 行 × {ws.max_column} 列")
        wb.close()
        return f"# 📊 {Path(filepath).stem}\n\n" + "\n".join(summary)

    ws = wb[target_sheet]
    rows = []
    for row in ws.iter_rows(max_row=max_rows, max_col=max_cols, values_only=True):
        rows.append(list(row))
    wb.close()

    if output_format == "json":
        return _rows_to_json(rows, target_sheet)

    return _rows_to_markdown(rows, target_sheet)


def _read_with_xlrd(filepath, sheet, output_format, max_rows, max_cols):
    """使用 xlrd 读取 .xls"""
    wb = xlrd.open_workbook(filepath)
    sheet_names = wb.sheet_names()
    target_name = _resolve_sheet(sheet_names, sheet)

    if output_format == "summary":
        summary = []
        for name in sheet_names:
            ws = wb.sheet_by_name(name)
            summary.append(f"- **{name}**: {ws.nrows} 行 × {ws.ncols} 列")
        return f"# 📊 {Path(filepath).stem}\n\n" + "\n".join(summary)

    sheet_obj = wb.sheet_by_name(target_name)
    rows = []
    for r in range(min(sheet_obj.nrows, max_rows)):
        row = [sheet_obj.cell_value(r, c) for c in range(min(sheet_obj.ncols, max_cols))]
        rows.append(row)

    if output_format == "json":
        return _rows_to_json(rows, target_name)

    return _rows_to_markdown(rows, target_name)


def _build_summary(available_sheets, xls, max_rows):
    """构建文件概览"""
    lines = [f"# 📊 Excel 文件概览\n"]
    lines.append(f"**工作表数量**: {len(available_sheets)}\n")
    for name in available_sheets:
        df = xls.parse(name)
        lines.append(f"### {name}")
        lines.append(f"- 行数: {len(df)}, 列数: {len(df.columns)}")
        lines.append(f"- 列名: {', '.join(str(c) for c in df.columns[:20])}")
        lines.append(f"\n前 {min(3, len(df))} 行预览:\n")
        preview = _df_to_markdown(df.head(3), name)
        lines.append(preview)
        lines.append("")
    return "\n".join(lines)


def _df_to_markdown(df, sheet_name: str) -> str:
    """DataFrame → Markdown 表格"""
    lines = [f"## 📋 {sheet_name}\n"]
    lines.append("| " + " | ".join(str(c) for c in df.columns) + " |")
    lines.append("|" + "|".join("---" for _ in df.columns) + "|")
    for _, row in df.iterrows():
        vals = [str(v) if not pd.isna(v) else "" for v in row]
        lines.append("| " + " | ".join(vals) + " |")
    lines.append(f"\n*共 {len(df)} 行 × {len(df.columns)} 列*")
    return "\n".join(lines)


def _rows_to_markdown(rows: list, sheet_name: str) -> str:
    """纯行数据 → Markdown 表格"""
    if not rows:
        return f"## 📋 {sheet_name}\n\n*(空表)*"

    lines = [f"## 📋 {sheet_name}\n"]
    headers = [str(c) if c else "" for c in rows[0]]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|" + "|".join("---" for _ in headers) + "|")
    for row in rows[1:]:
        lines.append("| " + " | ".join(str(c) if c else "" for c in row) + " |")
    lines.append(f"\n*共 {len(rows)} 行 × {len(headers)} 列*")
    return "\n".join(lines)


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

    parser = argparse.ArgumentParser(description="读取 Excel (.xlsx/.xls) 文件")
    parser.add_argument("filepath", help="Excel 文件路径")
    parser.add_argument("--sheet", "-s", default=None, help="工作表名称或索引 (默认第一个)")
    parser.add_argument(
        "--format", "-f",
        choices=["markdown", "csv", "json", "summary"],
        default="markdown",
        help="输出格式 (默认: markdown)"
    )
    parser.add_argument("--max-rows", "-r", type=int, default=200, help="最大行数")
    parser.add_argument("--max-cols", "-c", type=int, default=30, help="最大列数")
    args = parser.parse_args()

    try:
        content = read_xlsx(
            args.filepath, args.sheet, args.format,
            args.max_rows, args.max_cols
        )
        print(content)
    except Exception as e:
        print(f"❌ 读取失败: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
