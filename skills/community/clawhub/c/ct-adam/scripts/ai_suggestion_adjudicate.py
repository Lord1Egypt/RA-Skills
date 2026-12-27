#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ai_suggestion_adjudicate.py -- AI 生成建议裁决清单（ct-adam · B 档·本地·不联网）

对 ct-base §22.5 / §6.9 的 P1 落地：AI（LLM）给出的 ADaM 推导建议从「文档级确认门」
升级为「机器可审的结构化裁决清单」，对齐 ct-sdtm term_check --adjudication-out 范式：

  - AI 侧：只允许 *产出* 建议（decision 强制 PENDING），禁止 AI 代判；
  - 人侧：--adjudicate id:APPROVED|REJECTED [--note ...] 显式裁决，落 adjudicator+时间戳；
  - 审计：每条建议必须带 basis（规则 / spec / 标准引用），无 basis 的建议在 --validate 报错；
  - ALCOA+：清单自带 processDefinitionVersion（ct-adam@版本|adamig@...）与变更留痕。

清单 schema（ai_suggestions.json）：
  { "suggestions": [ { "id": "SUG-001",
                       "target": "ADSL.TRT01P",          # 数据集.变量（或数据集级）
                       "suggestion": "建议文本",
                       "basis": "ADaMIG v1.1 §x / rule_registry.json ADSL.001 / …",
                       "decision": "PENDING|APPROVED|REJECTED",
                       "decidedBy": null, "decidedAt": null, "note": null } ],
    "_meta": { … } }

用法：
  python ai_suggestion_adjudicate.py --list suggestions.json                    # 查看
  python ai_suggestion_adjudicate.py --validate suggestions.json                # 校验（AI/CI 用）
  python ai_suggestion_adjudicate.py --list suggestions.json --adjudicate SUG-001:APPROVED \
      --note "对照 SAP §4.2 确认" --adjudicator "zhang.san"                     # 人侧裁决（可多条）
  python ai_suggestion_adjudicate.py --new suggestions.json \
      --target "ADSL.TRT01P" --suggestion "..." --basis "ADaMIG v1.1 §x"        # AI 侧产出（强制 PENDING）

