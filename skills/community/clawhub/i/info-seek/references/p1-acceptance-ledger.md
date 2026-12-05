# P1 验收台账（Acceptance Ledger）

> 用途：记录 P1 四项「真实环境」验收结果。沙箱只能填准备物结果，真实项待目标机。
> 更新：2026-12-01

| 项 | 环境 | 命令 / 入口 | 结果 | 日期 |
|----|------|------------|------|------|
| P1#1 L3 登录源凭证冒烟 | 目标机（真实 key） | `python3 scripts/p1_l3_smoke.py --url <login-src> --expect-level 3 --min-chars 100 --out smoke.json` | ⏳ 待真机（沙箱 mock 自测 PASS） | - |
| P1#2 OSINT 阈值标定 | 目标机（隔离 venv + 真实样本） | 真实样本跑 sherlock/maigret → 标定 `references/osint-thresholds.json` | ⏳ 待真实样本（框架已就绪，默认值=现状） | - |
| P1#3 跨平台安装 | Linux（沙箱）/ macOS（目标机） | `bash install.sh --venv --target <dir>` | Linux: ✅ 通过（EXIT=0）；macOS ⏳ 待目标机 | 2026-12-01 |
| P1#4 真机性能复拍 | 目标机（真实网络出口） | `python3 scripts/perf_baseline_v101.py --scale 3000 --profile` | ⏳ 待真机（脚本/预案已就绪） | - |

## P1#3 Linux 侧记录

- 环境：Debian GNU/Linux 13 (trixie) x86_64，Python 3.12.13
- 命令：`bash install.sh --venv --target /tmp/infoseek_install_test`
- 结果：✅ **EXIT=0**——venv 创建成功、依赖装齐（jieba/pypinyin/PyYAML/jinja2/openai/anthropic 等）、结构校验通过、语法校验通过；安装产物可加载 `SKILL_VERSION=2.6.1`

## 备注

- 沙箱准备物（P1#1 脚本 / P1#2 配置+守护 / P1#4 预案）已随 v2.6.2 交付，零回归。
- 真实项须在目标机闭环后回填本台账，并引用对应产物（smoke.json / osint-thresholds.json / 安装日志）。
