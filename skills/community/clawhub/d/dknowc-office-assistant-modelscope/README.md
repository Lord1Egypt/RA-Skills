# 深知晓办公助手（ModelScope 版）

深知晓办公助手由北京彩智科技有限公司旗下“深知可信智能”提供，是统一覆盖**公文写作、可信检索、PPT 生成**三大类办公场景的综合型 Agent Skill，并采用可扩展架构，未来可持续加入更多能力。三大能力共用同一套权威检索与可信溯源体系：公文写作交付 Word（可选红头）与三页产出物 HTML；可信检索交付直接答案与单文件三页 HTML（正文／溯源核验报告／知识专库，图表并入其中）；PPT 生成交付原生可编辑 .pptx 与双版核验报告。所有事实素材均来自深知权威文件库检索，正文引用逐处带角标、可点击回看原文原段，交付前经脚本核验。注册采用「领题-作答」两段式（对用户仅需手机号与验证码；人工图片验证为兜底），注册即赠 10 万积分、完成实名认证再送 10 万积分。

## 架构

综合 Skill 采用「公共能力层 + 模块化能力 + 单副本溯源内核」结构：

```
dknowc-office-assistant/
├── SKILL.md              # 主入口：能力矩阵 + 任务路由 + 综合规则
├── attribution.json      # 调用来源声明（X-Dknowc-Attribution；渠道差异打包期改此文件）
├── common/               # 公共层：初始化 / 注册取 Key
│   └── trace-report/      # 溯源报告内核（上游 1.0.3 单副本，5 脚本逐字节一致，勿改）
├── doc-writer/           # 能力一：公文写作（v3.9.15）
├── searching/            # 能力二：可信检索（v1.8.5，深度搜索 V2）
└── ppt-assistant/        # 能力三：PPT 生成（v1.7.1，含 ppt-master MIT 组件与 pptx 反解链）
```

- **公共层（common/）**：`initialize.py`（多层门禁：基础依赖 / 检索凭证 / Word 排版 / PPT 编译）、`register_key.mjs`（统一 MaaS 注册取 Key，不传 type；含 `save-key` 子命令承接 MCP 授权取 Key）。
- **溯源内核（common/trace-report/）**：内核 5 脚本（`render_trace_html` / `build_report_input` / `trust_digest` / `chart_embed` / `run_paths`）与上游「溯源核验报告生成器」1.0.3 **逐字节一致**、不 fork 不手改；三模块共用一份，各模块只维护自己的 `config/trace_report*.json`。
- **能力模块**：每个能力一个平级子目录，内部按「脚本 + 参考文件 + 工作区」自包含组织，脚本以 `__file__` 定位本模块根目录，互不干扰、可独立运行。
- **参考文档按分组合并**：为满足平台 200 文件上限，参考文档按主题分组合并（内容原样保留，按小节标题定位）——公文 `reference/{task_router,search_policy,writing_rules}.md` 与 `reference/standards/shiwu_wenshu.md`；PPT `references/material_usage.md`（设计语言／风格／内容包／第三方声明合并）。
- **未来扩展**：新增能力 = 新增平级模块子目录 + 在 `SKILL.md` 能力矩阵登记 + 复用 `common/`（含溯源内核单副本）。

## 能力总览

| 能力 | 模块 | 来源版本 | 主要交付物 |
| --- | --- | --- | --- |
| 公文写作 | `doc-writer/` | 深知公文写作 v3.9.15 | Word（可选红头）+ 产出物 HTML（正文／溯源核验报告／知识专库 三页） |
| 可信检索 | `searching/` | 深知可信搜索 v1.8.5 | 直接答案 + 单文件产出物 HTML（三页，图表并入其中） |
| PPT 生成 | `ppt-assistant/` | 深知可信PPT v1.7.1 | 原生可编辑 .pptx + 双版可信核验报告 |

