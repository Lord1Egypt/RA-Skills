from . import Chart, ring

BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
STEMS = '甲乙丙丁戊己庚辛壬癸'


def star_label(star):
    name = star['name'] + star.get('brightnessRaw','')
    if star.get('siHua'):
        name += '化' + star['siHua']
    return name


def render(data, plain, params):
    result = data['result']
    c, birth, layer = result['chart'], result['birth'], result['selected']
    chart = Chart('紫微斗数 · ' + layer['label'], plain)
    chart.add(f"{birth['effective_time']}　{birth['method_label']}　{c['yinYangGender']}",
              birth['lunar_date'] + '　' + BRANCHES[birth['hour']] + '时　' + ' '.join(birth['pillars']),
              f"命宫 {BRANCHES[c['mingGongBranch']]}　身宫 {BRANCHES[c['shenGongBranch']]}　{c['wuxingJuName']}")
    transit = result['transit']
    if layer['key'] != 'natal':
        chart.add('运限　' + params.get('target_date',transit['lunar']).replace('T',' ') + f"　虚岁{transit['age']}")
    cells, rows = {}, []
    for p in c['palaces']:
        branch = BRANCHES[p['branch']]
        name = p['name'] + ('·身' if p['isShenGong'] else '')
        major = [star_label(s) for s in p['stars'] if s['type']=='major']
        others = [star_label(s) for s in p['stars'] if s['type']!='major']
        cells[branch] = branch + ' ' + name + '\n' + (' '.join(major) or '空宫')
        row = [STEMS[p['stem']]+branch, name, '、'.join(major) or '空宫', '\n'.join('、'.join(others[i:i+3]) for i in range(0,len(others),3)) or '—',
               '–'.join(map(str,p['daXianAge']))]
        if layer['key'] != 'natal':
            row.append(layer['palace_names'][str(p['branch'])])
        rows.append(row)
    ring(chart, cells, ['命主 '+c['mingZhu'],'身主 '+c['shenZhu'],c['wuxingJuName'],layer['label']])
    for item in transit['layers']:
        if item['key'] in ('natal', layer['key']):
            chart.add(item['label']+'四化　'+'　'.join(item['sihua'][k]+'化'+k for k in '禄权科忌'))
    chart.section('十二宫 · 星曜与大限')
    headers = ['宫干支','本命宫','主星','辅星与杂曜','虚岁']
    if layer['key'] != 'natal':
        headers.append(layer['label']+'宫')
    chart.table(headers, rows)
    if layer.get('stars'):
        chart.add(layer['label']+'流曜　'+'、'.join(s['name']+'在'+BRANCHES[s['branch']] for s in layer['stars']))
    if result.get('patterns'):
        chart.add('本命格局　'+'、'.join(p['name'] for p in result['patterns']))
    return chart.finish('ziwei/')
