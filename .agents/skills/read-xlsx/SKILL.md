---
name: read-xlsx
description: 读取 Excel (.xlsx/.xls) 表格，将内容导出为 Markdown/CSV/JSON 格式以便分析
---

# 读取 Excel 表格

使用此 skill 读取 Excel 文件（.xlsx / .xls / .xlsm），将内容转换为可读格式。

## 用法

```
/read-xlsx <文件路径> [选项]
```

## 示例

```
# 默认读取第一个 sheet，Markdown 格式
/read-xlsx <本机路径>

# 指定 sheet 名称
/read-xlsx <本机路径> --sheet "登录模块"

# 查看文件概览（所有 sheet 的名称、行数、列名）
/read-xlsx <本机路径> --format summary

# 导出为 CSV
/read-xlsx <本机路径> --format csv

# 导出为 JSON
/read-xlsx <本机路径> --sheet 0 --format json

# 限制读取行数
/read-xlsx <本机路径> --max-rows 50
```

## 实现

调用项目中的 `xlsx_reader.py` 脚本：

```powershell
python "工具/_reference/06-common-utils/xlsx_reader.py" "<文件路径>" --sheet "Sheet1" --format markdown
```

## 参数说明

- `filepath` (必需): Excel 文件路径
- `--sheet` / `-s`: 工作表名称或索引（0-based），默认第一个
- `--format` / `-f`: 输出格式
  - `markdown` (默认): Markdown 表格
  - `csv`: CSV 格式
  - `json`: JSON 格式（records 模式）
  - `summary`: 文件概览（列出所有 sheet 及行数/列名/前3行预览）
- `--max-rows` / `-r`: 最大行数（默认 200，防止 token 超限）
- `--max-cols` / `-c`: 最大列数（默认 30）

## 依赖

```bash
pip install openpyxl xlrd pandas
```

## 提示

- 面对大文件时，先用 `--format summary` 了解文件结构
- `.xls` 旧格式需要 `xlrd` 库
- 输出行数默认限制在 200 行以内，可通过 `--max-rows` 调整
