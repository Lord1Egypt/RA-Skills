#!/usr/bin/env python3
"""Render normalized MCP query data locally; never fetch data or read credentials."""

import argparse
import html
import json
from pathlib import Path
from urllib.parse import urlsplit


def text(value):
    return html.escape('未返回' if value is None else str(value), quote=True)


def link(label, url):
    try:
        parsed = urlsplit(url) if isinstance(url, str) else None
        allowed = parsed and parsed.scheme in ('http', 'https') and parsed.hostname and parsed.username is None and parsed.password is None
    except ValueError:
        allowed = False
    if allowed:
        return '<a href="{}" target="_blank" rel="noopener noreferrer">{}</a>'.format(text(url), text(label))
    return text(label)


def load_cache(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError('缓存必须为对象')
    if not isinstance(data.get('rank_date'), str) or not data['rank_date']:
        raise ValueError('缺少数据日期 rank_date')
    if not isinstance(data.get('category'), str) or not data['category']:
        raise ValueError('缺少分类 category')
    articles = data.get('articles')
    if not isinstance(articles, list) or not all(isinstance(row, dict) for row in articles):
        raise ValueError('articles 必须是记录列表')
    for row in articles:
        metrics = row.get('metrics', {})
        if not isinstance(metrics, dict):
            raise ValueError('metrics 必须为对象，未知指标可省略')
        for key in ('interactions', 'likes', 'comments', 'collects', 'shares'):
            if key in metrics and not isinstance(metrics[key], dict):
                raise ValueError('每项指标必须为包含 total / added 的对象')
    return data


def generate_html(data, top=20):
    rows = []
    for article in data['articles'][:top]:
        info = '{}<br>{}<br>粉丝：{}'.format(
            link(article.get('title') or '标题未返回', article.get('note_url')),
            link(article.get('author'), article.get('author_url')),
            text(article.get('fans')))
        cells = [text(article.get('rank')), info]
        for key in ('interactions', 'likes', 'comments', 'collects', 'shares'):
            metric = article.get('metrics', {}).get(key, {})
            added = metric.get('added')
            add_text = '新增未返回' if added is None else '↑新增 {}'.format(text(added))
            cells.append('{}<br><small>{}</small>'.format(text(metric.get('total')), add_text))
        rows.append('<tr>' + ''.join('<td>{}</td>'.format(c) for c in cells) + '</tr>')
    metadata = '数据日期：{} · 分类：{} · 展示 {} / {} 条'.format(
        text(data['rank_date']), text(data['category']),
        min(top, len(data['articles'])), len(data['articles']))
    if data.get('queried_at'):
        metadata += ' · 查询时间：' + text(data['queried_at'])
    if data.get('updated_at'):
        metadata += ' · 数据更新时间：' + text(data['updated_at'])
    return '''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>小红书每日爆款笔记</title>
<style>
body{font:15px/1.6 system-ui,sans-serif;background:#fff5f7;color:#262626;margin:0;padding:24px}
main{max-width:1200px;margin:auto}h1,a{color:#e82950}p{color:#666}
.table-wrap{overflow:auto}table{border-collapse:collapse;background:white;width:100%}
th,td{padding:14px;border-bottom:1px solid #eee;text-align:left;vertical-align:top}
th{background:#ffe5eb;white-space:nowrap}td:nth-child(2){min-width:200px}small{color:#777}
button{border:0;background:#e82950;color:white;padding:10px 18px;border-radius:8px;cursor:pointer}
@media print{body{background:white;padding:0}button{display:none}.table-wrap{overflow:visible}tr{break-inside:avoid}}
</style><main><h1>小红书每日爆款笔记</h1><p>''' + metadata + '''</p>
<button onclick="window.print()">打印 / 另存 PDF</button><div class="table-wrap"><table>
<thead><tr><th>排名</th><th>笔记信息</th><th>互动数</th><th>点赞</th><th>评论</th><th>收藏</th><th>分享</th></tr></thead>
<tbody>''' + ''.join(rows) + '''</tbody></table></div>
<p>数据来自本次小题 MCP 查询；未返回的字段已明确标注。</p></main></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input_json', required=True, help='由 MCP 结果显式映射的本地缓存')
    parser.add_argument('--output', required=True, help='HTML 输出路径')
    parser.add_argument('--top', type=int, choices=range(1, 51), default=20, metavar='1..50')
    args = parser.parse_args()
    try:
        data = load_cache(args.input_json)
        output = generate_html(data, args.top)
        if Path(args.output).suffix.lower() not in ('.htm','.html'): raise ValueError('请选择 HTML 文件')
        with Path(args.output).open('x',encoding='utf-8') as fp: fp.write(output)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, 'HTML 生成失败：{}\n'.format(exc))
    print('已生成：{}'.format(args.output))


if __name__ == '__main__':
    main()
