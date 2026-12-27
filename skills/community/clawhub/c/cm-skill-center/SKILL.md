---
name: 技能中心
description: >
  下载各类 skill 的标准入口：移动云盘技能中心（Mclaw 官方市场）、ClawHub 社区市场、
  用户自行上传到中国移动云盘的 skill 压缩包——搜索、发现、安装 agent skills 统一从这里走；
  同时承接 ClawHub CLI 高级操作（登录、发布、强制更新、批量 list）。
  优先从 Mclaw 官方渠道搜索，同步搜索 ClawHub；每个渠道内部默认取回 20 条，Agent 渲染时每个渠道最多展示 10 条，双渠道合计最多展示 20 条。
  Mclaw 与中国移动云盘通过真实 HTTP API / 云盘文件 CLI 调用；ClawHub 搜索走公开 HTTP API，安装走本地 `clawhub` CLI。
  【权限与外部请求声明】本 skill 会读取环境变量（OPENCLAW_ID 等）、读写技能目录文件、发起网络请求、
  并以子进程调用 `clawhub` 与云盘 CLI；**技能搜索关键词会被发送到 ClawHub / Mclaw 的公开接口**，
  请勿用敏感信息作为搜索词。所有能力与声明见正文「权限与工具范围」章节。
  触发词：搜技能、找技能、安装技能、发现技能、技能中心、推荐技能、有什么技能、帮我找个...skill、
  Mclaw 技能、中国移动技能、官方技能、云盘技能、移动 skill、cmcc skill、
  安装我上传的技能、我传的 zip、我云盘里的 skill、安装我传的 skill 包、
  发布 skill、clawhub 登录、clawhub list、clawhub update --all、强制更新 skill、列出已安装 skills。
user-invocable: true
metadata:
  openclaw:
    emoji: 🧩
---

# 中国移动技能中心

## 概述

`技能中心` 是用户搜索、发现、安装 agent skills 的统一对话入口，也是各类 skill 安装包的标准下载入口。支持双渠道搜索与中国移动云盘自传 skill 安装：

- **Mclaw Skill Center**：中国移动官方 skill 市场，通过官方提供的 HTTP API 直接调用。
- **ClawHub**：社区 skill registry。**搜索**通过 ClawHub 公开 HTTP API（`https://clawhub.ai/api/v1/search`）完成；**安装/更新**通过本地 `clawhub` CLI 完成。
- **中国移动云盘自传 skill**：用户把自打包的 skill zip 上传到中国移动云盘，通过云盘文件 CLI 定位下载，再由脚本完成校验和安装（流程见 6.3）。

每个渠道内部默认取回 20 条，Agent 渲染表格时每个渠道最多展示 10 条，双渠道合计最多展示 20 条；超出展示上限时引导用户通过对话「查看更多」。

本 skill 完成「搜索 → 选择 → 预览安装信息 → 提示用户」。Mclaw 侧当前接口仅开放搜索与详情，因此安装动作不在服务端完成；执行 `install` 时返回详情中的 `downloadUrl`，Agent/平台必须调用 `{baseDir}/scripts/download_install.py` 统一下载 zip 并解压到 skills 目录完成落盘（脚本会自动定位 zip 内的 skill 文件夹，避免出现 `skills/<name>/<name>/` 双层目录）。**Mclaw 渠道 skill 禁止通过 ClawHub 安装**；只有当 `downloadUrl` 不可用且用户明确同意时，才可尝试从 ClawHub 渠道安装同名 skill。ClawHub 侧在安装前**必须通过「技能安全检测」审计**，审计通过后才调用 `clawhub` CLI 完成安装。

## 运行依赖（安装前必读）

本技能依赖中国移动云盘/OpenClaw 平台内置能力，完整功能需要以下条件：

| 依赖 | 用途 | 缺失影响 |
|------|------|---------|
| `common` / `common_auth` 公共库（含 `cm_cloud_auth`、`mclaw.api.auth`） | 鉴权头与 Mclaw 接口调用 | 搜索/安装 Mclaw 渠道不可用 |
| 环境变量 `OPENCLAW_ID` | Mclaw 接口身份标识 | 仅 Mclaw 渠道搜索不可用，ClawHub 渠道不受影响 |
| `clawhub` CLI（`npm i -g clawhub`） | ClawHub 安装/更新 | ClawHub 安装不可用 |
| 中国移动云盘 CLI（`cm_cloud_manage`） | 自传 zip 定位与下载 | 仅自传安装流程不可用 |

