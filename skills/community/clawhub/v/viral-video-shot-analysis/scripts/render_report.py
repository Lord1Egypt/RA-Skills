#!/usr/bin/env python3
"""Render an evidence-based analysis JSON as standalone HTML (no network)."""
import argparse
import html
import json
from pathlib import Path
from urllib.parse import urlsplit

DIMENSIONS = ("开场吸引力", "信息结构", "价值与证据", "叙事与情绪", "视听表达", "行动承接")


def required_text(obj, key):
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} 必须是非空文本")
    return value


def rows(data, key, fields):
    value = data.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} 必须是数组")
    for row in value:
        if not isinstance(row, dict):
            raise ValueError(f"{key} 的每项必须是对象")
        for field in fields:
            required_text(row, field)
    return value


def validate(data):
    if not isinstance(data, dict):
        raise ValueError("输入必须是 JSON 对象")
    for field in ("title", "summary", "scope"):
        required_text(data, field)
    rows(data, "segments", ("time", "observed", "interpretation"))
    scores = rows(data, "scores", ("dimension", "reason", "evidence"))
    if len(scores) != 6 or {row["dimension"] for row in scores} != set(DIMENSIONS):
        raise ValueError("scores 必须各包含六个规定维度一次")
    for row in scores:
        if "score" not in row:
            raise ValueError("缺失评分需明确填 null")
        value = row["score"]
        if value is not None and (type(value) is not int or not 0 <= value <= 5):
            raise ValueError("score 只能是 0–5 整数或 null")
    rows(data, "strategies", ("action", "basis", "adaptation"))
    limitations = data.get("limitations")
    if not isinstance(limitations, list) or not all(isinstance(x, str) and x.strip() for x in limitations):
        raise ValueError("limitations 必须是文本数组")
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("sources 必须是数组")
    for source in sources:
        if not isinstance(source, dict):
            raise ValueError("sources 每项必须是对象")
        required_text(source, "label")
        if "url" in source:
            url = required_text(source, "url")
            parsed = urlsplit(url)
            if (parsed.scheme not in ("http", "https") or not parsed.hostname
                    or parsed.username is not None or parsed.password is not None
                    or any(c.isspace() or ord(c) < 32 for c in url)):
                raise ValueError("来源 URL 必须是无凭证的 HTTP(S) 链接")
    return data


def esc(value):
    return html.escape(str(value), quote=True)


def table(headers, data):
    if not data:
        return '<p class="muted">暂无可呈现内容，见分析范围与限制。</p>'
    head = ''.join(f'<th scope="col">{esc(x)}</th>' for x in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{esc(x)}</td>' for x in row) + '</tr>' for row in data)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def render(data):
    validate(data)
    segment_table = table(("时间段", "观察与证据", "作用与解释"),
                          [(x['time'], x['observed'], x['interpretation']) for x in data['segments']])
    indexed = {x['dimension']: x for x in data['scores']}
    score_table = table(("维度", "评价", "理由", "片段证据"), [
        (d, "无法评价" if indexed[d]['score'] is None else f"{indexed[d]['score']} / 5",
         indexed[d]['reason'], indexed[d]['evidence']) for d in DIMENSIONS])
    strategy_table = table(("建议", "依据", "迁移方式与条件"),
                           [(x['action'], x['basis'], x['adaptation']) for x in data['strategies']])
    limitations = ''.join(f'<li>{esc(x)}</li>' for x in data['limitations'])
    sources = []
    for source in data.get('sources', []):
        label = esc(source['label'])
        if 'url' in source:
            label = f'<a href="{esc(source["url"])}" rel="noreferrer noopener">{label}</a>'
        sources.append(f'<li>{label}</li>')
    source_section = '<section><h2>材料来源</h2><ul>' + ''.join(sources) + '</ul></section>' if sources else ''
    limit_section = '<section><h2>分析限制</h2><ul>' + limitations + '</ul></section>' if limitations else ''
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(data['title'])}</title>
<style>
:root{{color-scheme:light}}*{{box-sizing:border-box}}body{{margin:0;background:#f5f7fa;color:#1b2638;font:16px/1.7 system-ui,sans-serif}}
main{{max-width:1100px;margin:32px auto;padding:32px;background:white;border-radius:16px}}h1{{font-size:30px;line-height:1.35}}h2{{font-size:21px;margin-top:32px}}
p,td,li{{white-space:pre-wrap;overflow-wrap:anywhere}}.brand{{font-weight:700;color:#276868}}.scope{{padding:16px;background:#eff5f5;border-radius:8px}}
.table-wrap{{overflow-x:auto}}table{{border-collapse:collapse;width:100%;min-width:620px}}th,td{{text-align:left;vertical-align:top;border-bottom:1px solid #dde4eb;padding:12px}}th{{background:#eff3f7}}.muted{{color:#586678}}a{{color:#175f9e}}
@media(max-width:640px){{main{{margin:0;padding:20px;border-radius:0}}h1{{font-size:25px}}}}
@media print{{body{{background:white}}main{{margin:0;max-width:none;padding:0}}.table-wrap{{overflow:visible}}table{{min-width:0}}thead{{display:table-header-group}}tr{{break-inside:avoid}}}}
</style></head><body><main>
<div class="brand">小题 XT · 爆款视频拆解</div><h1>{esc(data['title'])}</h1>
<p>{esc(data['summary'])}</p><p class="scope">{esc(data['scope'])}</p>
<section><h2>时间段拆解</h2>{segment_table}</section>
<section><h2>六维内容评价</h2><p class="muted">评分是基于本次素材的编辑判断，不是平台指标或传播效果预测；无法观察的维度不计为零。</p>{score_table}</section>
<section><h2>可迁移策略与优化建议</h2>{strategy_table}</section>
{limit_section}{source_section}</main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path, help='UTF-8 analysis JSON')
    parser.add_argument('--out', required=True, type=Path, help='New .html output file')
    args = parser.parse_args()
    try:
        if args.out.suffix.lower() != '.html':
            raise ValueError('输出文件必须使用 .html 后缀')
        if args.input.resolve() == args.out.resolve():
            raise ValueError('输入与输出不能是同一文件')
        result = render(json.loads(args.input.read_text(encoding='utf-8')))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('x', encoding='utf-8') as stream:
            stream.write(result)
    except (OSError, ValueError) as error:
        parser.exit(2, f'报告未生成：{error}\n')
    print(args.out.resolve())


if __name__ == '__main__':
    main()
