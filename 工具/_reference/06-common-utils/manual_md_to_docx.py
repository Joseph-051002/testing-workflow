"""操作手册 Markdown → docx 转换器

特点：
- 自动识别封面（第一个 # 标题之前的非空段落）并居中放大显示
- 在「目录」节后插入 Word TOC 域
- 支持标题、列表、图片、表格、引用块
"""
import argparse
import os
import re
import sys
from pathlib import Path

try:
    from docx import Document
    from docx.shared import Pt, Cm, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("❌ 缺少 python-docx 库，请运行: pip install python-docx")
    sys.exit(1)


def _set_run_font(run, font_name, font_size=None, bold=False, color=None):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    if font_size is not None:
        run.font.size = Pt(font_size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def clean_md(text):
    """Remove markdown inline formatting"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    return text


def add_toc(paragraph):
    """在段落中插入 TOC 域"""
    run = paragraph.add_run()
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')

    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = r'TOC \o "1-3" \h \z \u'

    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')

    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')

    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)


def convert(md_path, docx_path):
    md_path = Path(md_path)
    docx_path = Path(docx_path)

    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()

    # 默认字体
    style = doc.styles['Normal']
    style.font.name = '宋体'
    style.font.size = Pt(10.5)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    style.paragraph_format.space_after = Pt(4)

    for i in range(1, 4):
        hs = doc.styles[f'Heading {i}']
        hs.font.name = '微软雅黑'
        hs.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        hs.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        hs.font.size = Pt({1: 18, 2: 14, 3: 12}[i])

    # 页边距
    for section in doc.sections:
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    # 提取封面：第一个 # 标题之前的非空行
    cover_lines = []
    first_heading_idx = 0
    for i, line in enumerate(lines):
        if line.startswith('# '):
            first_heading_idx = i
            break
        stripped = line.strip()
        if stripped and not stripped.startswith('---'):
            cover_lines.append(stripped)

    # 渲染封面
    if cover_lines:
        # 空几行占位
        for _ in range(4):
            doc.add_paragraph()
        for idx, text in enumerate(cover_lines):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(clean_md(text))
            if idx == 0:  # App 名
                _set_run_font(run, '微软雅黑', 26, bold=True)
            elif text.startswith('V') and '操作手册' in text:
                _set_run_font(run, '微软雅黑', 18, bold=True)
            elif '公司' in text or '网络科技' in text:
                _set_run_font(run, '宋体', 12)
            elif re.match(r'\d{4}年\d{1,2}月', text):
                _set_run_font(run, '宋体', 11)
            else:
                _set_run_font(run, '宋体', 11)

    # 从第一个标题开始渲染正文
    i = first_heading_idx
    while i < len(lines):
        line = lines[i].rstrip()

        if not line.strip():
            i += 1
            continue

        # H1
        if line.startswith('# ') and not line.startswith('## '):
            text = line[2:].strip()
            p = doc.add_heading(text, level=1)
            # 目录节后插 TOC
            if text == '目录':
                toc_p = doc.add_paragraph()
                add_toc(toc_p)
                doc.add_paragraph('（右键此处 → 更新域，可刷新目录）')
            i += 1
            continue

        # H2
        if line.startswith('## ') and not line.startswith('### '):
            p = doc.add_heading(line[3:].strip(), level=2)
            i += 1
            continue

        # H3
        if line.startswith('### ') and not line.startswith('#### '):
            p = doc.add_heading(line[4:].strip(), level=3)
            i += 1
            continue

        # H4+
        if line.startswith('#### '):
            p = doc.add_heading(line[5:].strip(), level=4)
            i += 1
            continue

        # HR
        if line.strip() == '---':
            i += 1
            continue

        # Blockquote
        if line.strip().startswith('> '):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith('> '):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            text = ' '.join(quote_lines)
            run = p.add_run(clean_md(text))
            _set_run_font(run, '宋体', 10)
            run.italic = True
            run.font.color.rgb = RGBColor(80, 80, 80)
            continue

        # Table
        if line.strip().startswith('|') and line.strip().endswith('|'):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                table_lines.append(lines[i].strip())
                i += 1
            rows = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.split('|')[1:-1]]
                rows.append(cells)
            data_rows = [r for r in rows if not all(re.match(r'^[-:]+$', c) for c in r)]
            if data_rows:
                num_cols = max(len(r) for r in data_rows)
                table = doc.add_table(rows=len(data_rows), cols=num_cols, style='Table Grid')
                for ri, row_data in enumerate(data_rows):
                    for ci, cell_text in enumerate(row_data):
                        if ci < num_cols:
                            cell = table.cell(ri, ci)
                            cell.text = ''
                            p = cell.paragraphs[0]
                            run = p.add_run(clean_md(cell_text))
                            _set_run_font(run, '宋体', 9)
                            if ri == 0:
                                run.bold = True
            continue

        # Image
        img_match = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', line.strip())
        if img_match:
            alt_text, img_rel_path = img_match.groups()
            md_dir = os.path.dirname(str(md_path))
            img_abs_path = os.path.normpath(os.path.join(md_dir, img_rel_path))
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            if os.path.exists(img_abs_path):
                try:
                    run = p.add_run()
                    run.add_picture(img_abs_path, width=Inches(3.6))
                    cap = doc.add_paragraph()
                    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    cap_run = cap.add_run(f'▲ {alt_text}')
                    _set_run_font(cap_run, '宋体', 9)
                    cap_run.font.color.rgb = RGBColor(100, 100, 100)
                except Exception as e:
                    run = p.add_run(f'[图片插入失败: {alt_text}]')
                    run.font.color.rgb = RGBColor(255, 0, 0)
            else:
                run = p.add_run(f'[图片缺失: {alt_text} - {img_rel_path}]')
                run.font.color.rgb = RGBColor(255, 0, 0)
            i += 1
            continue

        # List items
        if line.strip().startswith('- ') or line.strip().startswith('* '):
            list_lines = []
            while i < len(lines):
                s = lines[i].strip()
                if s.startswith('- ') or s.startswith('* ') or s.startswith('  - ') or s.startswith('  * '):
                    list_lines.append(s)
                    i += 1
                else:
                    break
            for ll in list_lines:
                text = re.sub(r'^[\-\*\s]+', '', ll)
                p = doc.add_paragraph(style='List Bullet')
                p.clear()
                run = p.add_run(clean_md(text))
            continue

        # Regular paragraph
        p = doc.add_paragraph()
        run = p.add_run(clean_md(line))
        i += 1

    doc.save(str(docx_path))
    print(f'✅ 操作手册已生成: {docx_path}')


def main():
    parser = argparse.ArgumentParser(description='操作手册 Markdown 转 docx')
    parser.add_argument('--input', '-i', required=True, help='输入 .md 文件路径')
    parser.add_argument('--output', '-o', required=True, help='输出 .docx 文件路径')
    args = parser.parse_args()
    convert(args.input, args.output)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    main()