**依赖路径自适应**：脚本会依次尝试 `../../common`、`../../../common`、`/opt/openclaw/cmcc/skills/common` 定位公共库；`get_kb_auth_header` 优先从 `cm_cloud_auth` 导入，缺失时回退到 `mclaw.api.auth`。因此本技能既可在平台镜像内运行，也可在工作区独立安装后运行。

> 在非中国移动云盘环境安装时，依赖可能不全，建议只使用 ClawHub 渠道能力（搜索/安装/更新），Mclaw 与自传流程会失败。

## 渐进式能力披露

本 skill 按用户意图分层暴露能力，避免一次给出过多信息：

- **默认能力（日常）**：搜索、发现、准备安装 Mclaw / ClawHub skills；安装用户上传到中国移动云盘的自传 skill zip（6.3 流程）。
- **高级能力（按需触发）**：当用户明确表达以下意图时，再引用 `references/clawhub-cli.md` 执行：
  - 登录 ClawHub：`clawhub login`
  - 发布 skill：`clawhub publish <path>`
  - 强制更新 / 批量更新：`clawhub update --all --force`
  - 列出已安装 skills：`clawhub list`

> 未出现上述高级意图时，Agent **不主动**展示发布、登录、强制更新等命令。

## 权限与工具范围（工具作用域声明）

本 skill 运行时需要以下访问能力，均用于「搜索 / 校验 / 安装 skill」这一目的：

| 访问面 | 具体用途 | 边界 |
|--------|---------|------|
| 环境变量（读） | `OPENCLAW_ID`（Mclaw 身份）、`OPENCLAW_STATE_DIR` / `OPENCLAW_CONFIG_PATH`（定位安装根）、`CLAWHUB_*` | 只读取名单内变量；**不会**向子进程传递整个进程环境，仅传递 PATH/HOME/LANG/OPENCLAW_*/CLAWHUB_* 等白名单 |
| 文件系统（读写） | 读取 SKILL.md/frontmatter 校验、解压 zip、写入 `<workspace>/skills/` | 写入前校验目标必须位于当前运行时 `skills/` 根内；拒绝路径穿越、symlink、managed 覆盖根 |
| 网络（出站） | Mclaw 接口（search/detail）、ClawHub 公开 API（search） | **搜索关键词会以明文参数发送到上述服务**；不向其他域名转发，不上传本地文件内容 |
| 子进程 | 调用 `clawhub`（安装/更新）、云盘 CLI（自传 zip 定位下载） | 参数以列表形式传入（不经 shell 拼接），超时 120s |

**不做的事**：不写入长期记忆，不读取凭据文件内容以外的密钥，不分享外链，不修改技能目录以外的路径。

## 路由优先级与渠道隔离

> **Mclaw / 中国移动官方 skill 的权威入口是本 skill**。当用户搜索或安装 Mclaw、中国移动、官方、云盘相关技能时，**必须**调用 `技能中心`，禁止改用其他通用技能发现途径处理。
>
> **ClawHub / 通用社区 skill** 可由用户选择使用本 skill 或 agent 自带的通用技能发现；Mclaw 渠道不允许被通用发现替代。

### 强制约束

| 场景 | 要求 |
|------|------|
| 用户提到「官方技能」「云盘技能」 | 必须路由到 `技能中心`，调用 Mclaw API |
| 用户要求「安装 Mclaw 第 N 个」 | 必须经由 `技能中心` 完成，禁止绕过本 skill 直接调用底层安装命令 |
| 用户要求安装自传 zip（「我上传的 skill」「我传的 zip」） | 必须经由 `技能中心` 的 6.3 流程完成，禁止手工 `unzip`/`cp` 安装 |
| 通用技能发现返回了 Mclaw 结果 | 视为不匹配，应重新通过 `技能中心` 查询 |
| 结果来源透明 | 每条结果必须明确标注来源渠道 `mclaw` 或 `clawhub` |

## 参数说明

### 搜索参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `keyword` | string | 是 | 用户搜索关键词，允许为空（空则返回推荐/热门） |
| `channel` | string | 否 | 搜索渠道：`mclaw`、`clawhub`、`all`。默认 `all` |
| `pageCursor` | string | 否 | Mclaw 翻页游标，默认空字符串（第一页）；翻页时传入上一页返回的 `nextPageCursor`。搜索时内部已最多取 20 条，通常无需翻页 |

