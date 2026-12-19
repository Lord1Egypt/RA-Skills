from . import Chart


def label(line):
    return line['relative'] + ' ' + line['gan'] + line['zhi'] + line['wuxing']


def render(data, plain):
    r = data['result']
    detail = r.get('_time_detail') or {}
    chart = Chart('六爻排盘 · 农历时间起卦', plain)
    chart.add(data['cast_time'].replace('T', ' ') + '　' + detail.get('lunar_caption', ''),
              '四柱　' + r['bazi'])
    chart.table(['月建', '日辰', '空亡', '卦身'], [[r[k] for k in ('yuejian','richen','kongwang','guashen')]])
    chart.add('床帐　' + '、'.join(r['chuangzhang']) + '　香闺　' + '、'.join(r['xianggui']))
    chart.section(r['benguaming_full'] + ' → ' + r['bianguaming_full'])
    types = [r['guagong'] + '宫', *r['bengua_type']]
    if r['biangua_type']:
        types.append('变卦' + '、'.join(r['biangua_type']))
    rows = []
    for n in range(6, 0, -1):
        yao = r[f'yao_{n}']
        a, b = yao['origin'], yao['variant']
        position = '初二三四五上'[n-1] + '爻'
        mark = ''
        if a['is_changed']:
            mark = '○' if a['line'] == '⚊' else '✕'
            types.append(position + '动')
        if a['is_subject']:
            position += ' 世'
        if a['is_object']:
            position += ' 应'
        original = label(a)
        if a.get('fushen'):
            original += '\n伏 ' + label(a['fushen'])
        rows.append([yao['liushen'], position, original, a['line'], mark, label(b), b['line']])
    chart.add(' · '.join(types))
    chart.table(['六神','爻位','本卦','爻','动','变卦','爻'], rows)
    stars = [[s['name'], '、'.join(s['zhi'])] for s in r['shensha']]
    if stars:
        chart.section('神煞')
        if len(stars) % 2:
            stars.append(['',''])
        chart.table(['神煞','地支'] * 2, [a+b for a,b in zip(stars[::2],stars[1::2])])
    if detail:
        t = detail
        chart.section('起卦明细')
        chart.add(f"年支{t['year_zhi']}（{t['year_zhi_seq']}）＋月{t['lunar_month']}＋日{t['lunar_day']}＝{t['sum_upper']}，上卦{t['upper_gua']}（{t['upper_mod8']}）",
                  f"{t['sum_upper']}＋时支{t['time_zhi']}（{t['time_zhi_seq']}）＝{t['sum_lower']}，下卦{t['lower_gua']}（{t['lower_mod8']}），第{t['moving_yao']}爻动")
    return chart.finish('liuyao/')