- **公文写作**：支持通知、请示、报告、函、会议纪要、总结、方案、讲话稿、调研报告等文种的起草、改写、润色、审查；两阶段检索（深度广度召回 + 可信精准补搜，含公开网络降级）、研究资料写作底稿、范文大纲、GB/T 9704 排版 + 国标格式硬校验（`format_check.py`，交付前 `[FORMAT-PASS]`）、红头生成、本地素材库与写作偏好。
- **可信检索**：权威材料检索、政策调研、城市政策对比、深度搜索（深度搜索 V2，老 v3 仅失败回退）、政策问答、三阶段降级链、数据图表并入同一份核验报告（离线 ECharts）；交付直接答案与单文件三页产出物 HTML，正文 Markdown/PDF 由用户在 HTML 顶栏自助导出。
- **PPT 生成**：约束 SVG → 原生 DrawingML 编译（抽取自 ppt-master，MIT；声明与设计语言见 `ppt-assistant/references/material_usage.md`）；主题/材料/材料免检索三种模式，双确认门工作流，5 种党政合规风格 + 8 种画布，另有 `pptx_to_svg/` 反解链复用已有 PPT 素材；素材层深知可信检索全程溯源。

## 依赖

```bash
pip3 install python-docx requests
```

- `Python`、`requests` 是所有能力的运行基础前置条件。
- 公文 Word 排版需要 `python-docx`；PPT 编译导出需要 `python-pptx` + `XlsxWriter`。两者缺失仅阻断对应能力环节，可用隔离环境提供：

```bash
uv run --with python-docx python3 doc-writer/scripts/format_document.py ...
uv run --with python-pptx --with XlsxWriter python3 ppt-assistant/scripts/svg_to_pptx.py ...
```

- 有效 API Key（环境变量 `DKNOWC_API_KEY`）只对需要检索的任务是前置条件；公文纯排版、PPT 材料免检索模式无需 Key。

## 首次启动初始化

只要调用本 Skill，Agent 必须先运行：

```bash
python3 common/initialize.py
```

初始化报告基础环境、API Key、Word 排版依赖与 PPT 编译依赖四层状态；是否阻断按任务类型判定（详见 `SKILL.md`「启动初始化」）。

## 渲染内核与退出码

- 内核 1.0.3 两轨验收（结构核验 ∧ AI 验收，任一不过不出 HTML）；`agent_track.require_complete` 默认 true，自检缺失/缺项拦截（退出码 15）；PPT 提纲版/成稿版分别用 `config/trace_report.outline.json` / `.final.json`（`required_labels` 四项 / 五项）。
- 退出码 10–15 细分（输入/配置/结构/两轨/自检齐全等），不再笼统 exit 1；检索侧统一经 `searching/scripts/render_gate.py` 包装，成功才输出 `[GATE-PASS] render_gate`。
- 命令约定：闸门判据＝退出码 0 且输出含 `[GATE-PASS]`；Windows 下 `python3` 不可用时改用 `python`/`py`。

## API Key 配置

统一通过 `DKNOWC_API_KEY` 注入（读取顺序：进程环境变量 → `~/.config/dknowc/api_key` 配置文件，注册后无需重启宿主；不读取、不写入任何 shell 配置文件），三个能力模块共用。未配置时优先尝试 **S0 MCP 已授权直接开通**（宿主 dknowc-mcp 的 `create_api_key` 工具取 Key 后 `save-key` 落盘，免手机号），否则用 `common/register_key.mjs` 注册/查回（「领题-作答」两段式：challenge 申请文字题由 Agent 当场作答、answer 提交并发码，题目与答题过程不向用户展示；注册请求不传 `type`（服务端不读取该值）、body `source` 固定 `"agent"` 合同标记；各分支输出 `user_message` 固定话术须原样转述；**注册成功自动把 Key 写入配置文件**）；MaaS 管理平台（登录页）：`https://platform.dknowc.cn/auth/#/login`。MCP 检索通道已停用（统一脚本通道），详见 `SKILL.md`「MCP 通道状态」。
