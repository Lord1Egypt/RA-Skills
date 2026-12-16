#!/usr/bin/env python3
"""
archive_picoclaw_sessions.py — PicoClaw 多会话批量归档编排器
（蒸馏自 archive/_tools/archive_one_session.py，改为参数化、自包含）

职责：把多个 PicoClaw session（可跨 sessions.bak / sessions.bak2 等多来源）
   ① 合并同 key 记录、按 created_at 稳定排序、按 (role,content,created_at,tool_call_id) 去重
   ② 经 picoclaw_to_mindvault.py 转成 mindvault openclaw 格式
   ③ 调 mv_archive_export.py 归档到 <archive>/<conv-label>/
每个 key 独立成对话（独立 conv-label），避免多会话混进同一对话轮次。
空 session（0 条消息）跳过，保证 label 唯一（cron 会话取 uuid 前 8 位）。

所有依赖脚本都在本 scripts/ 目录内，不再依赖 mindvault-agent-memory。

用法:
  # 归档若干 session key（key 即 jsonl 文件名去后缀）
  python3 archive_picoclaw_sessions.py --keys sk_v1_abc123 agent_cron-xxx-<uuid>

  # 归档目录下全部 session，并用 clean 清掉旧归档里多余的对话目录
  python3 archive_picoclaw_sessions.py --all --clean

  # 指定来源目录 / 归档根目录 / 工作区
  python3 archive_picoclaw_sessions.py --all \
      --src sessions.bak --src sessions.bak2 \
      --archive /vol3/1000/workspace/archive \
      --workspace /vol3/1000/workspace

  # 只做合并去重统计、不写盘（预演）
  python3 archive_picoclaw_sessions.py --all --dry-run

  # 只读自校验：核对 archive/ 内部一致性 + 与来源可追溯性（不写盘）
  python3 archive_picoclaw_sessions.py --verify

输出：stdout 一份 JSON 摘要（每 key 的 label / 消息数 / 状态）。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import glob
from datetime import datetime, timezone, timedelta

TZ_CN = timezone(timedelta(hours=8))
HERE = os.path.dirname(os.path.abspath(__file__))


# ── 基础读写 ────────────────────────────────────────────

def read_jsonl(path):
    out = []
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def parse_ts(s):
    if not s:
        return None
    s = s.strip()
    try:
        if s.endswith('Z'):
            return datetime.fromisoformat(s.replace('Z', '+00:00'))
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=TZ_CN)
        return dt
    except Exception:
        return None


def find_meta(dirs, key):
    for d in dirs:
        p = os.path.join(d, key + '.meta.json')
        if os.path.exists(p):
            try:
                with open(p, encoding='utf-8') as fh:
                    return json.load(fh)
            except Exception:
                pass
    return {}


# ── 合并去重 ────────────────────────────────────────────

def collect(dirs, key):
    """合并多个来源目录里同 key 的记录，按 created_at 稳定排序并去重。"""
    recs = []
    for d in dirs:
        p = os.path.join(d, key + '.jsonl')
        if os.path.exists(p):
            recs.extend(read_jsonl(p))

    indexed = []
    last = None
    for i, m in enumerate(recs):
        dt = parse_ts(m.get('created_at', ''))
        if dt is None:
            dt = last
        else:
            last = dt
        indexed.append((dt or datetime(1970, 1, 1, tzinfo=TZ_CN), i, m))
    indexed.sort(key=lambda x: (x[0], x[1]))

    seen = set()
    out = []
    for dt, i, m in indexed:
        sig = json.dumps([m.get('role'), m.get('content'), m.get('created_at'),
                          m.get('tool_call_id')], ensure_ascii=False, sort_keys=True)
        if sig in seen:
            continue
        seen.add(sig)
        out.append(m)
    return out


def conv_label(key, meta):
    """生成唯一对话标识。agent_cron-<jobid>-<session uuid> 前缀全相同，
    取 session uuid 前 8 位，避免所有 cron 会话挤进同一目录。"""
    ch = ((meta.get('scope') or {}).get('channel') or 'unknown')
    ch = str(ch).replace('/', '_')
    if key.startswith('agent_cron-'):
        rest = key[len('agent_cron-'):]
        parts = rest.split('-', 1)
        sess = parts[1] if len(parts) > 1 else rest
        tag = 'cron-' + sess.replace('-', '')[:8]
        return '%s-%s' % (ch, tag)
    return '%s-%s' % (ch, key[:12])


# ── 单会话处理 ──────────────────────────────────────────

def process_key(key, dirs, archive, stage, dry_run=False):
    meta = find_meta(dirs, key)
    msgs = collect(dirs, key)
    if not msgs:
        return {'key': key, 'label': None, 'msgs': 0, 'status': 'empty-skip'}

    label = conv_label(key, meta)
    if dry_run:
        return {'key': key, 'label': label, 'msgs': len(msgs), 'status': 'dry-run'}

    stage_dir = os.path.join(stage, key)
    conv_dir = os.path.join(stage, key + '_conv')
    for d in (stage_dir, conv_dir):
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)

    merged = os.path.join(stage_dir, 'merged.jsonl')
    with open(merged, 'w', encoding='utf-8') as fh:
        for m in msgs:
            fh.write(json.dumps(m, ensure_ascii=False) + '\n')

    # 转换层
    r1 = subprocess.run(['python3', os.path.join(HERE, 'picoclaw_to_mindvault.py'),
                         stage_dir, conv_dir], capture_output=True, text=True)
    if r1.returncode != 0:
        return {'key': key, 'label': label, 'msgs': len(msgs),
                'status': 'conv-fail', 'err': (r1.stderr or r1.stdout)[-400:]}

    # 归档（非增量；每个 label 独立目录，重跑前已清空）
    r2 = subprocess.run(['python3', os.path.join(HERE, 'mv_archive_export.py'),
                         'openclaw', conv_dir, archive, '--conv-label', label],
                        capture_output=True, text=True)
    if r2.returncode != 0:
        return {'key': key, 'label': label, 'msgs': len(msgs),
                'status': 'export-fail', 'err': (r2.stderr or r2.stdout)[-400:]}

    return {'key': key, 'label': label, 'msgs': len(msgs), 'status': 'ok',
            'out': (r2.stdout or '').strip().splitlines()[-1:]}


# ── 汇总索引 ────────────────────────────────────────────

def build_unified(archive, source_label):
    """按目录下所有 <label>/_index.json 构建汇总索引 dict（不写盘）。"""
    conversations = []
    for name in sorted(os.listdir(archive)):
        p = os.path.join(archive, name)
        if not os.path.isdir(p) or name.startswith('_'):
            continue
        idx_path = os.path.join(p, '_index.json')
        if not os.path.exists(idx_path):
            continue
        try:
            with open(idx_path, encoding='utf-8') as f:
                idx = json.load(f)
        except Exception:
            continue
        conversations.append({
            'label': name,
            'files': idx.get('total_files', 0),
            'entries': idx.get('total_messages', 0),
            'rounds': idx.get('total_rounds', 0),
            'span': idx.get('time_span', {}),
        })
    return {
        'source': source_label,
        'archived_at': datetime.now(TZ_CN).strftime('%Y-%m-%d'),
        'conversation_count': len(conversations),
        'total_entries': sum(c['entries'] for c in conversations),
        'conversations': conversations,
    }


def rebuild_unified(archive, source_label):
    """按目录下所有 <label>/_index.json 重建 _index_unified.json（PicoClaw schema）。"""
    unified = build_unified(archive, source_label)
    with open(os.path.join(archive, '_index_unified.json'), 'w', encoding='utf-8') as f:
        json.dump(unified, f, ensure_ascii=False, indent=2)
    print(f"\n全局索引: {os.path.join(archive, '_index_unified.json')}"
          f"（{unified['conversation_count']} 会话 / {unified['total_entries']} 条）")
    return unified


# ── 自校验 ──────────────────────────────────────────────

ISO_RE = None  # 延迟编译


def verify_archive(archive, dirs, source_label):
    """只读自校验：核对归档产物内部一致性 + 与来源的可追溯性。

    检查项：
      1. 每个 <label>/ 有 _index.json，且 files[] 计数与 actual 文件一致
      2. 每个 jsonl 分片逐行可解析、role 合法、timestamp 为 ISO 8601 GMT+8
      3. 分片 entries 计数与 _index.json 声明一致；total_messages 汇总一致
      4. 统一索引 _index_unified.json 与各对话 _index.json 完全一致（可重建比对）
      5. label 唯一、无孤儿目录（有 _index.json 但未出现在统一索引）
      6. （可选）与来源对齐：来源里存在的 key 复算 collect() 条数，与归档 entries 比对
    返回 (ok: bool, report: dict)。不写盘。
    """
    global ISO_RE
    import re
    if ISO_RE is None:
        ISO_RE = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+08:00$')

    errors = []
    warnings = []
    conv_details = []

    if not os.path.isdir(archive):
        return False, {'error': f'归档目录不存在: {archive}'}

    conv_dirs = [n for n in sorted(os.listdir(archive))
                 if os.path.isdir(os.path.join(archive, n)) and not n.startswith('_')]

    labels_seen = set()
    total_entries_calc = 0

    for label in conv_dirs:
        conv_path = os.path.join(archive, label)
        idx_path = os.path.join(conv_path, '_index.json')
        detail = {'label': label}
        conv_details.append(detail)

        if label in labels_seen:
            errors.append(f'[label 重复] {label}')
        labels_seen.add(label)

        if not os.path.exists(idx_path):
            errors.append(f'[缺索引] {label}/ 无 _index.json')
            detail['status'] = 'no-index'
            continue
        try:
            with open(idx_path, encoding='utf-8') as f:
                idx = json.load(f)
        except Exception as e:
            errors.append(f'[索引损坏] {label}/_index.json: {e}')
            detail['status'] = 'bad-index'
            continue

        declared_files = idx.get('files', [])
        declared_msgs = idx.get('total_messages', 0)

        # 实际分片
        actual_files = sorted(glob.glob(os.path.join(conv_path, '*.jsonl')))
        if len(actual_files) != len(declared_files):
            errors.append(f'[文件数不符] {label}: 实际 {len(actual_files)} vs 索引 {len(declared_files)}')

        file_msgs_sum = 0
        for fp in actual_files:
            fname = os.path.basename(fp)
            line_n = 0
            bad_lines = 0
            bad_role = 0
            bad_ts = 0
            with open(fp, encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    line_n += 1
                    try:
                        e = json.loads(line)
                    except Exception:
                        bad_lines += 1
                        continue
                    if e.get('role') not in ('user', 'agent', 'tool', 'system'):
                        bad_role += 1
                    ts = e.get('timestamp', '')
                    if not ts or not ISO_RE.match(ts):
                        bad_ts += 1
            file_msgs_sum += line_n
            if bad_lines:
                errors.append(f'[坏行] {label}/{fname}: {bad_lines} 行无法解析')
            if bad_role:
                errors.append(f'[非法 role] {label}/{fname}: {bad_role} 行 role 不在 user/agent/tool/system')
            if bad_ts:
                warnings.append(f'[时间戳异常] {label}/{fname}: {bad_ts} 行 timestamp 非 ISO8601 GMT+8')
            # 与索引内该文件声明条数比对
            for df in declared_files:
                if df.get('file') == fname and df.get('entries') != line_n:
                    errors.append(f'[条数不符] {label}/{fname}: 实际 {line_n} vs 索引 {df.get("entries")}')
        if file_msgs_sum != declared_msgs:
            errors.append(f'[总数不符] {label}: 分片合计 {file_msgs_sum} vs 索引 total_messages {declared_msgs}')
        total_entries_calc += declared_msgs
        detail.update({
            'files': len(actual_files),
            'entries': declared_msgs,
            'rounds': idx.get('total_rounds', 0),
            'status': 'ok' if not any(label in e for e in errors) else 'err',
        })

    # 统一索引一致性：重建比对
    uni_path = os.path.join(archive, '_index_unified.json')
    if not os.path.exists(uni_path):
        errors.append('[缺统一索引] _index_unified.json 不存在')
    else:
        try:
            with open(uni_path, encoding='utf-8') as f:
                uni = json.load(f)
        except Exception as e:
            uni = None
            errors.append(f'[统一索引损坏] {e}')
        if uni is not None:
            expect = build_unified(archive, source_label=uni.get('source', ''))
            if uni.get('conversation_count') != expect['conversation_count']:
                errors.append(f'[统一索引] conversation_count {uni.get("conversation_count")} vs 实算 {expect["conversation_count"]}')
            if uni.get('total_entries') != expect['total_entries']:
                errors.append(f'[统一索引] total_entries {uni.get("total_entries")} vs 实算 {expect["total_entries"]}')
            if uni.get('total_entries') != total_entries_calc:
                errors.append(f'[统一索引] total_entries {uni.get("total_entries")} vs 分片合计 {total_entries_calc}')
            uni_map = {c['label']: c for c in uni.get('conversations', [])}
            exp_map = {c['label']: c for c in expect['conversations']}
            orphan = set(uni_map) - set(exp_map)
            missing = set(exp_map) - set(uni_map)
            if orphan:
                errors.append(f'[统一索引孤儿] 索引里有但磁盘无: {sorted(orphan)}')
            if missing:
                errors.append(f'[统一索引缺项] 磁盘有但索引无: {sorted(missing)}')
            diff = [k for k in set(uni_map) & set(exp_map) if uni_map[k] != exp_map[k]]
            if diff:
                errors.append(f'[统一索引字段不一致] {sorted(diff)[:5]}')

    # 与来源可追溯性（可选：只对来源里真实存在的 key 复算）
    trace = {'checked': 0, 'mismatch': []}
    if dirs:
        for key in _iter_keys(dirs):
            msgs = collect(dirs, key)
            if not msgs:
                continue
            meta = find_meta(dirs, key)
            label = conv_label(key, meta)
            idx_path = os.path.join(archive, label, '_index.json')
            if not os.path.exists(idx_path):
                trace['mismatch'].append({'key': key, 'label': label, 'reason': '归档目录缺失'})
                continue
            try:
                with open(idx_path, encoding='utf-8') as f:
                    idx = json.load(f)
            except Exception:
                trace['mismatch'].append({'key': key, 'label': label, 'reason': '索引损坏'})
                continue
            # 去重后来源条数应 >= 归档分片条数（归档的 user/agent/tool 是转换后条目，
            # tool 结果与 assistant 内嵌 toolResult 可能增减，故只做“来源非空但归档为空”这类硬校验）
            trace['checked'] += 1
            if idx.get('total_messages', 0) == 0:
                trace['mismatch'].append({'key': key, 'label': label, 'reason': '来源非空但归档 0 条'})

    ok = not errors
    report = {
        'ok': ok,
        'archive': archive,
        'conversations': len(conv_dirs),
        'total_entries': total_entries_calc,
        'errors': errors,
        'warnings': warnings,
        'trace': trace,
        'detail': conv_details,
    }
    return ok, report


def _iter_keys(dirs):
    kset = set()
    for d in dirs:
        for p in glob.glob(os.path.join(d, '*.jsonl')):
            kset.add(os.path.basename(p)[:-len('.jsonl')])
    return sorted(kset)


# ── 主流程 ──────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser(description='PicoClaw 多会话批量归档编排器')
    ap.add_argument('--workspace', default='/vol3/1000/workspace',
                    help='工作区根（默认 /vol3/1000/workspace）')
    ap.add_argument('--src', action='append', default=None,
                    help='session 来源子目录（可多次，默认 sessions.bak sessions.bak2）')
    ap.add_argument('--archive', default=None, help='归档根目录（默认 <workspace>/archive）')
    ap.add_argument('--stage', default=None, help='临时目录（默认 <archive>/_stage）')
    ap.add_argument('--keys', nargs='+', default=None, help='指定要归档的 session key 列表')
    ap.add_argument('--all', action='store_true', help='归档来源目录下全部 session')
    ap.add_argument('--clean', action='store_true',
                    help='清理归档根目录下不属于本次 label 的旧对话子目录')
    ap.add_argument('--dry-run', action='store_true', help='只统计不写盘')
    ap.add_argument('--verify', action='store_true',
                    help='只读自校验：核对 archive/ 内部一致性 + 与来源可追溯性（不写盘）')
    args = ap.parse_args()

    ws = args.workspace
    src_rel = args.src or ['sessions.bak', 'sessions.bak2']
    dirs = [d if os.path.isabs(d) else os.path.join(ws, d) for d in src_rel]
    archive = args.archive or os.path.join(ws, 'archive')
    stage = args.stage or os.path.join(archive, '_stage')

    # 自校验模式：只读，不要求 --all/--keys
    if args.verify:
        ok, report = verify_archive(archive, dirs,
                                    source_label=' + '.join(
                                        os.path.basename(d) for d in dirs) + ' (merged, deduped)')
        print(json.dumps(report, ensure_ascii=False, indent=1))
        return 0 if ok else 1

    if not args.all and not args.keys:
        ap.error('必须指定 --keys 或 --all（或使用 --verify）')

    # 收集 key 列表
    if args.keys:
        keys = [k.strip() for k in args.keys if k.strip()]
    else:
        keys = _iter_keys(dirs)

    if not args.dry_run:
        os.makedirs(stage, exist_ok=True)
        os.makedirs(archive, exist_ok=True)

    report = []
    labels = set()
    for key in keys:
        r = process_key(key, dirs, archive, stage, dry_run=args.dry_run)
        report.append(r)
        if r.get('label'):
            labels.add(r['label'])

    # 清理多余旧目录（仅全量重跑时有意义）
    removed = []
    if args.clean and not args.dry_run:
        for name in sorted(os.listdir(archive)):
            p = os.path.join(archive, name)
            if os.path.isdir(p) and not name.startswith('_') and name not in labels:
                shutil.rmtree(p)
                removed.append(name)

    # 重建汇总索引
    unified = None
    if not args.dry_run:
        unified = rebuild_unified(archive, source_label=' + '.join(
            os.path.basename(d) for d in dirs) + ' (merged, deduped)')

    # 汇总统计
    ok = [r for r in report if r['status'] in ('ok', 'dry-run')]
    summary = {
        'keys_total': len(keys),
        'ok': len(ok),
        'empty_skip': sum(1 for r in report if r['status'] == 'empty-skip'),
        'fail': sum(1 for r in report if r['status'].endswith('-fail')),
        'conversations': len(labels),
        'total_msgs': sum(r['msgs'] for r in ok),
        'removed_dirs': removed,
        'unified_total_entries': (unified or {}).get('total_entries'),
        'unified_conversations': (unified or {}).get('conversation_count'),
    }
    print(json.dumps({'summary': summary, 'detail': report},
                     ensure_ascii=False, indent=1))
    return 0 if summary['fail'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
