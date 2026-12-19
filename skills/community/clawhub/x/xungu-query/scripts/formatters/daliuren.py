from . import Chart, ring

GENERALS = dict(zip('貴蛇雀合勾龍空虎常玄陰后', '贵人 螣蛇 朱雀 六合 勾陈 青龙 天空 白虎 太常 玄武 太阴 天后'.split()))
KIN = {'父':'父母', '子':'子孙', '孫':'子孙', '財':'妻财', '妻':'妻财', '兄':'兄弟', '官':'官鬼'}
COURSES = {'shi':'时课', 'ri':'日课', 'yue':'月课'}


def general(item):
    return GENERALS.get(item['jiang'], item['jiang'])


def render(data, plain, course):
    meta = data['meta']
    c = data['courses'][course]
    chart = Chart('大六壬 · ' + COURSES[course], plain)
    chart.add(meta['title'], meta['lunar_title'], meta['gz_str'],
              f"节气　{c['jieqi']}　月将　{c['yuejiang_name']}（{c['yuejiang']}）",
              f"旬空　{meta['xunkong']}　驿马　{c['yima']}　格局　{'、'.join(c['geju'])}")
    rows = []
    for key in '初中末':
        t = c['chuan'][key + '傳']
        rows.append([key+'传', KIN.get(t['liuqin'], t['liuqin']), (t['gan'] or '')+t['zhi'],
                     general(t), '空' if t['kong'] else ''])
    chart.table(['三传','六亲','干支','天将','旬空'], rows)
    lessons = [c['sike'][n+'課'] for n in '四三二一']
    chart.table(['四课','三课','二课','一课'], [[general(x) for x in lessons],
                [x['tian'] for x in lessons], [x['di'] for x in lessons]])
    chart.section('天地盘 · 天将 / 天盘 / 地盘')
    cells = {z: f"{general(x)} {x['tian']} {z}" for z,x in c['grid'].items()}
    ring(chart, cells, [COURSES[course], '天地盘', '', ''])
    return chart.finish('daliuren/')