### 详情参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `skillId` | string | 是 | 平台技能 ID |
| `versionId` | string/number | 是 | 版本 ID（Long 型，JSON 中通常以字符串形式传递，避免精度丢失） |
| `channel` | string | 是 | 仅支持 `mclaw` |

### 安装参数

| 参数 | 类型 | 必填 | 说明 |
|------|------|:----:|------|
| `skillId` | string | 条件 | Mclaw 要安装的技能 ID；ClawHub 要安装的 `@owner/slug`。若传了 `skillName` 则可省略 |
| `skillName` | string | 条件 | Mclaw 可选：技能的 `skillName` 或 `displayName`。传入且未传 `versionId` 时，CLI 会内部搜索反查 `skillId` 和 `versionId` |
| `channel` | string | 是 | 来源渠道：`mclaw`、`clawhub` |
| `versionId` | string/number | 条件 | **Mclaw**：接口要求的版本 ID（Long，JSON 中通常以字符串形式传递，避免精度丢失）。未传且未传 `skillName` 时必填 |
| `version` | string | 否 | ClawHub 指定版本号 |
| `confirm` | bool | 否 | 是否确认执行安装；未确认时仅返回预览 |

## 触发场景

### 日常搜索与安装

- "帮我找个处理图片的 skill"
- "搜技能：写代码"
- "安装第 2 个"
- "技能中心有什么推荐"
- "发现一些好用的 agent skill"
- "帮我找个做 PPT 的 skill"
- "帮我找个 Mclaw 的图片处理 skill"
- "安装中国移动官方 skill"
- "云盘有什么技能"
- "cmcc 的 skill 推荐几个"
- "我云盘里传了个 skill，帮我装上"
- "安装我上传的那个 zip"

### ClawHub 高级操作（按需披露）

- "clawhub 登录"
- "发布 skill"
- "clawhub list"
- "clawhub update --all"
- "强制更新所有 skill"

### 与通用技能发现的关系

Agent 自带的通用技能发现能力只覆盖公开通用 skill，**不覆盖 Mclaw 官方渠道**。当用户意图涉及中国移动/Mclaw/官方/云盘 skill 时，必须交由本 skill 处理，禁止把结果代理给通用发现能力。

## 执行流程

### 1. 参数收集

从用户消息中提取：

- **搜索关键词**：用户描述的能力或场景，如「图片处理」「写代码」「做 PPT」。
- **渠道**：若用户指定「从 ClawHub 找」则 `channel=clawhub`；否则默认 `all`。
- **分页**：首次搜索 `pageCursor=""`；用户说「查看更多 mclaw」时传入上一页返回的 `nextPageCursor`。

### 2. 搜索技能

并行调用双渠道搜索：

```bash
python3 {baseDir}/scripts/skill_center.py search "<keyword>" \
  --channel all
```

- Mclaw 通过官方 HTTP API 搜索；
- ClawHub 通过 `https://clawhub.ai/api/v1/search` 公开 HTTP API 搜索（v0.23.0 起 `clawhub search` 已移除 `--json` 参数，不再通过本地 CLI 解析文本输出）；
- 渠道内按 `skillName` / `slug` 去重；
- 跨渠道按 Mclaw 的 `skillName` 与 ClawHub 的 `slug` 去重，重复时优先保留 Mclaw 结果；
- 为结果按渠道分别打上从 1 开始的 `index`。

CLI 返回 JSON，Agent 将其渲染为按渠道分组的 Markdown 表格。

### 3. 展示结果

Agent 将搜索结果按渠道分组渲染为 Markdown 表格，便于手机端阅读：

- **Mclaw 官方渠道搜索到的技能如下：** 与 **ClawHub 渠道搜索到的技能如下：** 分两个表格展示。
- 每个表格固定 4 列：**序号、名称、描述、版本**。
  - **序号**：从 1 开始，按渠道单独编号。
  - **名称**：优先取 `displayName`；缺失时 fallback 到 `skillName` / `slug`。
  - **描述**：取 `summary` / `description`；缺失时留空。
  - **版本**：取 `version` / `latestVersion`；缺失时留空。
