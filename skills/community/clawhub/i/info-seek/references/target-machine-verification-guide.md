# 目标机验证手册（Target-Machine Verification Guide）

> 用途：P1#1-4 + HF-P1 真实样本校准 + Phase-A~D 等**沙箱不可替代**项的目标机执行清单。
> 配套台账：`references/p1-acceptance-ledger.md`（执行后回填）。阶段D 细则：`references/p1-stage-d-cutover-plan.md`。
> 原则：真实凭证不落盘/不入库/不回显；隔离 venv；每项执行后回填台账并引用产物。

---

## 0. 前置准备

| 项 | 要求 |
|----|------|
| OS | Linux / macOS（Windows-Git-Bash 已验）；沙箱仅验 Linux 侧 |
| Python | 3.10+ |
| 安装 | `bash install.sh --venv --target <dir>`（隔离 venv） |
| 真实凭证 | 按需 `export` 到环境变量（不写文件、不进 git） |
| 真实样本 | OSINT/身份归因标定用（隔离 venv + 显式 consent） |

---

## P1#1 — L3 登录源真实凭证冒烟

**命令**
```bash
export INFOSEEK_KEY_<SOURCE>=<real-key>   # 目标机注入，勿落盘
python3 scripts/p1_l3_smoke.py --url https://<login-source>/page \
        --expect-level 3 --min-chars 100 --out smoke.json
```

**验收**：退出码 0；`smoke.json.ok==true`；`extraction_level==3`；`chars>=100`；摘要在 200 字内（脱敏，不含 key）。
**回填**：台账 P1#1 行（附 smoke.json 路径，不贴凭证）。

---

## P1#2 — OSINT 真实样本误报基线校准

**前置**：隔离 venv 装 `sherlock-project` / `maigret`；准备真实样本集（隔离、合规）。
**步骤**
1. 对真实样本跑双源身份归因，统计 **CN / IN / 全局** 分区 FPR。
2. 标定 5 类参数：`cross_source_boost` / `single_source_weak_rank` / `single_source_weak_conf` / `platform_alias` / `high_false_positive`。
3. 写回 `references/osint-thresholds.json`（保留 `_meta`，改 `calibration_status: calibrated`）。
**验收**：`tests/test_identity_aggregator_v210.py` 不劣化；FPR 达标（建议 ≤2%，参考 HF-P1）。
**回填**：台账 P1#2 行 + osint-thresholds.json `_meta`。

---

## P1#3 — 跨平台安装实证

| 平台 | 命令 | 状态 |
|------|------|------|
| Linux | `bash install.sh --venv --target /tmp/i` | ✅ 沙箱已验（Debian13/Py3.12.13，EXIT=0） |
| macOS | `bash install.sh --venv --target ~/.workbuddy/skills/infoseek` | ⏳ 待目标机 |

**验收**：安装成功 + `python tests/run_tests.py` → 0 FAIL。
**回填**：台账 P1#3 行（记 OS/依赖版本）。

---

## P1#4 — 阶段D 切 auto 默认（→ v2.7.0）

**前置**：真实快通道（每源亚秒）复现一次 FAST 理想形态（延迟降 + 召回不劣化）。
**步骤**（详见 `p1-stage-d-cutover-plan.md`）：
1. 真实快通道对拍达标尺 D；
2. `_cn_subq_mode()` 空值默认 `always→auto`；bump **v2.7.0（MINOR）** + 文档/dist 联动；
3. 全量回归 0 FAIL + `CN_SUBQ=always` 回退验证。
**回填**：台账 P1#4 行 + ROADMAP P1#4 销账。

---

## HF-P1 — 人因指纹真实样本校准

**命令**
```bash
python3 scripts/hf_sample_kit.py --calibrate     # FPR≤2% 搜 D 权重
python3 scripts/train_l1_thresholds.py --demo    # 合成 FPR 基线
```
**验收**：融合权重最终值 + CN/IN/全局 FPR 落定；真实样本替换半合成。
**回填**：台账。

---

## Phase-A~D（P1 执行 phase 映射）

| Phase | 对应 | 命令入口 |
|-------|------|---------|
| A 凭证冒烟 | = P1#1 | `p1_l3_smoke.py` |
| B OSINT 标定 | = P1#2 | 真实样本 + `osint-thresholds.json` |
| C 跨平台 | = P1#3 | `install.sh --venv` |
| D 真机性能复拍 | 3000 源端到端 profile | `python3 scripts/perf_baseline_v101.py --scale 3000 --profile` → 入 `references/real-env-evidence-log.md` |

**解冻条件**：A/B/C/D 四绿。
**验收总闸**：`cd /root/.skills/infoseek && python tests/run_tests.py` → 0 FAIL / 0 TIMEOUT。

---

## 异常与回退

- **凭证泄露防护**：脚本不打印正文凭证、不写 args 到磁盘；`smoke.json` 仅摘要。
- **阈值回退**：删除 `references/osint-thresholds.json` 即回硬编码默认（零回归）。
- **阶段D 回退**：`INFOSEEK_CN_SUBQ=always` 一键回旧全扇出。
- **跨平台失败**：保留安装日志，`--no-deps` 仅复制排除依赖问题。