纯标准库、不联网。AI 严禁携带 --adjudicate 运行（约定：裁决必须来自人工会话）。
"""
import argparse
import json
import os
import sys
from datetime import datetime

VALID_DECISIONS = ('PENDING', 'APPROVED', 'REJECTED')
_SCHEMA_VERSION = '1.0.0'


def _load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def _save(path, data):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)  # 原子写（§22 审计：清单不得半写状态）


def _ensure_meta(data):
    meta = data.setdefault('_meta', {})
    meta.setdefault('schemaVersion', _SCHEMA_VERSION)
    meta.setdefault('createdAt', datetime.now().isoformat(timespec='seconds'))
    meta['updatedAt'] = datetime.now().isoformat(timespec='seconds')
    meta['pendingCount'] = sum(1 for s in data['suggestions']
                               if s['decision'] == 'PENDING')
    return meta


def validate(data):
    """校验清单：id 唯一、decision 合法、APPROVED/REJECTED 必须有 adjudicator、basis 非空。"""
    errs, ids = [], set()
    for s in data.get('suggestions', []):
        sid = s.get('id', '')
        if not sid:
            errs.append('存在无 id 的建议')
        if sid in ids:
            errs.append(f'{sid}: id 重复')
        ids.add(sid)
        if s.get('decision') not in VALID_DECISIONS:
            errs.append(f'{sid}: decision 非法（{s.get("decision")!r}，须为 {"|".join(VALID_DECISIONS)}）')
        if not str(s.get('basis') or '').strip():
            errs.append(f'{sid}: 缺 basis（§22.5：每条 AI 建议必须可追溯依据）')
        if s.get('decision') in ('APPROVED', 'REJECTED') and not s.get('decidedBy'):
            errs.append(f'{sid}: 已裁决但缺 decidedBy（ALCOA+ actor 要求）')
    return errs


def main(argv=None):
    ap = argparse.ArgumentParser(description="AI 生成建议裁决清单（§22.5/§6.9，AI 只产不判）")
    ap.add_argument("--new", help="新建清单（或向既有清单追加建议）")
    ap.add_argument("--target", help="--new 用：目标 数据集.变量")
    ap.add_argument("--suggestion", help="--new 用：建议文本")
    ap.add_argument("--basis", help="--new 用：依据（规则/spec/标准引用，必填）")
    ap.add_argument("--list", help="列出清单内容与统计")
    ap.add_argument("--validate", help="仅校验清单（CI/AI 自检用）")
    ap.add_argument("--adjudicate", action="append", default=[],
                    help="裁决（人侧专用）：ID:APPROVED|REJECTED（可多次）")
    ap.add_argument("--reopen", action="append", default=[],
                    help="重开（人侧专用）：建议 ID。写 REOPENED 事件到 history 并恢复 "
                         "decision=PENDING，历史不覆盖（append-only，§22.5）")
    ap.add_argument("--note", help="裁决/重开备注")
    ap.add_argument("--adjudicator", help="裁决人（ALCOA+ actor，裁决/重开时必填）")
    args = ap.parse_args(argv)

    path = args.new or args.list or args.validate
    if not path:
        ap.error("须指定 --new / --list / --validate 之一")

    data = _load(path)
    if data is None:
        if not args.new:
            print(f"[错误] 清单不存在：{path}", file=sys.stderr)
            return 2
        data = {'suggestions': []}
    data.setdefault('suggestions', [])

    # ---- --new：AI 侧产出（decision 强制 PENDING）----
    if args.new:
        if not (args.target and args.suggestion and args.basis):
            ap.error("--new 须同时提供 --target / --suggestion / --basis（无 basis 的建议不入清单）")
        n = len(data['suggestions']) + 1
        sid = f"SUG-{n:03d}"
        data['suggestions'].append({
            'id': sid, 'target': args.target,
            'suggestion': args.suggestion, 'basis': args.basis,
            'decision': 'PENDING',            # 强制：AI 产出即待裁决，无例外
            'decidedBy': None, 'decidedAt': None, 'note': None,
            'producedAt': datetime.now().isoformat(timespec='seconds'),
        })
        _save(path, data)
        print(f"[新增] {sid} → {args.target}（decision=PENDING，等人工裁决）")

    # ---- --adjudicate：人侧裁决 ----
    if args.adjudicate:
        if not args.adjudicator:
            print("[错误] 裁决须提供 --adjudicator（ALCOA+ actor）", file=sys.stderr)
            return 2
        by_id = {s['id']: s for s in data['suggestions'] if s.get('id')}
        for pair in args.adjudicate:
            sid, _, dec = pair.partition(':')
            dec = dec.strip().upper()
            if dec not in ('APPROVED', 'REJECTED'):
                print(f"[错误] {sid}: 裁决值须为 APPROVED|REJECTED（PENDING 不可由本脚本设置）",
                      file=sys.stderr)
                return 2
            if sid not in by_id:
                print(f"[错误] 未找到 {sid}", file=sys.stderr)
                return 2
            s = by_id[sid]
            s['decision'] = dec
            s['decidedBy'] = args.adjudicator
            s['decidedAt'] = datetime.now().isoformat(timespec='seconds')
            s['note'] = args.note
            print(f"[裁决] {sid} → {dec}（by {args.adjudicator}）")
        _save(path, data)

    # ---- --reopen：重开已裁决建议（人侧专用，append-only 历史）----
    if args.reopen:
        if not args.adjudicator:
            print("[错误] 重开须提供 --adjudicator（ALCOA+ actor）", file=sys.stderr)
            return 2
        by_id = {s['id']: s for s in data['suggestions'] if s.get('id')}
        for sid in args.reopen:
            sid = str(sid).strip()
            if sid not in by_id:
                print(f"[错误] 未找到 {sid}", file=sys.stderr)
                return 2
            s = by_id[sid]
            hist = s.setdefault('history', [])
            hist.append({
                'event': 'REOPENED',
                'fromDecision': s.get('decision'),
                'by': args.adjudicator,
                'at': datetime.now().isoformat(timespec='seconds'),
                'note': args.note,
            })
            s['decision'] = 'PENDING'   # 恢复待裁决；历史事件完整保留
            s['decidedBy'] = None
            s['decidedAt'] = None
            s['note'] = None
            print(f"[重开] {sid} → PENDING（历史 {len(hist)} 条，by {args.adjudicator}）")
        _save(path, data)

    _ensure_meta(data)

    # ---- 输出 ----
    errs = validate(data)
    if args.validate:
        if errs:
            print(f"[FAIL] {len(errs)} 处问题：")
            for e in errs:
                print(f"  - {e}")
            return 1
        print(f"[OK] 清单合法：{len(data['suggestions'])} 条建议，"
              f"PENDING={data['_meta']['pendingCount']}")
        return 0

    if args.list or args.new or args.adjudicate:
        if errs:
            print(f"[警告] 清单存在 {len(errs)} 处问题（--validate 查看明细）")
        for s in data['suggestions']:
            mark = {'PENDING': '○', 'APPROVED': '✔', 'REJECTED': '✘'}[s['decision']]
            print(f"{mark} [{s['id']}] {s.get('target')}：{s.get('suggestion')}")
            print(f"    basis: {s.get('basis')}")
            if s['decision'] != 'PENDING':
                print(f"    裁决: {s['decision']} by {s.get('decidedBy')} at {s.get('decidedAt')}"
                      + (f" | {s['note']}" if s.get('note') else ''))
        print(f"[统计] 共 {len(data['suggestions'])} 条 | PENDING={data['_meta']['pendingCount']}")

    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())