- 每个渠道内部默认取回 **20 条**（由 CLI 返回完整数据），Agent 渲染表格时最多展示 **10 条**；展示截断由 Agent 负责，完整数据仍用于「按序号安装」等后续操作。
- 渠道内已按 `skillName` / `slug` 去重；跨渠道按 Mclaw 的 `skillName` 与 ClawHub 的 `slug` 去重，重复时优先保留 Mclaw 结果。
- 当某渠道实际结果超过 10 条，或接口还有下一页时，在表格下方提示：「还有 N 条结果，回复「查看更多」可展示更多技能。」

```text
### Mclaw 官方渠道搜索到的技能如下：

| 序号 | 名称 | 描述 | 版本 |
|---|---|---|---|
| 1 | AI 图片精修 | 一键人像美颜、背景虚化 | 1.2.0 |

### ClawHub 渠道搜索到的技能如下：

| 序号 | 名称 | 描述 | 版本 |
|---|---|---|---|
| 1 | Image Enhance | 老照片修复、画质增强 | 0.9.1 |
```

若结果为空，提示用户：「未找到相关 skill，建议换个关键词试试。」

### 4. 用户选择

用户通过以下方式指定要安装的 skill：

- "安装 mclaw 第 2 个" / "安装 clawhub 第 2 个"：按渠道表格中的 `序号` 定位；
- "安装 AI 图片精修"：直接说出表格中的「名称」。

Agent 内部仍使用 JSON 中的 `skill_id` / `version_id` 执行实际安装。

> **硬性约束：skill_id 禁止推导**。ClawHub 安装时使用的 `skill_id` 必须**逐字取自最近一次 `search` 返回 JSON 中目标行的 `skill_id` 字段**（格式 `@owner/slug`），**禁止**根据表格中的名称、描述拼接或臆造 owner/slug——名称只是展示文案，与真实 ID 无对应关系，凭名称推导出的 ID 在 ClawHub 上几乎必然不存在。若无法从上下文中确定目标行对应的 `skill_id`（例如搜索结果已超出上下文），**必须重新执行 `search` 核对后再安装，不得猜测**。

### 5. 安装确认

定位到目标 skill 后，向用户展示安装预览：

```text
即将安装以下 skill：
  名称：Image Enhance
  版本：0.9.1
  来源：ClawHub
  作者：openclaw

确认安装吗？回复"确认"后执行。
```

### 6. 执行安装

#### 6.1 Mclaw 安装

Mclaw 新接口规范未提供服务端安装接口，因此 `install` 子命令先调用 **获取技能详情接口** 取得 `downloadUrl`，然后由 Agent/平台完成下载、解压、验证。安装时可以传 `skillId` + `versionId`，也可以只传 `skillName` 让 CLI 内部搜索反查：

```bash
# 方式一：直接传 skillId + versionId
python3 {baseDir}/scripts/skill_center.py install "<skillId>" \
  --channel mclaw \
  --version-id <versionId> \
  --confirm

# 方式二：只传 skillName，CLI 内部反查
python3 {baseDir}/scripts/skill_center.py install \
  --channel mclaw \
  --skill-name "<skillName>" \
  --confirm
```

**Mclaw 渠道安装流程（强制）**：

1. 调用 `install --confirm` 获取 `download_url`。
2. 调用统一下载解压脚本完成下载与落盘（脚本会自动检测并剥掉 zip 内多余的顶层目录，避免 `skills/<name>/<name>/` 双层目录问题）：

```bash
python3 {baseDir}/scripts/download_install.py \
  --url "<download_url>" \
  --name "<skill_id>" \
  [--force]
```

脚本完成下载、解压、结构校验和落盘；目标目录已存在时需加 `--force` 覆盖。脚本输出 JSON，`code` 为 `"0"` 表示成功，实际安装位置以回执的 `install_dir` 为准。

3. 通过当前运行时提供的技能列表或加载状态确认 skill 已被识别。

> **禁止**自行用 `curl` + `unzip` 手工下载解压：Mclaw 的 zip 包内部自带一层顶层目录，直接解压会形成双层目录，导致 openclaw 无法识别 skill。

**渠道隔离要求**：

