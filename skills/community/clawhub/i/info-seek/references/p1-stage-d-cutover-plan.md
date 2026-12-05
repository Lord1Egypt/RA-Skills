# P1#4 阶段D 切换预案（切 auto 默认 → v2.7.0）

> 性质：**预案文档，本次不切换**（版本维持 2.6.X）。切换须真实快通道复现一次后执行。
> 依据：ROADMAP P1#4 + 阶段C报告 `/sandbox/workspace/stage_c_ab/STAGE_C_REPORT.md` §7（FAST 对拍）

## 1. 目标

把 `scripts/infoseek_pipeline.py:_cn_subq_mode()` 的**空值默认**从 `always`（旧全扇出）切到 `auto`（高质量通道→阶梯，慢通道/内置→保守旧路径），对外 bump **v2.7.0（MINOR）**。

## 2. 前置证据（已具备）

- 阶段 B 阶梯状态机（Stage0/1/2，mod-v1.5.2）已固化。
- 阶段 C real/sim/synth 对拍：召回 0 劣化、调用 −34%、P95 −0.06s。
- 选项③ FAST 模拟通道：理想形态延迟 −50%（P95 −0.39s）、调用 −37%、召回不劣化、零晋升；降级补偿晋升 11/12 有效、调用 +11%。
- **缺**：生产真实快通道复现一次（FAST 为沙箱模拟）。

## 3. 切换变更清单（执行时）

| 层 | 改动 |
|----|------|
| 代码 | `_cn_subq_mode()` L1034-1035：`v=='' → return 'auto'`（保留 off/always/stage/非法回退语义不变） |
| 版本 | `SKILL_VERSION` 2.6.x → **2.7.0** + SKILL.md/manifest/package/core.__version__/RELEASE_NOTES/CHANGELOG/ROADMAP/dist 联动 |
| 文档 | CHANGELOG 记「默认切 auto」+ 回退开关；SKILL.md CN_SUBQ 四态说明默认值更新 |
| D-6 | 套件数/版本白名单联动 |

## 4. 回退开关（必须验证）

- `INFOSEEK_CN_SUBQ=always`：强制全扇出（旧行为），覆盖 auto 默认。
- `INFOSEEK_CN_SUBQ=off`：仅整句。
- 回归验证：`test_dispatch_stage_a.py`（四态解析）+ `test_dispatch_stage_b.py`（阶梯）+ L3 回退端到端。

## 5. 切换步骤

1. 真实快通道（每源亚秒）跑一次 FAST 理想形态对拍，达标尺 D「延迟降 + 召回不劣化」。
2. 改默认 `always→auto`，bump v2.7.0。
3. 全量回归 0 FAIL + D-6 绿 + 回退开关单测。
4. 灰度：保留 `CN_SUBQ=always` 一键回退，观察期无退化后再固定。

## 6. 风险

- 生产慢源为主时 auto 回旧路径，收益不显（但无退化）。
- 阶梯晋升预算/门控在真实高并发下的表现需观察（阶段 B 已有调用预算 + <1.2s 不晋升约束）。
