#!/usr/bin/env python3
"""Render sourced prospect records locally. Does not collect, score, or verify leads."""
import html
import json
import sys
from pathlib import Path
from urllib.parse import urlparse


def text(v):
    if v is None or v == '':
        return '—'
    if isinstance(v, list):
        return '；'.join(text(x) for x in v) or '—'
    if isinstance(v, dict):
        return '；'.join(f'{k}：{text(x)}' for k, x in v.items()) or '—'
    return str(v)


def esc(v):
    return html.escape(text(v), quote=True)


def link(url, label):
    try:
        u = str(url or '').strip()
        p = urlparse(u)
        if p.scheme in {'http', 'https'} and p.hostname and p.username is None and p.password is None:
            return f'<a href="{html.escape(u, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>'
    except ValueError:
        pass
    return esc(label)


def array(v):
    return v if isinstance(v, list) else ([] if v is None else [v])


def lead_row(lead):
    evidence = lead.get('evidence') or lead.get('sales_service_evidence')
    timing = lead.get('timing_signal') or lead.get('hiring_signal') or lead.get('funding_signal')
    sources = ' '.join(link(u, f'来源{i}') for i, u in enumerate(array(lead.get('source_urls')), 1)) or '—'
    roles = lead.get('suggested_roles', lead.get('target_roles'))
    searchable = ' '.join(text(lead.get(k)) for k in ('company_name', 'country', 'channel_type', 'channel_status', 'suggested_roles')).casefold()
    cells = [
        esc(lead.get('rank')),
        f'<b>{link(lead.get("website_url"), lead.get("company_name"))}</b><br>{link(lead.get("linkedin_company_url"), "公司页")}<br>{esc(lead.get("inclusion_reason"))}',
        f'{esc(lead.get("country"))}<br>{esc(lead.get("city"))}<br>覆盖：{esc(lead.get("territory"))}',
        f'{esc(lead.get("channel_type"))}<br>{esc(lead.get("channel_status"))}<br>硬条件：{esc(lead.get("hard_conditions_status"))}',
        f'相关性：{esc(lead.get("product_relevance", lead.get("packaging_relevance")))}<br>{esc(evidence)}<br>销售：{esc(lead.get("sales_capability"))}<br>工程／售后：{esc(lead.get("engineering_capability"))}／{esc(lead.get("after_sales_capability"))}',
        esc(timing),
        f'<b>{esc(lead.get("score"))} · {esc(lead.get("grade"))}</b><br>置信度：{esc(lead.get("confidence"))}<br>风险：{esc(lead.get("competitor_risk"))}<details><summary>评分依据</summary>{esc(lead.get("score_breakdown"))}<br>封顶：{esc(lead.get("score_caps"))}</details>',
        f'建议角色：{esc(roles)}<br>联系人：{esc(lead.get("confirmed_contact"))}<br>状态：{esc(lead.get("contact_status"))}<br>下一步：{esc(lead.get("next_validation_action"))}',
        f'{sources}<br>采集：{esc(lead.get("captured_at"))}<br>证据状态：{esc(lead.get("evidence_status"))}'
    ]
    return f'<tr data-search="{html.escape(searchable, quote=True)}">'+''.join(f'<td>{c}</td>' for c in cells)+'</tr>'