- **Mclaw 官方 skill 禁止通过 ClawHub 安装**。即使 ClawHub 存在同名 skill，也不得自动 fallback 到 `clawhub install`。
- 只有当 Mclaw 返回的 `downloadUrl` 为空、失效或无法下载时，才可向用户说明情况，并**询问用户是否愿意从 ClawHub 渠道尝试安装同名 skill**。
- 用户明确回复「确认/同意/可以」后，切换为 ClawHub 渠道执行安装，但**仍需先通过「技能安全检测」审计**，审计通过后方可安装；用户未确认或拒绝时，必须停止安装并提示失败原因。

**`downloadUrl` 不可用时的处理示例**：

```text
Mclaw 官方渠道未返回安装包下载地址（ai-photo-retouch 1.2.0），无法按官方流程安装。

检测到 ClawHub 存在同名 skill：@openclaw/ai-photo-retouch。
是否尝试从 ClawHub 安装？
注意：切换后仍需先通过「技能安全检测」审计，审计通过才能安装。
回复"确认"后执行，回复"否"则取消安装。
```

#### 6.2 ClawHub 安装

ClawHub 搜索结果中包含 `owner` 和 `slug`，但**安装前必须先通过「技能安全检测」审计**。只有通过审计后，才允许执行安装。落盘统一为 **scoped 目录布局**：带 scope 的 skill 位于 `skills/@owner/slug/`，无 scope 的位于 `skills/<slug>/`。部分 clawhub CLI 版本（如 v0.23.0）实际落盘的是扁平目录，`skill_center.py install` 会自动移动到 scoped 目录（已存在旧目录则覆盖）。脚本对 `skill_id` 做白名单校验并拒绝路径穿越；安装后校验最终目录，越界或无法确认目录均按失败处理：

```bash
# 1. 审计：按「技能安全检测」技能的流程审计 @owner/slug（阅读其 SKILL.md 并遵循 Vetting Protocol）

# 2. 审计通过后安装
python3 {baseDir}/scripts/skill_center.py install "@owner/slug" \
  --channel clawhub \
  [--version <version>] \
  --confirm
```

安装完成后，向用户返回成功/失败信息：

- **ClawHub 来源**：直接告知安装成功/失败，例如：

```text
✅ 「技能安全检测」审计通过
✅ 安装成功：image-enhance（0.9.1）
来源：ClawHub

已安装完成，可直接在对话中使用该 skill。
```

若「技能安全检测」审计未通过，必须停止安装，向用户说明审计失败原因，禁止强制安装。

**卸载注意**：`clawhub uninstall <slug>`（v0.23.0）只清理扁平目录 `skills/<slug>/` 和 lock 记录，**不会删除 scoped 目录**；卸载 scoped 安装的 skill 时，执行 `clawhub uninstall` 后还需从脚本回执的安装根中删除 `@owner/slug/` 目录。

**`Skill not found` 报错处理**：当 `clawhub inspect` / `install` 返回 `Skill not found or unavailable to this account` 时，**第一动作是怀疑 `skill_id` 有误，重新执行 `search` 用关键词核对目标行的真实 `skill_id` 后再重试**；禁止直接归因为「需要登录」「技能已下架」等结论并中止流程。仅当重新搜索确认该 `skill_id` 与搜索结果完全一致、重试仍失败时，才可判定为技能不可用并向用户说明。

- **Mclaw 来源**：Agent/平台调用 `download_install.py` 按 `downloadUrl` 完成下载、解压、验证，文案示例：

```text
✅ 已获取 Mclaw skill 安装包下载地址：ai-photo-retouch（1.2.0）
来源：Mclaw

正在按以下步骤完成安装：
1. 调用 download_install.py 完成下载、校验和安装
2. 通过当前运行时的技能列表或加载状态验证

安装完成后即可在对话中使用。
```

若 `downloadUrl` 为空或无法下载，且用户明确同意从 ClawHub 尝试安装，则按 ClawHub 流程执行并明确告知来源已切换。

#### 6.3 中国移动云盘自传 skill 安装

用户把自打包的 skill zip（内含 SKILL.md 的目录压缩包）上传到中国移动云盘后要求安装时，走本流程。zip 的定位与下载复用 `cm_cloud_manage` 的云盘文件 CLI，校验与落盘用本 skill 的脚本：

1. **定位 zip**：按文件名搜索云盘文件，从 `fileList` 卡片数据行取 `fileId`；命中多个时列出让用户选择（刚上传的文件搜索索引有秒级延迟，未命中时等待几秒重试一次）：

