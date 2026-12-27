# AI 全栈开发：难点、方法与协作规范（2026）

> 目的：让 AI 在真实项目里**快、准、可验证**，并让不懂全栈的用户也能拿到完整设计。
> 结论来自 2025–2026 的公开研究和工程实践汇总；数字为二手引用，用来看趋势，不要当精确指标。

## 一、结论先行

1. **瓶颈已从"生成"转向"验证"**。AI 写代码足够快，但评审、测试、回归成为新瓶颈；吞吐上升往往伴随稳定性下降。
2. **歧义会被放大**。需求里每个没定义清楚的词，都是把决策交给概率分布；先写规格比事后返工便宜。
3. **AI 的默认输出是"演示能跑"**，不是"生产能活"：异常、并发、权限、空状态、失败重试是主要缺口。
4. **安全没有随模型变强而自动变好**。安全通过率长期在 55% 左右，必须用确定性检查兜底。
5. **信任来自可验证性**。用户不是因为 AI 说得自信而信任，而是因为能核对：改了哪里、为什么、怎么验证、还有什么不确定。
6. **需要人拍板时先评估再推荐**。空手追问或一次抛一堆选项会造成选择过载；先给“推荐方案 + 一版基线 + 备选与代价”，只问真正阻塞的 1–3 项。

## 二、2026 证据快照

| 发现 | 数字 | 来源 | 对我们的含义 |
|---|---|---|---|
| AI 代码占比高但信任低 | 42% 提交代码有 AI 参与；96% 不完全信任；38% 认为评审 AI 代码更费劲 | Sonar 2026 调查（二手汇总） | 必须把"可评审"当交付标准 |
| "几乎对但不对"是最大痛点 | 66% 开发者选择此项 | Stack Overflow 2025 | 细节与边界比主流程更值钱 |
| 信任是条件式的 | 48% "能轻松验证就信"；仅 6.8% 信任重要决策 | Stack Overflow 2026 | 汇报要给证据，不是给结论 |
| 缺陷率更高 | 1.7x 问题；逻辑 1.75x；XSS 最高 2.74x；性能问题约 8x | CodeRabbit 2025/12（470 个 PR） | 安全/性能检查要进流程 |
| 安全通过率停滞 | 约 55%；推理模型 70–72% | Veracode Spring 2026 | 不能靠"模型更强"解决 |
| 重复代码与返工 | 代码重复最高 8x，churn 上升 | GitClear 2.11 亿行分析 | 先找现有抽象，禁止自造平行实现 |
| 上下文不是越多越好 | 18 个模型都随输入变长而退化；中间信息最易丢失 | Chroma "Context Rot" 2025 | 小上下文 + 按需检索 |
| AGENTS.md 不是越长越好 | 未提升成功率，成本 +20% | ETH Zurich, ICLR 2026 | 规则要短、可执行、可验证 |
| 评审成为瓶颈 | 合并 PR +98%，评审时长 +91% | Faros AI（1,255 团队） | 控制改动面，提供评审摘要 |
| 稳定性风险 | AI 采用度与吞吐正相关、与稳定性负相关 | DORA 2025 | 验证门禁必须自动化 |

## 三、失败模式地图

| 失败模式 | 典型表现 | 根因 | 对策（本 skill 的落点） |
|---|---|---|---|
| 需求歧义 | 做完才发现"不是这个意思" | 没有可验证的验收标准 | 设计说明 + `design-check`；验收标准 ≥3 条 |
| 范围蔓延 | 改 A 顺手改 B、C | 没有非目标与变更边界 | 非目标章节；风险分级；一次只做一件事 |
| Happy-path 偏置 | 演示正常，线上一堆 500 | 没写空/失败/并发 | 边界与异常章节；负向测试 |
| 安全缺口 | 硬编码密钥、越权、XSS | 生成时优先"能跑" | `security-check` + 权限矩阵 + 资源级校验 |
| 架构漂移 | 同功能多套写法、重复代码 | 没读现有抽象 | 先读仓库约定；复用优先；架构一致性检查 |
| 验证不足 | "应该可以"就交付 | 没有证据链 | 验证驱动；doctor/smoke/test 门禁 |
| 上下文污染 | 长会话后开始忘事、改错文件 | 上下文腐烂 | 小上下文、任务笔记、子代理探索、阶段清理 |
| 过度生成 | 一次改 20 个文件，评审崩溃 | 任务太大 | 拆任务；单 PR < 400 行；分阶段交付 |

