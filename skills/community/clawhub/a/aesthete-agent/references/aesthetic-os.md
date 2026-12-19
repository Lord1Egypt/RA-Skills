# aesthetic-os.md — 一条命令的总裁决

> 何时读我:交付前最后一关,或 CI/MCP 需要机器可读裁决时。
> 最短路径:3 秒表 → JSON schema → CI/MCP → 出处。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- 命令:`python scripts/aesthetic_os.py page.html [--palette …] [--json]` → **0-100 分 + PASS/WARN/FAIL + 修复计划**。
- 维度权重:**a11y 20 / color 20 / type 15 / layout 15 / motion 10 / perf 10 / platform 5 / i18n 5**;维度内 P0 −20、P1 −8、P2 −3。
- 裁决:FAIL=P0 或 P1;WARN=仅 P2;PASS=零发现。退出码仅 FAIL=1。
- **审美参考仍是 `docs/demo/showcase.html`**,OS 只做机械裁决;五镜截图自审仍要跑。

## JSON schema(aesthetic-os/1)

```json
{
 "schema": "aesthetic-os/1", "file": "/abs/page.html",
 "verdict": "FAIL|WARN|PASS", "score": 0-100,
 "severity": {"P0": 0, "P1": 1, "P2": 3},
 "dimensions": {"a11y": {"score": 92, "P0": 0, "P1": 1, "P2": 0}, "color": {"score": 100}},
 "findings": [{"sev": "P1", "dim": "a11y", "msg": "…"}],
 "fix_plan": [{"sev": "P1", "dim": "a11y", "fix": "…"}]
}
```

## CI / MCP

- CI:`python scripts/aesthetic_os.py page.html --json > verdict.json`;FAIL 时 rc=1 直接断流水线。
- MCP:工具 `aesthetic_verdict`(args `path`,`palette?`)返回同一 JSON;宿主可先读 `verdict` 再决定是否改稿。

## 出处

本引擎 0.40-0.49 各闸(动效/平台/无障碍/令牌/排印/色彩/布局/性能/MCP/i18n);MCP 2025-11-25;WCAG 2.2;DTCG 2025.10;clreq 2026-11-04(草案)。