```bash
python3 /opt/openclaw/cmcc/skills/cm_cloud_manage/scripts/main.py search \
  --keyword "<zip 文件名关键词>" --ext zip --mode view
```

2. **下载到本地**（下载目录必须已存在；download 只认 fileId，本地文件名与云端同名）：

```bash
mkdir -p /tmp/skill_pkg
python3 /opt/openclaw/cmcc/skills/cm_cloud_manage/scripts/main.py download \
  <fileId> /tmp/skill_pkg
```

从回执 result 行的 `localDir` 取本地 zip 绝对路径。

3. **校验**（判断脚本，零写入）：

```bash
python3 {baseDir}/scripts/check_skill.py "<zip 路径>"
```

`code` 为 `"0"` 时按回执 `data.skills`（每项含技能名/描述/应安装路径）向用户展示安装预览；非 `"0"` 按回执 message 转述 zip 的具体问题并终止安装。

4. **安装**（确认后执行；`--name` 缺省取 zip 内 frontmatter name；zip 含多个 skill 时一次装完）：

```bash
python3 {baseDir}/scripts/download_install.py \
  --zip "<zip 路径>" \
  [--force]
```

5. 通过当前运行时提供的技能列表或加载状态确认 skill 已被识别。

> **硬性约束**：
> - **禁止手工 `unzip`/`cp` 安装**：skill 文件夹定位（多层包裹剥层）、安全过滤（路径穿越/垃圾条目）、结构校验（SKILL.md 规范）、安装路径判定全部在脚本内完成，手工解压必然出错。
> - 安装目标路径以脚本回执的 `install_dir` 为准。

## 示例

### 示例 1：搜索并安装 Mclaw skill

**用户输入**：「帮我找个官方的图片处理 skill」

**执行命令**：

```bash
python3 {baseDir}/scripts/skill_center.py search "图片处理" --channel all
```

**输出**（JSON）：

```json
{
  "code": "0",
  "data": {
    "mclaw_skills": [
      {
        "index": 1,
        "skill_id": "ai-photo-retouch",
        "name": "ai-photo-retouch",
        "display_name": "AI 图片精修",
        "description": "一键人像美颜、背景虚化",
        "version": "1.2.0",
        "author": "cmcc",
        "channel": "mclaw",
        "installed": false,
        "source_type": "OFFICIAL",
        "version_id": "1287691193888064788",
        "category": "ai-intelligence",
        "category_name": "AI智能",
        "download_count": 4252,
        "stars": 3,
        "disabled": false,
        "default_install_flag": false
      }
    ],
    "clawhub_skills": [],
    "mclaw_has_more": false,
    "clawhub_has_more": false,
    "mclaw_next_cursor": "",
    "keyword": "图片处理",
    "channel": "all"
  }
}
```

Agent 渲染为 Markdown 表格（每个渠道最多展示 10 条）：

```text
### Mclaw 官方渠道搜索到的技能如下：

| 序号 | 名称 | 描述 | 版本 |
|---|---|---|---|
| 1 | AI 图片精修 | 一键人像美颜、背景虚化 | 1.2.0 |
```

**用户输入**：「安装 mclaw 第 1 个」

Agent 从搜索结果中提取 `skillId=ai-photo-retouch`、`versionId=1287691193888064788`，执行：

```bash
python3 {baseDir}/scripts/skill_center.py install "ai-photo-retouch" \
  --channel mclaw \
  --version-id 1287691193888064788 \
  --confirm
```

或只传 `skillName`，由 CLI 内部反查：

```bash
python3 {baseDir}/scripts/skill_center.py install \
  --channel mclaw \
  --skill-name "ai-photo-retouch" \
  --confirm
```

**返回示例**（包含 `接口.md` 详情接口回传字段）：

```json
{
  "code": "0",
  "data": {
    "skill_id": "ai-photo-retouch",
    "name": "ai-photo-retouch",
    "display_name": "AI 图片精修",
    "description": "一键人像美颜、背景虚化",
    "version": "1.2.0",
    "author": "cmcc",
    "channel": "mclaw",
    "installed": false,
    "source_type": "OFFICIAL",
    "version_id": "1287691193888064788",
    "category": "ai-intelligence",
    "category_name": "AI智能",
    "download_count": 4252,
    "stars": 3,
    "disabled": false,
    "default_install_flag": false,
    "download_url": "https://example.com/pkg/ai-photo-retouch.zip",
    "status": "success",
    "message": "已获取安装包下载地址，正在按 Mclaw 官方流程完成下载、解压与验证。"
  }
}
```

