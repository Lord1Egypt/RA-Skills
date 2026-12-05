# RedCheck（红检）— 外部正确性门 + 判官栈 + 污染审计（open-core）

把"被外部验证的自改进闭环"本身产品化。这不是又一个 agent，而是**验证 agent 的判官**。

## 三个组件

| 文件 | 职责 |
|---|---|
| `verifier.py` | 确定性验证器。exact comparison only，无浮点、无 LLM judge。answer 类做全串精确匹配；code 类在子进程跑 `solve(input)` 比对。fail-closed：任何验证器意外=FAIL。产出机器可读 findings（verdict + evidence: ref vs got）。**隔离模型（已披露）：** 不可信的提交代码在子进程里跑，带 (1) 剥离密钥的最小环境——不继承宿主 API key/token/shell rc 状态，(2) 一次性工作目录——相对文件访问落在隔离的临时树，(3) 20 秒 wall 超时。OS 级 job-object 工作集内存上限已在目标宿主探测，此 VM 下不可用（CreateJobObject/SetInformationJobObject 返回 ERROR_INVALID_PARAMETER），故隔离是环境+文件系统+时间维度，而非硬内存沙箱。这是验证器不是沙箱：它比对输出，隔离防的是宿主的意外暴露（凭证/文件），即声明的威胁模型。 |
| `tasks.py` | 锁定协议任务注册表。Pool A = 经典算法族（已知在训练/记忆文本里，in-pool 参照）；Pool B = 奇异族（必须经 contamination_audit 验证 stem+实例输入不在工作区才入池）。新 seed 让每个实例唯一。参考解只活在这里（验证侧），执行侧只拿 spec+输入。 |
| `contamination_audit.py` | 精确子串污染审计。R40 自污染教训：memory/ 是模型暴露面，修复记录会泄漏 needle。审计 stem 关键词+渲染实例是否逐字出现在工作区。**覆盖是一等公民（已披露）：** 因大小/深度/扩展名限制被跳过的文件全部被报告，不静默丢弃——`coverage_report()` 列出每个跳过文件及原因，`coverage_gap_in_exposure()` 标出落在模型暴露面（memory/ docs/ skills/ AGENTS.md SOUL.md）上的跳过。带此类缺口的 clean 是 clean-WITH-CAVEAT，发布门禁遇暴露面缺口直接阻发，审计不再覆盖不全却报干净。 |
| `semantic_audit.py` | 概念级污染审计（语义分析步骤）。嵌入任务 spec，在工作区认知文本上按重叠窗口扫描，余弦相似度 ≥ 0.60 判概念泄漏（阈值来自实测分离度：同族改写 0.839 vs 跨族 ≤0.318）。**网络依赖：** 需要本地 embeddings 端点（默认 `http://127.0.0.1:19432/v1/embeddings`）；端点不可达时返回 `clean=None`，调用方回退到精确子串审计，不硬失败。 |
| `tests/test_external_gate_mutation.py` | 变异测试 CI 门禁：每个注册 code 家族 12 个合理但错误的算法，断言门拒绝每一个（负向验证）。R37 规则：code 家族数 == 变异覆盖数。 |

## 为什么这是护城河

市面 99% 的"智能体商业"没有外部正确性门。这套东西：
- **verdict 是机器可读的**（cloudflare-style findings），可直接进 CI/计费/保险承保输入
- **ratchet 信号不被污染**（Pool B 污染审计隔离，POOL_VERSION 钉住）
- **先验审计是分布级**（200 seeds × 6 族，不是单 seed）
- **负向验证**：坏生成器必须被门抓住，否则门自身未被证明

## 用法

```python
import tasks, verifier
task = tasks.render(seed=20261129, family="B4_coin_change")
ok, evidence = verifier.verify(task, model_output)
```

## 付费层与获取

- open-core：验证器+任务池开源（引流+信任），**ratchet 基线/判官栈调参/污染审计策略**是付费层。
- 获取：联系 `mcnlzg@gmail.com`（回复含定价与交付回执约定）。结算轨：x402（USDC on Base，按次）/ PayPal Orders v2 / Stripe MPP（Tempo）——以实际开通状态为准。
- 销售一页纸：随联系提供（单位经济、验证证据、交付 SLA）。
- 权重冻结铁律：本 harness 只验证，不改模型权重。
- fail-closed 语义：全端点失败→显式 FAIL-CLOSED，不静默空 findings。
