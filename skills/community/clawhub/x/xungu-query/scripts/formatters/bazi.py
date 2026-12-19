from . import Chart


def hidden(pillar):
    stems = pillar.get('shi_shen_zhi_full', [])
    names = pillar.get('shi_shen_zhi_list', [])
    return '\n'.join(gan + (names[i] if i < len(names) else '') for i,gan in enumerate(stems)) or '—'


def render(data, plain):
    if data.get('auth_status') != 'AUTHENTICATED':
        return '查看个人八字需要有效的 XUNGU_API_TOKEN。https://www.xungufa.com/apikey/'
    c = data.get('chart')
    chart = Chart('八字排盘 · 禄命古法', plain)
    if c:
        chart.add(c['solar_date'] + '　' + c['time_method'] + '计时', c['lunar_date'])
        p = c['pillars']
        keys = ('year','month','day','time')
        four = [p[k] for k in keys]
        ruler = (c.get('current_liu_nian') or {}).get('ruler_pillar')
        headers = [label + ('·主' if key == ruler else '') for key, label in
                   zip(keys, ('年柱','月柱','日柱','时柱'))]
        rows = []
        for title, key in [('纳音','na_yin'),('主星','shi_shen_gan'),('天干','gan'),('地支','zhi'),
                           ('藏干',None),('长生','di_shi'),('旬空','xun_kong')]:
            rows.append([title]+[x.get(key,'—') if key else hidden(x) for x in four])
        rows.append(['神煞']+['\n'.join(x.get('shen_sha_names',[])) or '—' for x in four])
        chart.table(['项目', *headers], rows)
        chart.add('　'.join(f"{label} {p[k]['gan']}{p[k]['zhi']}" for label,k in
                           [('胎元','tai_yuan'),('命宫','ming_gong'),('身宫','shen_gong')] if k in p))
        chart.section('大运 · 虚岁')
        rows = []
        for d in c['da_yun']:
            rows.append([f"{d['start_age']}–{d['end_age']}", f"{d['start_year']}–{d['end_year']}",
                         d['gan_zhi'] + ('（当前）' if d['is_current'] else ''), d['na_yin'],
                         '、'.join(d['shen_sha'] or []) or '—'])
        if rows:
            chart.table(['虚岁','公历年','大运','纳音','神煞'], rows)
        y = c['current_liu_nian']
        if y:
            chart.section('当前流年')
            chart.add(f"{y['year']}年　虚岁{y['age']}　{y['gan_zhi']}　{y['na_yin']}　{y['life_stage']}",
                      '神煞　' + ('、'.join(y['shen_sha'] or []) or '—'))
    else:
        chart.add('四柱　' + '　'.join(data['bazi']), '当前接口仅返回四柱和评分。')
    chart.section('本命与今日运势')
    for label,key in [('本命','natal_fortune'),('今日','daily_fortune')]:
        score = data[key]
        chart.add(f"{label}　{score.get('level','')}　{score.get('score','—')} 分")
    if data.get('time_method_warning'):
        chart.add(data['time_method_warning'])
    return chart.finish('')
