---
name: laravel-bug-style-review
description: [laravel] [code-review] [security] 审查 Laravel 13 代码中的运行时 Bug、安全漏洞与写法规范。当 CI 触发代码审查、用户要求检查 Laravel 代码、执行 code review、排查 SQL 注入 / 批量赋值 / 授权缺失 / N+1 查询 / 支付回调验签绕过 / Mock 网关泄漏 / API 版本不一致等问题时使用。
---
# Laravel 13 Bug 与写法审查
## 目标
对 Laravel 13 代码变更进行自动审查，重点检查运行时 Bug、安全漏洞和写法规范。不修改代码，只输出结构化、可门禁、低误报的审查报告。

## 快速导航
| 用户意图 | 入口 |
|:---|:---|
| 审查一次代码变更 | 审查流程 1 → 6 |
| 只想看有哪些检查项 | references/bug-checklist.md、references/style-checklist.md |
| 需要给出修复代码示例 | references/auto-fix.md |
| 想知道 CI 会不会被阻断 | 门禁模式 |
| 只想查支付回调或 Mock 网关 | bug-checklist.md 中对应小节 |

## 审查流程
### 1. 获取变更范围
优先 git diff --merge-base origin/main HEAD。
### 2. 探测工具链
检查 pint、phpstan、larascan、composer 是否可用。
### 3. 运行可用的确定性检查
仅对可用工具执行命令，缺失的跳过。
### 4. 执行 LLM 语义审查
按 references/bug-checklist.md、references/style-checklist.md 逐项检查。
### 5. 输出结果
合并确定性和 LLM 审查结果，输出 Markdown 报告和 JSON。
### 6. 报告落盘与通知
按 CI / 本地 / 定时三种场景处理。

## AI 使用指南
1. 先确认变更范围可得；取不到 diff 时如实说明，不猜测文件内容。
2. 工具链探测结果决定门禁模式：pint、phpstan 任一缺失即降为 advisory。
3. 确定性检查只转录工具输出，不改写、不推断行号。
4. 语义审查按清单逐项核对，命中即记录，未命中不硬凑条目凑数。
5. 合并报告时去重：静态工具已报的问题，语义审查不重复计数。
6. 输出分级：critical / high / medium / low，并标注对应清单规则名。

## 门禁模式
| 条件 | 模式 | critical | high | medium | low |
|:---|:---|:---|:---|:---|:---|
| 工具齐全 | strict | 阻断 | 阻断 | 警告 | 建议 |
| 工具缺失 | advisory | 警告 | 警告 | 警告 | 建议 |

## 交互示例
### 示例 1：CI 触发审查
用户：帮我审查这次 PR 的 Laravel 变更。
流程：取 diff → 探测 pint/phpstan → 跑确定性检查 → 按清单过语义审查 → 输出报告；工具齐全时 critical 与 high 直接阻断。
### 示例 2：只查支付回调
用户：帮我看看支付回调有没有验签漏洞。
流程：定位 notify 路由与 verifyNotify 实现 → 按「支付回调」7 项清单逐条核对 → 输出命中项，并引用 auto-fix.md 给出修复代码。
### 示例 3：前后端接口对不上
用户：前端调用的接口后端说没有。
流程：按「API 版本一致」清单做路径差集 → 逐条决策补建 / 删调用 / 改映射 / 保留迭代。

## 故障排查
| 现象 | 处理 |
|:---|:---|
| 取不到 git diff | 确认远端分支名，改用 git diff origin/main...HEAD；仍失败则请用户提供变更文件清单 |
| 工具链全部缺失 | 以 advisory 模式输出纯语义审查，并明确说明未做确定性校验 |
| 报告出现误报 | 记录到 docs/bug-cases.md 的误报区并标注规则编号，不直接删除规则 |
| 同一问题被报两次 | 以静态工具结论为准，语义审查条目合并到同一条记录 |

## 约束
- 不修改代码
- 不编造行号
- 不重复静态工具已报问题
- 不确定时不阻断
