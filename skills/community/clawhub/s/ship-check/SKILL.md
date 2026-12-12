---
name: ship-check
description: >-
  Use when a tool or app has just been built, rebuilt, or changed significantly and needs pre-release quality verification: hunting reproducible code bugs, dogfooding as a first-time user to fix UX friction, or producing prioritized product and UX proposals.
  新建或翻新工具后的发版前体检：对抗性查真 bug、以普通新用户视角真实走查并修复体验卡点，或输出带点菜菜单的功能与交互改进建议。
metadata:
  version: "1.0.1"
  author: rockbenben
  dated: "2026-12-09"
  openclaw:
    homepage: https://github.com/rockbenben/aishort-skills/tree/main/skills/ship-check
    files:
      - references/code-audit.md
      - references/new-user-walkthrough.md
      - references/proposal-menu.md
---

# 发版前体检：代码自检、新用户直修与功能建议

按目标任务选择模式；未指定时按默认串联顺序推进。

- **语言约定**：默认沿用用户的对话语言输出结果、清单与回复菜单（中文或英文均可；未显式要求时跟随当前对话语言）。

## 模式路由

| 模式 | 适用场景 | 视角与改法 | 必读规范 |
|---|---|---|---|
| `code` | 查可复现、正常流程可达的真 bug | 白盒逐文件读源码，直接做最小修复 | [references/code-audit.md](references/code-audit.md) |
| `ux` | 以普通新用户走查并消掉体验卡点 | 黑盒真实运行产品，直接修低风险体验毛刺 | [references/new-user-walkthrough.md](references/new-user-walkthrough.md) |
| `product` | 收集可落地的产品/交互改进方案 | 黑盒走查后切回开发者裁决，给点菜菜单待拍板 | [references/new-user-walkthrough.md](references/new-user-walkthrough.md)、[references/proposal-menu.md](references/proposal-menu.md) |

- **全量体检 / 未指定模式**：默认按 **`code` → `ux` → `product`** 顺序执行。先清客观真 bug，再抹平低风险体验毛刺，最后把涉及产品取舍的改进做成点菜菜单交由用户决定（避免在带 bug 的地基上提体验建议）。
- **长会话防疲劳**：每个模式独立收口汇报并保留 `新确认 N / 证伪丢弃 M` 计数。全量体检若上下文偏长，优先分阶段或用独立子代理 / 新会话承接下一模式，避免后半段敷衍或假收敛。

## 五条共享铁律

1. **真读真用，不靠印象**：`code` 模式逐文件读真实源码；`ux` / `product` 模式能把产品启动起来就必须实际打开、点击、输入，遇系统能力或数据阻碍先想办法打桩/绕过验证，「未验证」是最后的选择。
2. **反方证伪门禁**：每条疑似问题先站在反方试图推翻——必须给出【具体触发输入/操作步骤】+【正常合理流程可达】+【用户可观察到的真实后果/影响】。说不清、需篡改数据或破坏配置才触发、纯审美或个人偏好、或「别的产品都有/以后可能用得上」的一律丢弃；同因合并，宁缺毋滥。
3. **最小对症，不借机加债**：不为不可达输入加防御垫片，不做顺手重构或装饰性改动；改动成本优先级始终为「改文案 / 反馈 / 默认值 > 改交互 > 加功能 / 弹窗 / 设置」。
4. **双轮收敛，防止无限挑刺**：每轮改完必须回头攻击自己的改动（查回归、新困惑、多余步骤或行为不一致）；连续 **2 轮**没有新的、经验证且值得处理的问题即停。
5. **先隔离，再动手**：走查需要写文件、改配置、写数据库或发请求时，只在临时副本、临时目录、测试账号和本地或专用测试服务上进行；需要触碰用户现有数据、线上服务或系统设置时，先备份并在动手前取得用户明确同意，结束后清理本轮产生的痕迹。

## `ux` 与 `product` 的修改边界红线

- `ux` 直修只允许改文案、反馈、默认值、入口位置和明显坏掉或反直觉的局部交互，且沿用现有设计风格与项目约定。
- 凡涉及**删除或隐藏功能、改变既有习惯行为、新增功能 / 步骤 / 弹窗 / 确认框 / 设置项**，禁止在 `ux` 模式直接动手——自动降级为建议项（标注「仅建议」，或按 `product` 模式的裁决与点菜菜单交由用户拍板）。
