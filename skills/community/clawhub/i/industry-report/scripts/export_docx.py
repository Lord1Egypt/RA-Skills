#!/usr/bin/env python3
"""
通用 Word 报告导出工具库

提供 ReportBuilder 类，用于将行业分析报告导出为结构化 Word (.docx) 文档。
包含封面页、样式化表格、高亮/警示提示框、编号/要点列表、数据指标块等功能。

依赖：python-docx (>=1.0)
运行环境：当前 Agent 可用的 Python 环境
"""

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
import os


class ReportBuilder:
    """行业分析报告 Word 文档构建器"""

    def __init__(self):
        self.doc = Document()
        self._setup_styles()

    def _setup_styles(self):
        """配置文档全局样式"""
        # 正文样式
        style = self.doc.styles['Normal']
        font = style.font
        font.name = '微软雅黑'
        font.size = Pt(11)
        font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

        # 标题样式 H1/H2/H3
        for level in [1, 2, 3]:
            h_style = self.doc.styles[f'Heading {level}']
            h_font = h_style.font
            h_font.name = '微软雅黑'
            h_font.color.rgb = RGBColor(0x0A, 0x84, 0xFF)
            h_style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
            if level == 1:
                h_font.size = Pt(22)
                h_font.bold = True
            elif level == 2:
                h_font.size = Pt(16)
                h_font.bold = True
            elif level == 3:
                h_font.size = Pt(13)
                h_font.bold = True

    def _set_run_font(self, run, size=Pt(11), color=RGBColor(0x33, 0x33, 0x33), bold=False):
        """统一设置 run 的字体属性"""
        run.font.name = '微软雅黑'
        run.font.size = size
        run.font.color.rgb = color
        run.font.bold = bold
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    def add_cover(self, title, subtitle, meta_info):
        """
        添加封面页

        Args:
            title: 报告标题
            subtitle: 副标题/描述
            meta_info: 元信息列表，如 ['报告日期：2026年7月', '行业分类：输变电设备制造']
        """
        # 空行
        for _ in range(4):
            self.doc.add_paragraph('')

        # 标题
        title_para = self.doc.add_paragraph(title)
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._set_run_font(title_para.runs[0], size=Pt(28), color=RGBColor(0x0A, 0x0A, 0x0C), bold=True)

        # 副标题
        sub_para = self.doc.add_paragraph(subtitle)
        sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._set_run_font(sub_para.runs[0], size=Pt(14), color=RGBColor(0x66, 0x66, 0x66))

        # 空行
        for _ in range(3):
            self.doc.add_paragraph('')

        # 元信息
        for info in meta_info:
            meta_para = self.doc.add_paragraph(info)
            meta_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            self._set_run_font(meta_para.runs[0], size=Pt(10), color=RGBColor(0x99, 0x99, 0x99))

        self.doc.add_page_break()

    def add_heading(self, text, level=1):
        """
        添加标题

        Args:
            text: 标题文本
            level: 标题层级（1/2/3）
        """
        self.doc.add_heading(text, level=level)

    def add_paragraph(self, text):
        """
        添加正文段落

        Args:
            text: 段落文本
        """
        self.doc.add_paragraph(text)

    def add_highlight_box(self, title, content):
        """
        添加蓝色高亮提示框

        Args:
            title: 提示框标题（如"核心定位"）
            content: 提示框内容
        """
        para = self.doc.add_paragraph()
        run = para.add_run(f'【{title}】')
        self._set_run_font(run, bold=True, color=RGBColor(0x0A, 0x84, 0xFF))

        content_para = self.doc.add_paragraph(content)
        content_para.paragraph_format.space_after = Pt(12)

    def add_warning_box(self, title, content):
        """
        添加橙色警示提示框

        Args:
            title: 警示标题
            content: 警示内容
        """
        para = self.doc.add_paragraph()
        run = para.add_run(f'⚠【{title}】')
        self._set_run_font(run, bold=True, color=RGBColor(0xFF, 0x9F, 0x0A))

        content_para = self.doc.add_paragraph(content)
        content_para.paragraph_format.space_after = Pt(12)

    def add_styled_table(self, headers, rows):
        """
        添加样式化表格

        Args:
            headers: 表头列表，如 ['指标', '数值', '说明']
            rows: 数据行列表，每行为字符串列表，如 [['产值', '14.37亿元', '规上企业']]
        """
        table = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = 'Light Grid Accent 1'

        # 表头
        for i, header in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = header
            for para in cell.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in para.runs:
                    self._set_run_font(run, size=Pt(10), bold=True, color=RGBColor(0x0A, 0x84, 0xFF))

        # 数据行
        for row_idx, row_data in enumerate(rows):
            for col_idx, cell_data in enumerate(row_data):
                cell = table.rows[row_idx + 1].cells[col_idx]
                cell.text = str(cell_data)
                for para in cell.paragraphs:
                    for run in para.runs:
                        self._set_run_font(run, size=Pt(10))

        self.doc.add_paragraph('')  # 表后空行

    def add_bullet_list(self, items):
        """
        添加要点列表（无序）

        Args:
            items: 要点列表，如 ['要点一：...', '要点二：...']
        """
        for item in items:
            self.doc.add_paragraph(item, style='List Bullet')

    def add_numbered_list(self, items):
        """
        添加编号列表（有序）

        Args:
            items: 编号列表，如 ['第一点：...', '第二点：...']
        """
        for item in items:
            self.doc.add_paragraph(item, style='List Number')

    def add_stat_block(self, stats):
        """
        添加数据指标块

        Args:
            stats: 指标列表，每项为 dict，格式：
                   {'value': '14.37亿元', 'label': '2025年规上企业总产值'}
        """
        for stat in stats:
            para = self.doc.add_paragraph()
            run1 = para.add_run(stat['value'])
            self._set_run_font(run1, size=Pt(14), bold=True, color=RGBColor(0x0A, 0x84, 0xFF))
            run2 = para.add_run(f'  —— {stat["label"]}')
            self._set_run_font(run2, size=Pt(11), color=RGBColor(0x66, 0x66, 0x66))

    def save(self, filepath):
        """
        保存 Word 文档

        Args:
            filepath: 输出文件路径（绝对路径）

        Returns:
            保存后的文件路径
        """
        # 确保输出目录存在
        output_dir = os.path.dirname(filepath)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        if not str(filepath).lower().endswith('.docx'):
            raise ValueError('Expected a new .docx output file')
        with open(filepath, 'xb') as stream:
            self.doc.save(stream)
        return filepath