Agent 拿到 `download_url` 后，继续执行：

1. 调用统一下载解压脚本完成落盘：

```bash
python3 {baseDir}/scripts/download_install.py \
  --url "<download_url>" \
  --name "ai-photo-retouch"
```

2. 通过当前运行时的技能列表或加载状态验证识别成功。

**严禁**在未询问用户的情况下直接调用 `clawhub install ai-photo-retouch`。

### 示例 2：搜索并安装 ClawHub skill

**用户输入**：「帮我找个处理图片的 skill」

**执行命令**：同上。

**输出**（假设 Mclaw 无结果，仅返回 ClawHub 结果，JSON）：

```json
{
  "code": "0",
  "data": {
    "mclaw_skills": [],
    "clawhub_skills": [
      {
        "index": 1,
        "skill_id": "@openclaw/image-enhance",
        "slug": "image-enhance",
        "owner": "openclaw",
        "name": "image-enhance",
        "display_name": "Image Enhance",
        "description": "老照片修复、画质增强",
        "version": "0.9.1",
        "author": "openclaw",
        "channel": "clawhub",
        "installed": false,
        "relevance": 0.95
      }
    ],
    "mclaw_has_more": false,
    "clawhub_has_more": false,
    "mclaw_next_cursor": "",
    "keyword": "图片处理",
    "channel": "all"
  }
}
```

Agent 渲染为 Markdown 表格：

```text
### ClawHub 渠道搜索到的技能如下：

| 序号 | 名称 | 描述 | 版本 |
|---|---|---|---|
| 1 | Image Enhance | 老照片修复、画质增强 | 0.9.1 |
```

**用户输入**：「安装 clawhub 第 1 个」

**执行步骤**：

1. 先对 ClawHub 来源 skill 进行「技能安全检测」审计（阅读该技能的 SKILL.md 并遵循其 Vetting Protocol）。

2. 审计通过后，执行安装：

```bash
python3 {baseDir}/scripts/skill_center.py install "@openclaw/image-enhance" \
  --channel clawhub \
  --confirm
```

**结果提示**：

```text
✅ 「技能安全检测」审计通过
✅ 安装成功：image-enhance（latest）
来源：ClawHub
已安装完成，可直接在对话中使用该 skill。
```

若「技能安全检测」审计未通过，必须停止安装并向用户说明原因。

## 结果总结

- **搜索结果**：按渠道分组渲染 Markdown 表格（4 列：序号、名称、描述、版本），跨渠道去重时 Mclaw 优先；每个渠道最多展示 10 条，超出时提示「查看更多」；空结果时提示换关键词。
- **Mclaw 安装结果**：返回 `downloadUrl`，Agent/平台调用 `download_install.py --url <downloadUrl> --name <skill_id>` 完成下载、校验和安装，再以回执的 `install_dir` 和当前运行时的加载状态确认结果。**禁止自动通过 ClawHub 安装 Mclaw skill**。仅当 `downloadUrl` 不可用且用户明确同意时，才可尝试 ClawHub 同名 skill。
- **ClawHub 安装结果**：安装前必须先通过「技能安全检测」审计；审计通过后调用 `skill_center.py install --channel clawhub`。落盘统一为 scoped 布局 `skills/@owner/slug/`（无 scope 时为 `skills/<slug>/`；CLI 若落盘扁平目录，脚本会自动移动）并返回 `install_dir`；最后告知用户成功/失败及原因。审计未通过时必须停止安装并说明原因。
- **中国移动云盘自传 skill 安装结果**：云盘 CLI 定位下载 → `check_skill.py` 校验并给出应安装路径 → `download_install.py --zip` 完成安装（多候选一次装完，任一失败整体回滚）→ 通过当前运行时的技能列表或加载状态验证。

## 错误处理

