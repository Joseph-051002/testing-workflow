"""功能特点与测试重点报告生成器 —— 参考<产品名>报告格式"""
import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime

try:
    from docx import Document
    from docx.shared import Pt, Cm, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
except ImportError:
    print("❌ 缺少 python-docx 库，请运行: pip install python-docx")
    sys.exit(1)


def set_table_border(table):
    """给表格设置边框"""
    tbl = table._tbl
    tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement('w:tblPr')
    borders = OxmlElement('w:tblBorders')
    for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement(f'w:{border_name}')
        border.set(qn('w:val'), 'single')
        border.set(qn('w:sz'), '4')
        border.set(qn('w:space'), '0')
        border.set(qn('w:color'), '000000')
        borders.append(border)
    tblPr.append(borders)


def _set_run_font(run, font_name, font_size=None, bold=False):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), font_name)
    if font_size is not None:
        run.font.size = Pt(font_size)
    run.bold = bold


def add_para(doc, text, bold=False, font_size=10.5, alignment=None, font_name='宋体', color=None, space_after=None, keep_with_next=False):
    para = doc.add_paragraph()
    run = para.add_run(text)
    _set_run_font(run, font_name, font_size, bold)
    if color:
        run.font.color.rgb = color
    if alignment is not None:
        para.alignment = alignment
    if space_after is not None:
        para.paragraph_format.space_after = Pt(space_after)
    if keep_with_next:
        para.paragraph_format.keep_with_next = True
    return para


def add_heading_styled(doc, text, level=1):
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        _set_run_font(run, '微软雅黑')
    return heading


def create_table(doc, headers, rows):
    table = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    table.style = 'Table Grid'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for para in cell.paragraphs:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in para.runs:
                _set_run_font(run, '宋体', 9, bold=True)
    for r, row_data in enumerate(rows):
        for c, cell_text in enumerate(row_data):
            cell = table.rows[r + 1].cells[c]
            cell.text = str(cell_text)
            for para in cell.paragraphs:
                for run in para.runs:
                    _set_run_font(run, '宋体', 9)
    set_table_border(table)
    return table


def add_image(doc, path, title=None, width=Inches(3.0)):
    if not os.path.exists(path):
        add_para(doc, f'[图片不存在: {path}]', color=RGBColor(0xFF, 0x00, 0x00), alignment=WD_ALIGN_PARAGRAPH.CENTER)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(path, width=width)
    if title:
        note = doc.add_paragraph()
        note.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note.paragraph_format.space_after = Pt(8)
        note.paragraph_format.keep_together = True
        nr = note.add_run(f'▲ {title}')
        nr.font.size = Pt(8)
        nr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)


def add_image_pair(doc, path1, title1, path2, title2, width=Inches(2.4)):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    for path in [path1, path2]:
        if os.path.exists(path):
            run = p.add_run()
            run.add_picture(path, width=width)
    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    note.paragraph_format.space_after = Pt(8)
    note.paragraph_format.keep_together = True
    t1 = title1 if os.path.exists(path1) else '缺图'
    t2 = title2 if os.path.exists(path2) else '缺图'
    nr = note.add_run(f'▲ {t1}  |  {t2}')
    nr.font.size = Pt(8)
    nr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)


def add_keep_block(doc, children):
    """生成一个保持同页的段落块：标题/描述/图片之间互相粘住，尽量不跨页。

    children: 每个元素为 ('heading'|'para'|'image'|'image_pair', 参数...)
    除最后一个元素外都设置 keep_with_next，使整块聚拢在同一页。
    """
    total = len(children)
    for i, child in enumerate(children):
        is_last = (i == total - 1)
        kind = child[0]
        if kind == 'heading':
            add_heading_styled(doc, child[1], level=2).paragraph_format.keep_with_next = True
        elif kind == 'para':
            add_para(doc, child[1], font_size=10.5, keep_with_next=not is_last)
        elif kind == 'image':
            # 图片前的段落已 keep_with_next 粘住图片段，图片段本身不设，避免影响后续块
            add_image(doc, child[1], title=child[2] if len(child) > 2 else None)
        elif kind == 'image_pair':
            add_image_pair(doc, child[1], child[2], child[3], child[4])


