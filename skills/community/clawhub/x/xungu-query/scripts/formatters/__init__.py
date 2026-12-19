"""网页盘面对应的 Markdown 与等宽文本输出。"""
import unicodedata
from itertools import zip_longest


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in text)


class Chart:
    def __init__(self, title, plain=False):
        self.plain = plain
        self.blocks = [('' if plain else '## ') + '☯️ ' + title]

    def section(self, title):
        self.blocks.append(('' if self.plain else '### ') + title)

    def add(self, *lines):
        self.blocks.append(('\n' if self.plain else '  \n').join(filter(None, lines)))

    def table(self, headers, rows):
        matrix = [[str(v) if v is not None else '—' for v in row] for row in [headers, *rows]]
        if self.plain:
            lines = []
            widths = [max(width(part) for cell in col for part in cell.split('\n'))
                      for col in zip(*matrix)]
            for row in matrix:
                if lines and any('\n' in cell for cell in row):
                    lines.append('')
                for parts in zip_longest(*(cell.split('\n') for cell in row), fillvalue=''):
                    lines.append('  '.join(v + ' ' * (size - width(v))
                                           for v, size in zip(parts, widths)).rstrip())
        else:
            lines = ['| ' + ' | '.join(cell.replace('|', '\\|').replace('\n', '<br>')
                                       for cell in row) + ' |' for row in matrix]
            lines.insert(1, '|' + '---|' * len(headers))
        self.blocks.append('\n'.join(lines))

    def finish(self, path):
        url = 'https://www.xungufa.com/' + path
        self.add('循古排盘 ' + url if self.plain else f'[循古排盘]({url})')
        return '\n\n'.join(self.blocks)


def ring(chart, cells, center):
    chart.table([cells[x] for x in '巳午未申'], [
        [cells['辰'], center[0], center[1], cells['酉']],
        [cells['卯'], center[2], center[3], cells['戌']],
        [cells[x] for x in '寅丑子亥'],
    ])
