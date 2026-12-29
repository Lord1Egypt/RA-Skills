# -*- coding: utf-8 -*-
"""extract_docx.py —— 提取 docx 全文（段落+表格）为文本，供第 1 步登记原卷结构。
用法: python extract_docx.py <输入.docx> <输出.txt>
"""
import sys
from docx import Document
from docx.oxml.ns import qn

def iter_block_items(doc):
    from docx.text.paragraph import Paragraph
    from docx.table import Table
    for child in doc.element.body.iterchildren():
        if child.tag == qn('w:p'):
            yield Paragraph(child, doc)
        elif child.tag == qn('w:tbl'):
            yield Table(child, doc)

def main():
    doc = Document(sys.argv[1])
    lines = []
    for item in iter_block_items(doc):
        if item.__class__.__name__ == 'Paragraph':
            lines.append(item.text)
        else:
            for row in item.rows:
                lines.append(' | '.join(c.text.replace('\n', ' / ') for c in row.cells))
    with open(sys.argv[2], 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))
    print('OK', sys.argv[2], len(lines), 'blocks')

if __name__ == '__main__':
    main()