def generate_feature_report(config: dict, output_path: str) -> str:
    doc = Document()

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

    product = config.get('product_name', '产品名称')
    version = config.get('version', '')
    report_date = config.get('report_date', datetime.now().strftime('%Y年%m月%d日'))
    screenshot_dir = config.get('screenshot_dir', '')

    # 标题
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_para.add_run(f'{product}')
    _set_run_font(title_run, '微软雅黑', 20, bold=True)
    doc.add_paragraph()
    subtitle_para = doc.add_paragraph()
    subtitle_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_run = subtitle_para.add_run('功能特点与测试重点报告')
    _set_run_font(subtitle_run, '微软雅黑', 18, bold=True)
    doc.add_paragraph()
    date_para = doc.add_paragraph()
    date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_run = date_para.add_run(f'文档输出日期：{report_date}')
    _set_run_font(date_run, '宋体', 11)
    doc.add_paragraph()

    # 简介
    intro = config.get('intro', '')
    if intro:
        add_para(doc, intro, font_size=10.5)
        doc.add_paragraph()

    # 一、产品功能特点
    add_heading_styled(doc, '一、产品功能特点', level=1)
    features = config.get('features', [])
    for section in features:
        # 每个功能点：标题+描述+图片作为整体块，保持在同一页（keep_with_next）
        block = [('heading', section.get('title', ''))]
        for para in section.get('paragraphs', []):
            block.append(('para', para))
        if section.get('image'):
            block.append(('image', os.path.join(screenshot_dir, section['image']),
                          section.get('image_title')))
        if section.get('image_pair'):
            p1, p2 = section['image_pair']
            t1, t2 = section.get('image_pair_titles', [p1, p2])
            block.append(('image_pair',
                          os.path.join(screenshot_dir, p1), t1,
                          os.path.join(screenshot_dir, p2), t2))
        add_keep_block(doc, block)

    doc.add_page_break()

    # 二、测试重点
    add_heading_styled(doc, '二、测试重点', level=1)
    focuses = config.get('focuses', [])
    for focus in focuses:
        add_heading_styled(doc, focus.get('title', ''), level=2)
        for item in focus.get('items', []):
            add_para(doc, f'• {item}', font_size=10.5)

    doc.add_page_break()

    # 三、测试结果摘要
    add_heading_styled(doc, '三、测试结果摘要', level=1)

    summaries = config.get('summaries', [])
    for summary in summaries:
        add_heading_styled(doc, summary.get('title', ''), level=2)
        add_para(doc, summary.get('content', ''), font_size=10.5)

    # 关键结果表
    key_results = config.get('key_results', [])
    if key_results:
        add_heading_styled(doc, '关键结果统计', level=2)
        create_table(doc, ['模块/维度', '关键结果'], [[k['module'], k['result']] for k in key_results])
        doc.add_paragraph()

    # 统计表
    stats = config.get('stats', [])
    if stats:
        create_table(doc, ['统计项', '数值'], [[s['name'], s['value']] for s in stats])
        doc.add_paragraph()

    # 缺陷分布
    defect_dist = config.get('defect_distribution', [])
    if defect_dist:
        add_heading_styled(doc, '缺陷严重程度分布', level=2)
        total = sum(d['count'] for d in defect_dist)
        rows = []
        for d in defect_dist:
            pct = f"{round(d['count'] / total * 100)}%" if total else '0%'
            rows.append([d['level'], d['count'], pct])
        create_table(doc, ['严重程度', '数量', '占比'], rows)
        doc.add_paragraph()

    doc.add_page_break()

    # 四、测试结论
    add_heading_styled(doc, '四、测试结论', level=1)
    conclusions = config.get('conclusions', [])
    for idx, conclusion in enumerate(conclusions, 1):
        add_para(doc, f'{idx}. {conclusion}', font_size=10.5)

    suggestions = config.get('suggestions', [])
    if suggestions:
        doc.add_paragraph()
        add_heading_styled(doc, '测试建议', level=2)
        for idx, suggestion in enumerate(suggestions, 1):
            add_para(doc, f'{idx}. {suggestion}', font_size=10.5)

    # 注：自 2026-07-21 起，报告格式不再在文末重复追加截图附录，
    # 功能特点章节已配图，避免与正文截图重复。

    doc.save(output_path)
    return output_path


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description='生成功能特点与测试重点报告 (.docx)')
    parser.add_argument('--config', '-c', required=True, help='JSON 配置文件路径')
    parser.add_argument('--output', '-o', required=True, help='输出 .docx 文件路径')
    args = parser.parse_args()

    with open(args.config, 'r', encoding='utf-8') as f:
        config = json.load(f)
    output = generate_feature_report(config, args.output)
    print(f'✅ 报告已生成: {output}')


if __name__ == '__main__':
    main()
