from . import Chart

GODS = dict(zip('符蛇阴六白玄地天', '值符 腾蛇 太阴 六合 白虎 玄武 九地 九天'.split()))
MODES = {'yinpan':'道家阴盘', 'maoshan':'拆补法', 'zhirun':'置闰法'}


def cell(n, p):
    name = '坎坤震巽中乾兑艮离'[n-1] + '一二三四五六七八九'[n-1] + '宫'
    god = p.get('shen') or ''
    lines = [name + ' ' + GODS.get(god,god)]
    star = p.get('star') or ''
    door = p.get('door') or ''
    if len(star) == 1:
        star = '天' + star
    if len(door) == 1:
        door += '门'
    if star or p.get('sky'):
        lines.append((star or '天盘') + ' ' + (p.get('sky') or ''))
    if door or p.get('earth'):
        lines.append((door or '地盘') + ' ' + (p.get('earth') or ''))
    if p.get('hidden'):
        lines.append('暗干 ' + p['hidden'])
    if p.get('tags'):
        lines.extend(p['tags'])
    return '\n'.join(line.strip() for line in lines)


def render(data, plain, params):
    mode = data['mode']
    school = MODES[mode]
    if mode == 'yinpan':
        school += ' · ' + params.get('kind','时盘')
    elif mode == 'maoshan':
        school += ' · ' + params.get('method','时家')
    chart = Chart('奇门遁甲 · ' + school, plain)
    chart.add(data['cast_time'].replace('T',' '))
    for b in data['boards']:
        chart.section(b['title'])
        info = b['info']
        order = ['四柱','农历','节气','定局节气','月将','旬首','旬首六仪','值符','值使','空亡','马星']
        details = [f'{k}　{info[k]}' for k in dict.fromkeys(order + list(info)) if k in info]
        chart.add(*['　　'.join(details[i:i+2]) for i in range(0,len(details),2)])
        grid = [[cell(n,b['palaces'][str(n)]) for n in row] for row in ((4,9,2),(3,5,7),(8,1,6))]
        chart.table(grid[0], grid[1:])
    return chart.finish('qimen/')
