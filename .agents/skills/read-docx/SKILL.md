---
name: read-docx
description: 读取 Word (.docx) 文档，将内容转换为 Markdown 格式以便分析
---

# 读取 Word 文档

使用此 skill 读取 `.docx` 文件，将内容导出为 Markdown、纯文本或 JSON 格式。

## 用法

```
/read-docx <文件路径> [--format markdown|text|json]
```

## 示例

```
/read-docx <本机路径>
/read-docx <本机路径> --format json
```

## 实现

调用项目中的 `docx_reader.py` 脚本：

```powershell
python "工具/_reference/06-common-utils/docx_reader.py" "<文件路径>" --format markdown
```

## 参数说明

- `filepath` (必需): .docx 文件的完整路径
- `--format` / `-f`: 输出格式
  - `markdown` (默认): 保留标题层级、表格等结构
  - `text`: 纯文本，去除格式
  - `json`: 结构化 JSON，包含段落和表格数据

## 依赖

```bash
pip install python-docx
```

## 输出格式

- **Markdown**: 自动识别标题样式 (Heading 1-3)，表格转为 Markdown 表格
- **JSON**: 包含 `paragraphs` 和 `tables` 数组，适合程序化处理
- **Text**: 纯文本提取，适合全文搜索
