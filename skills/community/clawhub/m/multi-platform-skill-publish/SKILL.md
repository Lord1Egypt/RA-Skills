---
name: multi-platform-skill-publish
version: "1.0.0"
display_name: "多平台技能发布技术包"
display_name_en: "Multi-Platform Skill Publishing Kit"
category: "办公效率"
category_en: "Productivity"
service_categories:
  - "办公效率"
  - "技能分发"
  - "自动化发布"
  - "质量校验"
  - "开发者工具"
description_zh: "将一个 Agent Skill 从资产包校验、脱敏、编码规范化到多平台（WorkBuddy 技能广场、GitHub、ClawHub、skills.sh、百度千帆、火山方舟等）上架与状态归档的完整技术流程与脚本工具包。"
description_en: "A reusable kit for validating, sanitizing, normalizing encoding, and publishing an Agent Skill across WorkBuddy Skill Marketplace, GitHub, ClawHub, skills.sh, Baidu Qianfan, and Volcengine Ark, with state tracking and compliance checks."
description: 将一个 Agent Skill 从资产包校验、脱敏、编码规范化到多平台（WorkBuddy 技能广场、GitHub、ClawHub、skills.sh、百度千帆、火山方舟等）上架与状态归档的完整技术流程与脚本工具包。This skill should be used when the user asks to 上架技能 / 发布到技能广场 / 多平台分发 Skill / 打包 Skill 提交审核 / 修复技能包校验报错 / 生成技能上架资料, especially when dealing with SKILL.md frontmatter requirements, UTF-8 BOM and LF line endings, self-contained asset checks, or device-code CLI login flows.
agent_created: true
---

# 多平台技能发布技术包

把「一个 Skill 上架到多个平台」变成可重复执行的规则与脚本：**token 花在定规则，跑规则交给脚本，结果存成文件**。

## 适用边界

- 输入：一个已开发完成的本地 Skill 目录（含 `SKILL.md`、可选 `scripts/`、`references/`）
- 输出：合规 ZIP 包、上架文案与图标、各平台发布状态 JSON/MD 报告
- 不代做：需实名认证、人脸核身、付费开通或收益结算的页面点击（明确交还用户）

## 工作流决策树

```
本地 Skill 目录
   │
   ├─ Step 1 资产自包含审计  → scripts/skill_audit.py
   │     · 清除外部内置 skill / 子代理 / 团队成员引用
   │     · 隐私脱敏（邮箱、账号、实名、学校/企业名、本机路径）
   │
   ├─ Step 2 规范化打包      → scripts/pack_norm.py
   │     · 单一顶层目录 + 唯一 SKILL.md
   │     · UTF-8 无 BOM、全包 LF 换行（frontmatter 必须 LF）
   │     · 跨平台体积/文件数/命名预检
   │
   ├─ Step 3 平台分流
   │     ├─ WorkBuddy 技能广场 → 补齐 frontmatter 必填字段 + 分类 + 服务类别 + 开发者资料
   │     ├─ GitHub 公开仓      → gh auth login → 建仓推送 → README/LICENSE/topics
   │     ├─ ClawHub            → clawhub login --no-browser（设备码）→ publish → 等安全扫描
   │     ├─ skills.sh          → 由 GitHub 仓库自动收录（有延迟）；npx skills add 实测
   │     ├─ 百度千帆           → 控制台 URL 导入或本地 ZIP（UTF-8 无 BOM + LF）
   │     └─ 火山方舟           → POST /api/v3/skills；需先开通付费 Managed Agents，未开通则暂缓
   │
   └─ Step 4 状态归档         → 发布结果.json + 发布结果.md（含 skill_id / 地址 / 阻塞原因）
```

## 关键规则（踩坑沉淀）

### 1. frontmatter 必填字段（WorkBuddy 技能广场）
`name`、`version`、`display_name`、`display_name_en`、`description_zh`、`description_en`、`description`、`category`、`category_en`、`service_categories`（最多 5 项）、`agent_created: true`。
`name` 须小写字母/数字/连字符，且与 ZIP 顶层目录名一致。

### 2. 资产包「内置文件缺失」审核
平台会把包内引用的外部技能、子代理、团队成员判为缺失资源。
**对策**：把相关能力改为自带脚本实现，删除全部 `workbuddy-*`、`*-agent`、「子代理」等字样，实现自包含。

### 3. 编码与换行（百度千帆等）
`SKILL.md` 必须 **UTF-8 无 BOM**，frontmatter 必须 **LF 换行**。
Windows 编辑器默认 CRLF，打包前务必统一 `\r\n → \n`；仅删 `\r` 不改变任何文本内容。
参考：`v1.0.0.zip` 6023B → `v1.0.1-lf.zip` 5935B，恰好删掉 88 个 `\r`，逐行 diff 为空。

### 4. 凭证纪律
- 凭证只从环境变量读取，**绝不写入脚本、日志、状态 JSON 或工作区记忆**
- 区分「API Key 名称」与「Key 值本体」（如火山 `api-key-...` 是名称，`ark-...` 才是值）
- 设备码登录（ClawHub）须让登录进程保持运行，否则轮询中断授权无效

### 5. 付费与实名边界
Managed Agents 等付费服务不开通就不上架，如实记录「暂缓（付费）」；实名认证、人脸核身、收益结算交还用户本人。

## 脚本清单

| 脚本 | 作用 |
|---|---|
| `scripts/skill_audit.py` | 自包含引用扫描 + 隐私脱敏扫描 + frontmatter 字段校验 |
| `scripts/pack_norm.py` | 规范化打包（UTF-8 无 BOM + LF）与跨平台 ZIP 预检 |
| `scripts/publish_state.py` | 发布状态 JSON/MD 报告生成 |

## 参考文档

- `references/platforms.md`：各平台入口、字段规范、审核机制与已知限制
- `references/case-study.md`：ICS 日历生成器 v1.0.1 全流程真实案例（含全部报错与解法）
