#!/usr/bin/env python3
"""Dependency-free structural checks for a Markdown lesson, not a cutting simulation."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


def validate(path, single_file=False, required_sections=None, required_text=None, forbidden_text=None):
    path = Path(path).resolve()
    errors = []
    report = {
        'valid': False, 'mode': 'markdown', 'errors': errors,
        'physical_trial_verified': False,
        'not_verified': ['引用和外部编号真实性', '折叠几何、纸桥连通与剪线可达性', '实体试剪与材料可剪性'],
    }
    try:
        body = path.read_text(encoding='utf-8-sig')
    except (OSError, UnicodeError) as exc:
        errors.append(f'无法读取正文: {exc}')
        return report
    if not body.strip():
        errors.append('正文为空')
    # Fenced examples are not student instructions or headings.
    lines, fence = [], None
    for line in body.splitlines():
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = token[0]
            elif token[0] == fence:
                fence = None
            continue
        if fence is None:
            lines.append(line)
    headings = [m.group(2).strip().rstrip('#').strip() for line in lines
                if (m := re.match(r'^(#{1,6})\s+(.+)', line))]
    if not any(re.match(r'^#\s+\S', line) for line in lines):
        errors.append('缺少一级标题')
    if sum(bool(re.match(r'^#{2,6}\s+\S', line)) for line in lines) < 2:
        errors.append('缺少分节正文（至少两个分节）')
    for section in required_sections or []:
        if section not in headings:
            errors.append(f'缺少要求章节: {section}')
    for literal in required_text or []:
        if literal not in body:
            errors.append(f'缺少要求文本: {literal}')
    for literal in forbidden_text or []:
        if literal in body:
            errors.append(f'出现禁止文本: {literal}')
    groups, current = [], []
    for line in lines:
        if re.match(r'^#{1,6}\s', line):
            if current:
                groups.append(current)
                current = []
        elif m := re.match(r'^\s{0,3}(\d+)[.)、]\s*(\S.*)', line):
            current.append(int(m.group(1)))
    if current:
        groups.append(current)
    if not any(len(group) >= 2 for group in groups):
        errors.append('缺少至少两个连续编号操作')
    if any(group != list(range(1, len(group) + 1)) for group in groups):
        errors.append('各分节编号应从1连续递增')
    visible = '\n'.join(lines)
    if not re.search(r'\d\s*(?:mm|cm|毫米|厘米|g/m[²2]|g/㎡|克|层)', visible, re.I):
        errors.append('缺少带单位的操作或材料参数')
    if re.search(r'\bTODO\b|待补正文|此处填写|正文待生成', visible, re.I):
        errors.append('正文含未完成占位内容')
    for target in re.findall(r'!\[[^\]]*\]\(\s*(<[^>]+>|[^\s)]+)', visible):
        target = target.strip('<>')
        parsed = urlsplit(target)
        if parsed.scheme in ('http', 'https') or (parsed.netloc and not parsed.scheme):
            if '远程图片内容' not in report['not_verified']:
                report['not_verified'].append('远程图片内容')
            continue
        if parsed.scheme:
            errors.append(f'图片应为交付目录内相对路径或明确的网络链接: {target}')
            continue
        asset = (path.parent / unquote(parsed.path)).resolve()
        if not asset.is_relative_to(path.parent) or not asset.is_file():
            errors.append(f'本地图片不存在或越出交付目录: {target}')
    if single_file:
        extras = [p.name for p in path.parent.iterdir() if p != path]
        if extras:
            errors.append('单文件交付目录含额外文件或目录: ' + ', '.join(sorted(extras)))
    report['numbered_steps_count'] = max((len(g) for g in groups), default=0)
    report['valid'] = not errors
    return report


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lesson', type=Path)
    parser.add_argument('--single-file', action='store_true')
    parser.add_argument('--require-section', action='append', default=[])
    parser.add_argument('--require-text', action='append', default=[])
    parser.add_argument('--forbid-text', action='append', default=[])
    parser.add_argument('--report', type=Path, help='Explicit optional local check report; never an official score')
    args = parser.parse_args()
    if args.report:
        report_path, lesson_path = args.report.resolve(), args.lesson.resolve()
        if report_path == lesson_path:
            parser.error('报告路径不能覆盖正文')
        if args.single_file and report_path.is_relative_to(lesson_path.parent):
            parser.error('单文件模式的报告应存放在交付目录以外')
    report = validate(args.lesson, args.single_file, args.require_section, args.require_text, args.forbid_text)
    if args.report:
        try:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        except OSError as exc:
            report['errors'].append(f'无法写入报告: {exc}')
            report['valid'] = False
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    sys.exit(main())
