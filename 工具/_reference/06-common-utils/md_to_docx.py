import os, re, sys
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

def clean_md(text):
    """Remove markdown formatting"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'`([^`]+)`', r'\1', text)
    # 图片引用：![alt](path) -> alt
    text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', text)
    # 普通链接：[text](url) -> text
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    return text

if len(sys.argv) < 2:
    raise SystemExit('用法: python md_to_docx.py <待转换的目录>')
base = sys.argv[1]

# 递归扫描所有产品子目录下的软件知识库 md 文件
files = []
for root, dirs, fnames in os.walk(base):
    # 跳过杂项目录
    dirs[:] = [d for d in dirs if not d.startswith('00-')]
    for fn in fnames:
        if fn.endswith('-软件知识库.md'):
            files.append(os.path.join(root, fn))

files.sort()

for md_path in files:
    docx_path = md_path.replace('.md', '.docx')

    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()

    # Set default font
    style = doc.styles['Normal']
    style.font.name = '微软雅黑'
    style.font.size = Pt(11)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    # Set narrow margins
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        if not line:
            i += 1
            continue

        # H1
        if line.startswith('# ') and not line.startswith('## '):
            p = doc.add_heading(line[2:], level=1)
            i += 1
            continue

        # H2
        if line.startswith('## ') and not line.startswith('### '):
            p = doc.add_heading(line[3:], level=2)
            i += 1
            continue

        # H3
        if line.startswith('### ') and not line.startswith('#### '):
            p = doc.add_heading(line[4:], level=3)
            i += 1
            continue

        # H4
        if line.startswith('#### '):
            p = doc.add_heading(line[5:], level=4)
            i += 1
            continue

        # Blockquote
        if line.startswith('> '):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith('> '):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            text = ' '.join(quote_lines)
            text = clean_md(text)
            run = p.add_run(text)
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(80, 80, 80)
            run.italic = True
            continue

        # HR
        if line.strip() == '---':
            i += 1
            continue

        # Table
        if line.startswith('|') and line.endswith('|'):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                table_lines.append(lines[i].strip())
                i += 1

            rows = []
            for tl in table_lines:
                cells = [c.strip() for c in tl.split('|')[1:-1]]
                rows.append(cells)

            # Remove separator rows (|---|...|---|)
            data_rows = []
            for r in rows:
                is_sep = all(re.match(r'^[-:]+$', c) for c in r)
                if not is_sep:
                    data_rows.append(r)

            if data_rows and len(data_rows) > 0:
                num_cols = max(len(r) for r in data_rows)
                table = doc.add_table(rows=len(data_rows), cols=num_cols, style='Table Grid')

                for ri, row_data in enumerate(data_rows):
                    for ci, cell_text in enumerate(row_data):
                        if ci < num_cols:
                            cell = table.cell(ri, ci)
                            cell.text = ''
                            p = cell.paragraphs[0]
                            text = clean_md(cell_text)
                            run = p.add_run(text)
                            run.font.size = Pt(9)
                            if ri == 0:
                                run.font.bold = True
            continue

        # Code block
        if line.startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                code_lines.append(lines[i].rstrip())
                i += 1
            i += 1
            if code_lines:
                p = doc.add_paragraph()
                run = p.add_run('\n'.join(code_lines))
                run.font.name = 'Consolas'
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(60, 60, 60)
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
                text = clean_md(text)
                p = doc.add_paragraph(style='List Bullet')
                p.clear()
                run = p.add_run(text)
                run.font.size = Pt(10)
            continue

        # Image: ![alt](path) on its own line
        img_match = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', line.strip())
        if img_match:
            alt_text, img_rel_path = img_match.groups()
            # Resolve relative path from the markdown file's directory
            md_dir = os.path.dirname(md_path)
            img_abs_path = os.path.normpath(os.path.join(md_dir, img_rel_path))
            if os.path.exists(img_abs_path):
                try:
                    # Fit image to page width (about 15 cm)
                    doc.add_picture(img_abs_path, width=Cm(14))
                    # Add small caption below image
                    cap = doc.add_paragraph()
                    cap_run = cap.add_run(alt_text)
                    cap_run.font.size = Pt(9)
                    cap_run.font.color.rgb = RGBColor(100, 100, 100)
                    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                except Exception as e:
                    p = doc.add_paragraph()
                    run = p.add_run(f'[图片插入失败: {alt_text}]')
                    run.font.color.rgb = RGBColor(255, 0, 0)
            else:
                p = doc.add_paragraph()
                run = p.add_run(f'[图片缺失: {alt_text}]')
                run.font.color.rgb = RGBColor(255, 0, 0)
            i += 1
            continue

        # Regular paragraph
        text = clean_md(line)
        p = doc.add_paragraph()
        run = p.add_run(text)
        i += 1

    doc.save(docx_path)
    print(f'OK: {os.path.basename(docx_path)}')

print(f'All {len(files)} done!')