## 四、推荐工作流（按任务大小裁剪）

```text
澄清 → 设计说明 → 任务拆分 → 实现 → 验证 → 交付说明
  ↑         ↑            ↑          ↑        ↑
 问题清单  可评审文档    小步提交    证据     风险与后续
```

1. **澄清**：最多 3 个关键问题；小需求直接给推荐方案，不搞问卷。
2. **设计说明**：中高风险任务先写 `docs/design/<feature>.md`（用 `references/design-brief.md`），跑 `design-check`。
3. **任务拆分**：每步可独立验证；先契约（类型/接口/表结构）后实现。
4. **实现**：小步提交；每步跑对应检查；不擅自扩大范围。
5. **验证**：构建 → 单测/集成 → 启动服务 → 冒烟 → 安全/性能；留下命令输出。
6. **交付说明**：改了什么、为什么、怎么验证、风险、下一步。

**什么时候不需要完整 SDD**：改文案、单文件小修、明确的一行 bug。用一句话说明影响范围即可，避免流程税。

## 五、给非技术用户的需求挖掘

不要问"你要什么功能"，要问"现在怎么过、哪里最痛、什么算成功"。

### 必问的 12 个问题（按需挑 5–8 个）

1. 现在这件事怎么做的？最费时间/最容易出错的是哪一步？
2. 谁会用它？他们的角色和目标分别是什么？
3. 一次完整使用，从开始到结束会经过哪些步骤？
4. 什么情况算"做成了"？能量化吗（时间、数量、比例）？
5. 哪些**必须做**？哪些**可以以后做**？哪些**明确不做**？
6. 哪些情况会让你觉得"这个项目失败了"？（负向需求）
7. 数据和谁共享？有没有权限/合规要求？
8. 要和哪些现有系统对接（支付、短信、ERP、微信）？
9. 预估多少人用、多少数据量？峰值大概多少？
10. 出问题时能接受什么程度的降级/重试/人工兜底？
11. 上线时间、预算、验收人是谁？
12. 我现在的假设是 X、Y、Z，哪些不对？

### 把回答变成可执行的句子

- 用户故事：作为「角色」，我想「动作」，以便「价值」。
- 验收标准：Given「前提」，When「动作」，Then「可观察结果」。
- 边界：空数据、失败、超时、重复提交、越权、超量。
- 非目标：本期不做的功能/角色/端/地区。

## 六、决策协议：先评估，再给最优建议

- 选择过载会让人放弃或被动接受；AI 生成选项几乎零成本，但把决策负担甩给用户。
- 固定动作：先评估 → 给推荐（排在第一）→ 做出一版基线 → 列最多 2 个备选与改动成本 → 只问 ≤3 个带默认答案的关键项。
- 用户说“都可以/随便”时，直接按推荐推进，不再追问。
- 只有 commit/push/PR、生产操作、删除数据、花钱、合规相关必须暂停等确认。
- 关键决策写 ADR：背景 → 驱动 → 备选 → 决策 → 后果(+/-/~) → 验证方式 → 重评触发。

模板与话术见 `references/decision-playbook.md`。

## 七、设计完整性的最低标准

一份能直接开工的设计至少包含：

- 背景与问题（带数字）
- 目标（可衡量）与非目标（明确不做）
- 用户/角色与权限矩阵
- 主流程 + 异常流程
- 验收标准（≥3 条可测试）
- 数据模型（实体、关键字段、约束）
- 接口契约（方法、路径、入参、返回、错误码）
- 边界与异常（空/失败/并发/越权）
- 非功能要求（性能、安全、可用性）
- 成功指标、发布与回滚、风险与未决问题

模板与示例：`references/design-brief.md`；检查：`node scripts/design-check.mjs <file>`。

## 八、上下文工程（决定长任务成败）

- **保持小上下文**：只加载当前任务需要的文件；大范围探索交给子代理，回传摘要。
- **AGENTS.md 要短**：只写"必须遵守且能验证"的规则（命令、禁区、风格），不要写成长文档。
- **任务笔记**：把目标、约束、决策、待办写到 `.fda/notes.md` 或设计文档，跨会话可恢复。
- **阶段清理**：一个任务结束就换会话；同一问题纠正两次以上，重开并带上摘要。
- **按需检索**：先 grep/结构定位，再读文件；不要一次把仓库塞进来。
- **子代理适合广度**：搜索、评审、日志分析；紧耦合的连续修改不要拆。

