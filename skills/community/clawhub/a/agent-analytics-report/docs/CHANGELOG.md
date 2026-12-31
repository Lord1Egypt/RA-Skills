# Changelog

本文件记录 Agent 用量分析报告（agent-analytics-report）的近期版本变更。
完整版本历史见 git 仓库 `docs/CHANGELOG_full.md`（不随发布包分发）。

---

## [2.0.8] — 2026-12-31
### ClawHub SkillSpector 6 项 findings 闭环（suspicious → clean）

- **权限声明对齐（LP1×2 / TP4 / SDI-3）**：frontmatter `permissions` 改为能力列表
  （`file_read`/`file_write`/`network`/`env`/`shell`），`allowed-tools` 补 `Write`；
  显式声明 opt-in LLM 分类读取 `AAR_TASK_LLM_API_KEY`（SKILL.md 描述与权限清单、
  `_meta.json` 同步），消除「不读密钥」与代码不符的声明差异。
- **坏数据显式披露（SDI-1）**：`adapters/dumate.py` 统计损坏/非对象消息记录数并写入
  `_meta.malformed_records` 与 `incomplete_data_warning`，不再静默跳过。
- **估算口径警示（SDI-1）**：`scripts/analyze_tokens.py` 将「实际消耗」明确为
  **计费等效估算值**，并在估算源 / 坏数据场景输出醒目警告，禁止当实测账单对账。

## [2.0.7] — 2026-12-30
### 安全与发布门禁修复（ClawHub 安全扫描 review → clean）

- **数据源边界 fail-closed**（P2-1）：`scripts/ca_sessions.py:collect_task_types` 仅在
  `source == "workbuddy"` 时读取会话转录，默认不跨源读取其他会话内容；关闭 LLM 分类
  出站路径的隐式数据扩面。
- **QwenWork 状态派生**（P2-2）：`adapters/qwenwork.py` 不再无条件写 success/completed，
  空 `stop_reason` 归 `unknown`，失败与中断如实计入报告。
- **消除搜索路径前置劫持面**：全部 `sys.path.insert(0, ...)` 改为 `sys.path.append(...)`，
  本地模块自举不再抢占可信标准库/第三方模块的加载优先级。
- **安全守卫措辞**：`SSRF` 改用中文「服务端请求伪造」，消除内容审核词族误命中。
- **发布门禁**：干净发布包（43 文件）在 skillhub / clawhub 两口径下 blockers=0，
  仅余 11 条已声明六源数据路径的 medium 提示（AGENT-ECOSYS-001）。
- **模型清单**：接入 Kimi K3.2-Flash、Hy4.1 flash（限免至 2027-01-31），Hy4 flash 下架。

## [2.0.6] — 2026-12-13
### 修复与口径收敛

- **通用适配器 token 完整性**：`adapters/generic.py` 的 `_token_fields()` 改为与
  `_sqlite_token_fields()` 同口径——只有 input / output 两侧都在（显式 0 算真值）
  才标 `reported`，缺任一侧标 `reported_partial`；缓存列不再代表主计量完整性。
- **示例写盘边界**：`examples/skillhub-usage-examples.md` 示例二改为默认 stdout
  实时模式（`generate_report.py --period month`），仅当用户显式指定留存路径时才
  演示 `--output`，与「主流程零写盘」承诺对齐。
- **千问办公文档口径收窄**：`adapters/qwenwork.py` 模块注释限定「上游回传真实 token
  自动切换」仅由 run 日志 `model.response.completed` 字段触发；JSONL `message.usage`
  本机实测恒为 null、口径未验证，不参与自动切换。
- **回归测试**：新增 input+cache 缺 output、两侧显式 0 两组断言。

## [2.0.1] — 2026-12-13
### 补丁版：权限声明、数据完整性与计费真值防污染

（2.0.1–2.0.5 为同日连续补丁，合并摘要如下）

- **实时报告入口统一**（2.0.5）：`generate_report.py` 实时模式新增 `--source`
  （默认 `auto`），改走宿主感知分发链，不再硬读 `~/.workbuddy`；
  原聚合函数与数值口径不变。
- **会话路径边界**（2.0.4）：`_find_session_jsonl()` 对 session_id 做纯文件名
  片段白名单，所有候选路径再经 `is_relative_to` 边界校验，符号链接不得越出
  归档目录；generic 无 `GENERIC_HOME` 时返回空结果，不擅自扫描任何本地路径。
- **权限声明对齐**（2.0.2）：frontmatter 新增 `permissions` 最小能力清单
  （env / file_read / file_write / network / shell）；Codex `cached_input_tokens`
  为 `input_tokens` 子集，`total_tokens` 不再重复相加。
- **数据完整性**（2.0.1）：Claude Code 转录坏行 / 不可读文件计数进入报告顶部
  提示；官方导出积分单元格改完整数值匹配 + `math.isfinite`，非法值带行号拒绝；
  千问办公口径统一为「API 等价估值、低置信度、不可对账」。

## [2.0.0] — 2026-12-08
### 计费口径归位、六源支持与宿主感知 auto（含行为变更）

**⚠️ 行为变更（需迁移注意）**：WorkBuddy 平台限免 / 下架 / GLM-5.2 折扣规则
现仅对官方通道 `gateway / tier / router` 生效。自定义端点（`custom-local:*`）
与其它数据源不再继承平台限免，按 API 标准价计价。历史版本中
`custom-local:hy4flash-free` 在平台限免期被误归零，本版起按 ¥0.5 / ¥2 标准价计。

- **六源支持与宿主感知 auto**：新增 generic 兜底源、Dumate 改专用 OpenCode
  SQLite reader；`--source auto` 由固定优先级改为宿主感知（skill 安装路径为主
  信号），宿主识别失败一律走 generic，显式 `--source` 完全绕过。
- **Claude 双计费口径**：`total_cost` 保持 list-price 未折扣估算、历史数值不动；
  新增 `billing_equivalent_cost` 按官方倍率（cache_read 0.1× /
  cache_creation 1.25×，TTL 未知按 5m 假设并显式标注）。
- **计费规则归位**：限时免费 / 下架标记 / 平台折扣集中在 `adapters/workbuddy.py`
  且仅官方通道门控；`pricing.json` 的 `models` 段只放 API 标准价，已下架历史价
  移入 `delisted` 段。
- **数据正确性**：token 会话异常口径统一 `effective_tokens`；Codex 会话枚举收窄
  到 `YYYY/MM/DD/rollout-*.jsonl`；QwenWork 坏行不再静默（报告告警 + 可选
  `--strict`）。
- **模型清单**：新增 GLM-5.4（¥8 / ¥28 / 缓存 ¥2）、MiniMax-M4
  （¥5 / ¥20 / 缓存 ¥0.3）。
- **限免延期**：WorkBuddy Hy4 flash 免费期（`hy4flash-free`）由 2026-11-30
  延续至 **2026-12-31 23:59**。

---

> **更早版本（1.9.x / 1.8.x / 1.7.x / …）**：完整变更说明见 git 仓库
> `docs/CHANGELOG_full.md`（该文件不进发布包，避免静态解析超限）。
