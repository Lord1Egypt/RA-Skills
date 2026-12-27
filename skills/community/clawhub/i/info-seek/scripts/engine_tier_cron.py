#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine_tier_cron.py — 引擎分级定期复核入口（M3 · mod-v1.2.0）

一个调度器、两段复核：
  ① 分级复核：cold/retired 引擎（hot/warm/cold/retired 状态机）
  ② 发现复核（并入）：M4 候选池 validated/active 候选「试调 1 次 + 质量分」
     默认开启并自动生成探针（http_api→可达探测；mcp_tool→profile 试调）；
     `--no-discovery` 关闭；`--no-probe` 回退旧 skip 语义；
     `--probe-timeout`（默认 5s）、`--max-items`（默认 20）；
     `--auto-reject-fails N` 连续失败自动 reject（默认 0=不自动）

cron 友好：只复核 cold/retired 且超过 TTL 的引擎，pin 跳过；复活路径 retired→cold→warm。
默认走 engine_router 的免费引擎 HTTP 探测（无探测配置视为通过）。

用法：
    python scripts/engine_tier_cron.py                     # 默认 TTL 86400
    python scripts/engine_tier_cron.py --if-due 3600       # 每小时档
    python scripts/engine_tier_cron.py --dry-run           # 只列出到期目标

crontab 示例：
    0 4 * * * cd /path/to/infoseek && python scripts/engine_tier_cron.py --if-due 86400 >> /tmp/tier_cron.log 2>&1
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import engine_tiering as et  # noqa: E402


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if_due = et.REVIEW_TTL
    if '--if-due' in args:
        i = args.index('--if-due')
        try:
            if_due = int(args[i + 1])
        except (IndexError, ValueError):
            print('[tier-cron] --if-due 需要整数秒', file=sys.stderr)
            return 2
    dry = '--dry-run' in args
    with_discovery = '--no-discovery' not in args
    no_probe = '--no-probe' in args
    auto_reject = 0
    if '--auto-reject-fails' in args:
        i = args.index('--auto-reject-fails')
        try:
            auto_reject = int(args[i + 1])
        except (IndexError, ValueError):
            auto_reject = 0
    probe_timeout = 5.0
    if '--probe-timeout' in args:
        i = args.index('--probe-timeout')
        try:
            probe_timeout = float(args[i + 1])
        except (IndexError, ValueError):
            probe_timeout = 5.0
    max_items = 20
    if '--max-items' in args:
        i = args.index('--max-items')
        try:
            max_items = int(args[i + 1])
        except (IndexError, ValueError):
            max_items = 20
    res = et.recheck_all(if_due=if_due, source='cron', dry_run=dry)
    out = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'if_due': if_due,
           'dry_run': dry, 'result': res}
    if with_discovery:   # M4 发现候选并入同一复核节奏
        try:
            import engine_discovery as ed
            probes = None
            if not no_probe and not dry:
                probes = ed.build_default_probes(timeout=probe_timeout)
            out['discovery'] = ed.recheck_candidates(
                probe_fns=probes, if_due=if_due, dry_run=dry,
                auto_reject_fails=auto_reject, max_items=max_items,
                source='tier_cron')
            out['discovery']['probes'] = len(probes or {})
        except Exception as e:
            out['discovery'] = {'error': str(e)}
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
