# -*- coding: utf-8 -*-
"""example_jiaofu.py — cn-jiaofu-docx skill 的最小可运行示例

构造一份 1 模块的极简三角函数教辅示例，展示 jiaofu_lib 的核心 API。
可直接 `python example_jiaofu.py` 跑通。完整实战用法见工作区内的三角函数专题资料。

依赖：
    pip install python-docx
    Word COM（用于跑通后渲染 TOC；纯生成也可跳过此步）
"""
import os
from docx import Document
from jiaofu_lib import (
    new_doc, set_core_props,
    cover, configure_section, setup_header_footer,
    usage_page, toc_page, add_module_break,
    h1, h2, h3, body, li, bar_block,
    callout, problem_box, model_box, answer_box, make_table,
    CONTENT_WIDTH_CM,
)

OUT = os.path.join(os.path.dirname(__file__), 'example_out.docx')

doc = new_doc()
set_core_props(doc, title='示例教辅·三角函数', author='示例作者')

# 封面
cover(doc,
      title='三 角 函 数',
      subtitle='图象 · 性质 · 恒等变换',
      tagline='专题辅导资料（示例）',
      info_lines=[('适用对象', '高三学生'),
                  ('目标', '演示 jiaofu_lib 用法')],
      publisher='示例教研中心',
      version='2026 年 9 月 · 示例版')

# 正文节（封面占第一节，正文必须单独一节才能设置页眉页脚与页码 1）
sec = doc.add_section()
configure_section(sec, restart_page_numbering=True)
setup_header_footer(sec, '示例教辅 · 三角函数')

# 使用说明 + 目录
usage_page(doc,
           h1_text='使用说明',
           h1_tag='这是 jiaofu_lib 的使用说明',
           intro_text='本示例展示如何用 jiaofu_lib 构造一份有封面、目录、模块、'
                      '学生任务、教练验收、解题模型、参考答案、附录的极简教辅。',
           coach_box=['示例教练规则 1：学生先动手，再看答案。'],
           student_box=['示例学生规则 1：铅笔直接写在本资料上。'],
           route_headers=['模块', '核心内容', '你要产出'],
           route_rows=[['模块 1', '考情趋势', '锁定个人薄弱考点'],
                       ['模块 2', '三角恒等变换', '默写模型'],
                       ['模块 3', '图象性质', '画出 3.0 导图']])
toc_page(doc)

# 模块 1：考情趋势（演示表 + 任务）
add_module_break(doc)
h1(doc, '模块 1　考情与趋势', tag='示例模块：演示表格 + 学生任务 + 参考答案')
h2(doc, '1.1　考情数据示例表')
body(doc, '此表演示 `make_table` 的 `merges` 参数（竖向合并"知识块"列）。')
make_table(doc,
    ['知识块', '考点', '示例分布', '热度'],
    [
        ['同角关系', '考点 01', '示例 A、示例 B', '★★★'],
        ['',        '考点 02', '示例 C',         '★★'],
        ['图象性质', '考点 03', '示例 D',         '★★★'],
        ['',        '考点 04', '示例 E',         '★★★★'],
    ],
    widths=[3.5, 2.5, 7.5, 2.8],
    align_center_cols=(3,),
    merges=[(0, 1, 0), (2, 3, 0)])

callout(doc, ['1. 你的薄弱考点是：________。'],
        title='【学生任务】', kind='student_task')

# 模块 2：演示真题 + 反思追问 + 模型 + 参考答案
add_module_break(doc)
h1(doc, '模块 2　真题与模型', tag='演示真题框 + 反思追问 + 解题模型 + 参考答案')

h3(doc, '真题 1　示例 2026 高考题')
problem_box(doc, ['当 x∈(0, 2π) 时，曲线 y = sin(x) 与 y = cos(x) 的交点个数为（　）',
                  'A. 1　　B. 2　　C. 3　　D. 4'])
bar_block(doc, ['反思追问',
                '① 核心原理是什么？',
                '② 来自哪道教材母题？',
                '③ 不画图能否估计？',
                '④ 自编一个变式。'])

h3(doc, '模型 A　示例解题模型', color=None)  # 用 navy 默认演示
model_box(doc, ['**第一步**　看角',
                '**第二步**　看名',
                '**第三步**　看次',
                '**第四步**　看形',
                '**第五步**　定值'])

callout(doc, ['请用模型 A 重做真题 1，并默写出你的步骤。'],
        title='【学生任务】', kind='student_task')

answer_box(doc, ['真题 1 选 B（2 个交点）。',
                  '默写以"能向同伴口述五步"为过关线。'])

# 保存
doc.save(OUT)
print('Saved:', OUT)