# ============================================================
# 便捷函数：快速构建单份报告
# ============================================================
def quick_build_report(title, subtitle, meta_info, sections, output_filepath):
    """
    快速构建单份报告

    Args:
        title: 报告标题
        subtitle: 副标题
        meta_info: 元信息列表
        sections: 章节列表，每项为 dict，格式：
            {
                'heading': '01 产业概况',   # 章节标题
                'level': 1,                 # 标题层级
                'paragraphs': ['正文1', '正文2'],  # 正文段落列表
                'highlight': ('核心定位', '高亮内容'),  # 高亮框（可选）
                'warning': ('关键壁垒', '警示内容'),    # 警示框（可选）
                'table': (['列1', '列2'], [['行1列1', '行1列2']]),  # 表格（可选）
                'bullets': ['要点1', '要点2'],  # 要点列表（可选）
                'numbers': ['编号1', '编号2'],  # 编号列表（可选）
                'stats': [{'value': '14亿', 'label': '产值'}],  # 数据指标（可选）
                'subsections': [...],  # 子章节列表（可选，同格式）
            }
        output_filepath: 输出文件路径

    Returns:
        保存后的文件路径
    """
    builder = ReportBuilder()
    builder.add_cover(title, subtitle, meta_info)

    def _build_section(section):
        builder.add_heading(section['heading'], level=section.get('level', 1))
        for p in section.get('paragraphs', []):
            builder.add_paragraph(p)
        if 'highlight' in section:
            builder.add_highlight_box(section['highlight'][0], section['highlight'][1])
        if 'warning' in section:
            builder.add_warning_box(section['warning'][0], section['warning'][1])
        if 'table' in section:
            builder.add_styled_table(section['table'][0], section['table'][1])
        if 'bullets' in section:
            builder.add_bullet_list(section['bullets'])
        if 'numbers' in section:
            builder.add_numbered_list(section['numbers'])
        if 'stats' in section:
            builder.add_stat_block(section['stats'])
        for sub in section.get('subsections', []):
            _build_section(sub)

    for section in sections:
        _build_section(section)

    return builder.save(output_filepath)