def render(d):
    groups = {'priority': [], 'review': []}
    exclusions = array(d.get('exclusions'))[:]
    for lead in d.get('leads', []):
        if lead.get('channel_status') == 'excluded' or lead.get('hard_conditions_status') == 'failed':
            exclusions.append({'company_name': lead.get('company_name'), 'reason': lead.get('exclusion_reason') or '未通过资格条件'})
            continue
        group = lead.get('list_group', 'review')
        if group not in groups:
            raise ValueError('list_group must be priority or review')
        if group == 'priority' and (lead.get('channel_status') != 'confirmed' or lead.get('hard_conditions_status') != 'met'):
            raise ValueError('Priority records require confirmed channel status and met hard conditions')
        groups[group].append(lead)
    headers = ['#','公司与入选理由','地区／覆盖','渠道身份','产品相关性与能力证据','时机信号','评分与风险','角色／联系人／下一步','来源与采集时间']
    def table(title, leads):
        body = '<div class="table"><table><thead><tr>'+''.join(f'<th>{x}</th>' for x in headers)+'</tr></thead><tbody>'+''.join(lead_row(x) for x in leads)+'</tbody></table></div>' if leads else '<p>本次无符合该分组条件的记录；请查看限制与待核验事项。</p>'
        return f'<section class="panel"><h2>{title}（{len(leads)}）</h2>{body}</section>'
    def items(values):
        return '<ul>'+''.join(f'<li>{esc(v)}</li>' for v in array(values))+'</ul>' if values else '<p>—</p>'
    icp = d.get('icp') or {}
    chips = ' '.join(f'<span>{label}：{esc(icp.get(key))}</span>' for label,key in [('产品','product'),('地区','region'),('渠道','channel_types'),('目标数','target_count')])
    stats = ''.join(f'<span>{label}：{count}</span>' for label,count in [('优先联系',len(groups['priority'])),('人工复核',len(groups['review'])),('排除记录',len(exclusions))])
    return f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(d.get('title','海外 B2B 潜客报告'))}</title><style>
body{{font:14px/1.6 Arial,"Microsoft YaHei",sans-serif;margin:0;background:#f5f7fb;color:#182230}}main{{max-width:1700px;margin:auto;padding:28px}}header,.panel{{background:white;border:1px solid #e1e7ef;border-radius:16px;padding:22px;margin-bottom:16px}}header{{background:linear-gradient(135deg,#103b76,#1670d2);color:white}}h1{{margin:0 0 10px}}span{{display:inline-block;border:1px solid #c5d5eb;border-radius:20px;padding:5px 10px;margin:4px}}.table{{overflow:auto}}table{{border-collapse:collapse;width:100%;min-width:1650px}}th,td{{border-bottom:1px solid #e4e8ee;text-align:left;vertical-align:top;padding:10px}}th{{background:#edf3fb}}td{{overflow-wrap:anywhere}}a{{color:#1261bd}}.audit{{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}}input{{padding:10px;border:1px solid #c9d3e1;border-radius:8px;width:min(90%,360px)}}.muted{{color:#657185}}@media(max-width:800px){{main{{padding:14px}}.audit{{grid-template-columns:1fr}}}}
</style></head><body><main><header><h1>{esc(d.get('title','海外 B2B 潜客报告'))}</h1><div>{chips}</div><p>{esc(d.get('summary'))}</p></header><section class="panel">{stats}<p><label for="q">筛选公司、国家、渠道或角色</label><br><input id="q" type="search"></p></section>{table('优先联系名单',groups['priority'])}{table('人工复核池',groups['review'])}<section class="panel audit"><div><h2>排除记录</h2>{items(exclusions)}</div><div><h2>限制与待核验</h2>{items(d.get('limitations'))}</div><div><h2>数据来源类型</h2>{items(d.get('data_sources'))}</div></section><p class="muted">报告生成时间：{esc(d.get('generated_at'))}。各公司采集时间见明细。缺失值以“—”显示；评分表示跟进优先级，不代表采购意向或成交概率。</p></main><script>const q=document.getElementById('q');q.addEventListener('input',()=>{{const x=q.value.toLowerCase();document.querySelectorAll('tbody tr').forEach(r=>{{r.hidden=!!x&&!r.dataset.search.includes(x)}})}});</script></body></html>'''


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: render_prospect_html.py input.json output.html')
    data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    output = Path(sys.argv[2])
    if output.suffix.lower() not in {'.htm', '.html'}:
        raise SystemExit('Expected a new .html output file')
    output.parent.mkdir(parents=True, exist_ok=True)
    page = render(data)
    with output.open('x', encoding='utf-8') as stream:
        stream.write(page)
    print(output.resolve())