## 九、沟通协议（让用户觉得专业可信）

每次阶段汇报用固定结构，短而具体：

```text
1. 我改了什么（文件/行为，附路径）
2. 为什么这样做（约束、权衡、放弃了什么）
3. 怎么验证的（命令、输出、测试结果）
4. 还有什么不确定/风险（以及建议的下一步）
5. 需要你确认的 1 件事（如果有）
```

要求：

- **引用位置**：说"在 `src/auth.ts:42` 校验了资源归属"，而不是"处理了权限"。
- **讲不变量**：哪些条件永远成立（金额用整数分、幂等键唯一、软删不参与唯一索引）。
- **主动说不知道**：不确定的第三方行为、未验证的假设，明确标出来。
- **给权衡**：至少说一个被放弃的方案和原因。
- **不堆术语**：面向非技术用户时，用"会发生什么"代替"用了什么模式"。
- **不夸大**：没跑过就不说"已验证"；没测过的边界就说"未覆盖"。

## 十、指标与门禁

建议跟踪（不必一次全上）：

- 首次验收通过率（目标 > 80%）
- 返工率 / 回归缺陷数
- 评审时长与改动面（单次 < 400 行）
- 高危安全问题数（目标 0）
- 构建/测试/冒烟通过率（CI 必须绿）

落地到本 skill：

```bash
node scripts/design-check.mjs docs/design/<feature>.md
node scripts/doctor.mjs --changed
node scripts/doctor.mjs --full                # 会执行项目构建/测试脚本，仅可信项目
node scripts/doctor.mjs --fail-on advisory   # 严格 CI
```

## 十一、参考来源

- Sonar 2026 开发者调查（经 DEV 社区汇总）：https://dev.to/jenueldev/the-state-of-ai-in-software-development-in-2026-agents-productivity-and-the-verification-4jf8
- Stack Overflow 2025/2026 信任数据：https://sociotechnicalinquiry.org/articles/spfahpxm/used-more-trusted-less-ai-coding-assistants-and-developer-trust-in-stack-overflow-surveys-from-2023-to-2026.pdf
- CodeRabbit 470 PR 分析（经 DEV 汇总）：https://dev.to/modallxjake/vibe-coding-problems-why-your-app-breaks-in-production-2026-3k6f
- Veracode Spring 2026（经汇总）：https://innobu.com/en/articles/vibe-coding-security-vulnerabilities-ai-generated-code.html
- GitClear 代码重复分析（经 Augment 汇总）：https://augmentcode.com/guides/vibe-coding-vs-spec-driven-development
- Context Rot / AGENTS.md 成本：https://www.velona.in/blog/context-engineering-ai-coding-agents-research
- 上下文工程与子代理：https://www.shiplight.ai/blog/context-engineering-for-coding-agents
- Spec-Driven Development 概览：https://www.turingpost.com/p/sdd
- GitHub Spec Kit 流程：https://blog.codercops.com/blog/spec-driven-development-guide-2026
- 需求挖掘问题库：https://www.simpleproposals.com/en-US/blog/discovery-call-requirement-elicitation
- 可解释性与信任标准：https://www.kunalganglani.com/blog/ai-coding-assistant-reviews-2026
- DORA/Faros 数据汇总：https://cndevops.com/ai-coding-methodology-20260920-00

- 选择过载与决策疲劳：https://thedecisionlab.com/biases/choice-overload-bias 、https://pmc.ncbi.nlm.nih.gov/articles/PMC6119549/
- ISO/IEC/IEEE 12207:2026 软件生命周期过程：https://www.iso.org/standard/90219.html
- SDLC 七阶段与 V 模型（规格↔测试层级配对）：https://www.cognativ.com/blog/software-development-life-cycle-the-7-phases-explained/
- ADR 模板与实践：https://adr.github.io/ 、https://martinfowler.com/bliki/ArchitectureDecisionRecord.html

> 注：部分数字来自厂商或二手汇总，存在口径差异和商业立场；引用时注明来源与时间，别当作普适定律。