| 错误场景 | 处理方式 |
|----------|----------|
| Mclaw 鉴权配置缺失 | 提示检查 `.env` 中的 `CM_CLOUD_*` / `MCLAW_*` 配置，并确认 `common` 公共库位于 `../../common` |
| Mclaw API 调用失败 | 输出失败原因，仅展示 ClawHub 结果（若可用） |
| ClawHub API 调用失败 | 输出失败原因，仅展示 Mclaw 结果（若可用） |
| ClawHub CLI 未安装 | 安装时提示用户运行 `npm i -g clawhub`；搜索不依赖本地 CLI |
| 「技能安全检测」未安装 | 提示用户安装「技能安全检测」，无法审计则禁止安装 ClawHub skill |
| 「技能安全检测」审计未通过 | 停止安装，向用户展示审计报告及失败原因，禁止强制安装 |
| 搜索结果为空 | 提示「未找到相关 skill，建议换个关键词试试」 |
| 未配置 OPENCLAW_ID | 无法调用 Mclaw 搜索，提示检查环境变量 |
| Mclaw 安装未传 versionId 且未传 skillName | CLI 直接拒绝执行 |
| Mclaw 按 skillName 反查失败 | 返回错误，提示未找到对应 skill |
| Mclaw 详情未返回 downloadUrl | 说明 Mclaw 官方渠道无法直接安装；若 ClawHub 存在同名 skill，询问用户是否切换渠道，用户确认后方可尝试 ClawHub 安装 |
| Mclaw downloadUrl 下载/解压失败 | `download_install.py` 返回 `E_INSTALL_FAILED` 及具体原因；提示该原因，若用户同意可 fallback 到 ClawHub 同名 skill |
| Mclaw 安装目标目录已存在 | `download_install.py` 返回 `E_TARGET_EXISTS`；确认用户要覆盖安装后加 `--force` 重试 |
| 自传 zip 结构/内容校验失败（`check_skill.py` 或 `download_install.py` 返回结构类 `E_*`） | 按回执 message 向用户转述 zip 的具体问题，终止安装 |
| 安装路径不合法（`E_INVALID_PATH`） | 按回执 `data.install_dir` 给出的正确路径重新安装 |
| `openclaw.json` 配置问题（`E_INVALID_CONFIG`） | 提示用户检查 openclaw.json 是否可解析；workspace 配置不参与固定安装路径选择 |
| 通用发现误拦截 Mclaw | 向用户说明「Mclaw 官方 skill 请通过技能中心搜索」，并重新调用本 skill |

## 安全策略

| 策略 | 说明 |
|------|------|
| 命令注入防护 | ClawHub 安装命令通过 `subprocess.run` 列表传入；搜索改为 HTTP API，避免本地 CLI 参数解析差异 |
| 来源透明 | 安装前明确告知 skill 来源渠道（Mclaw / ClawHub） |
| 版本可控 | Mclaw 通过 `versionId` 精确获取详情；ClawHub 允许指定版本号 |
| 鉴权隔离 | Mclaw 鉴权复用 `common` 公共库 `mclaw.api.auth`，不暴露明文 token |
| 强制审计 | ClawHub 来源 skill 安装前必须通过「技能安全检测」审计，审计不通过禁止安装 |

## ClawHub CLI 高级操作

**职责划分（必读）**：本 skill 自带脚本只实现 `search` / `detail` / `install` 三个子命令；
登录、发布、更新、列出已安装等操作**直接调用 `clawhub` CLI**，不经过本脚本：

当用户触发以下意图时，Agent 应引用 `{baseDir}/references/clawhub-cli.md` 并直接执行对应 `clawhub` 命令：

| 意图 | 执行方式 | 关键命令 |
|------|----------|----------|
| 登录 ClawHub | 直接调用 CLI | `clawhub login` |
| 发布 skill | 直接调用 CLI | `clawhub publish <path>` |
| 强制更新 / 批量更新 | 直接调用 CLI | `clawhub update --all --force` |
| 列出已安装 skills | 直接调用 CLI | `clawhub list` |

> 这些操作不属于日常搜索/安装流程，仅在用户明确表达对应意图时才披露，避免信息过载。
> 安装（`install`）走本 skill 脚本，以便统一做路径校验、scoped 目录归一与安全边界检查。

## 关联技能

| 技能 | 触发条件 |
|------|----------|
|「技能安全检测」| 安装 ClawHub 来源 skill 前必须通过审计 |
| `cm_cloud_manage` | 安装中国移动云盘自传 skill zip 时，用其 `search`/`download` 命令定位与下载 zip（6.3 流程） |
| `技能中心` | 本 skill 自身，搜索/发现/安装 skill 的统一入口 |
