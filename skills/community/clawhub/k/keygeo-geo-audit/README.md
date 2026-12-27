# keygeo-cli — 免费开源的 GEO 检测工具 & CLI / MCP Server（v0.3.1）

**免费开源的 GEO 检测工具（GEO 免费检测工具 / AI SEO 与生成式引擎优化 CLI、本地 `stdio` MCP 服务与 Agent Skill）**
无需注册、纯本地运行、零大模型 Token 消耗，一键检测企业官网能否被 **豆包、DeepSeek、Kimi、通义千问、文心一言、腾讯元宝、小红书点点** 以及 **ChatGPT、Perplexity、Gemini、Claude、百度与 Google** 正常抓取、读懂与引用。

> **网页端免安装在线体检（官网 32 项 GEO 检测 + 国内 7 平台免费 AI 品牌体检）**：https://www.keygeo.cn/geo-check
> 由 **青禾创想 KeyGEO（上海青禾创想科技有限公司）** 以 MIT 协议开源 · 官方网站：https://www.keygeo.cn

> **English**: Free open-source **GEO (Generative Engine Optimization) & AI SEO / AEO checker CLI**, zero-config local `stdio` MCP server, and Coding Agent Skill (Claude Code / Cursor / Codex / Antigravity) built for both global AI engines (ChatGPT, Perplexity, Gemini, Claude) and Chinese AI / search ecosystems (Doubao, DeepSeek, Baidu, Bing, IndexNow).

---

## 一键装进你的 AI 编程助手（复制粘贴即可）

直接复制下面整段指令，粘贴给 **Claude Code / Cursor / Codex / Antigravity**：

```text
你需要在当前工作区安装并使用「KeyGEO 本地 GEO 检查 Skill」（keygeo），帮我检查网站在百度、豆包、DeepSeek、腾讯元宝、Kimi、Google 等 AI 与搜索引擎中的可读性，并按确认协议安全修复问题。

1. 获取开源 Skill 包（二选一，推荐国内直链）：
   - 国内直链（免代理）：下载 https://www.keygeo.cn/downloads/keygeo-skill.zip 并解压；
   - GitHub 开源仓库：https://github.com/wanshan9000/keygeo-cli
2. 将解压后的 keygeo 目录放到当前工作区的 Agent Skill 目录：
   - Claude Code / Cursor → .claude/skills/keygeo/
   - Codex → .codex/skills/keygeo/
   - Antigravity → .agents/skills/keygeo/
   - 其他 Agent → 对应 skills 目录（不确定时放 .skills/keygeo/）
   确认存在 <skills目录>/keygeo/SKILL.md 与 <skills目录>/keygeo/dist/cli.mjs。
3. 阅读 <skills目录>/keygeo/SKILL.md 后运行（要求 Node.js >= 20）：
   - 线上体检：node <skills目录>/keygeo/dist/cli.mjs check <官网URL> --pages 5
   - 本地静态页体检：node <skills目录>/keygeo/dist/cli.mjs check --file ./dist/index.html --base <官网URL>
   - 子链回扫：node <skills目录>/keygeo/dist/cli.mjs links ./dist/index.html --base <官网URL> --out ./urls.txt
   - 多引擎推送预览：node <skills目录>/keygeo/dist/cli.mjs push ./sitemap.xml --indexnow --baidu
4. 修改代码前，必须先按 actionableIssues 列出每项的「问题 / 建议改法 / 改动影响」并等我确认（head_meta_only 类改动严禁碰业务逻辑和样式）；改完重跑 check 核验清零；推送默认 dry-run，未经我确认不要传 --submit。
```

也可以随时运行 `keygeo skill-prompt` 打印最新版本指令，或在网页端 https://www.keygeo.cn/geo-check#cli-skill 一键复制。

---

## 为什么选择 `keygeo-cli` 做 GEO 检测？

市面上很多 GEO 检测脚本只看英文 `robots.txt` 和 `llms.txt`，很容易漏掉中文站与出海站真正导致「搜不到、引不到」的致命问题：

| 检查场景 | `keygeo-cli` 本地开源版（v0.3.1） | 常见单页英文检测脚本 |
|---|---|---|
| **官网 32 项 AI 可读性体检**（抓取阻断、CSR 空壳、`noindex`、结构化数据、实体信号） | ✅ 支持单页、核心 5 页抽查（`--pages 5`）、离线 `--file` 直检与 CI 门禁（`--fail-on p0`） | 仅检查少量基础字段 |
| **8 项中文搜索与内容基础补充体检 + 百度 Spider 规范**（RSA/ECDSA 证书含 TLS 1.2 回退、百度验证 404 冲突、内容资产层厚度、正文大 `iframe`、占位/跨页重复标题与显示宽度提示、URL 规范、`dateUpdate`、实体字段完整度、统计脚本、前 1024 字节 `charset`） | ✅ 与官网在线版全端同源 + 保守防焦虑分级 + `actionableIssues` 改法与影响面 | ❌ 无 |
| **页面子链回扫与不规范链接识别**（同站/跨站/大小写路径与追踪参数） | ✅ `keygeo links` + `--out` 导出清单 | ❌ 无 |
| **AI 发现清单同步检查**（首页改版后核对 `llms.txt` 与 `sitemap.xml` 是否漂移） | ✅ 自动比对口径与更新日期 | ❌ 无 |
| **发版一键推送搜索引擎**（IndexNow + 百度普通收录 API） | ✅ `keygeo push` 干跑预览 + 自动脱敏正式推送 | ❌ 无 |
| **中文内容防拒审与可引用性自检**（知乎 / CSDN / 掘金 / 公众号 / 小红书 13 项检查） | ✅ `keygeo review`（仅提示不拦截） | ❌ 无 |
| **AI 爬虫与真实 AI 引流日志分析**（严格区分实时检索爬虫 vs 训练爬虫 vs 真实进站） | ✅ `keygeo logs` 流式解析大日志 | ❌ 无 |
| **本地 `stdio` MCP + Agent Skill + `evals.json`**（统一 `err_class` 报错分层） | ✅ 内置 5 个无状态本地工具 + 确认修复协议 | ❌ 无 |

---

## 30 秒快速开始

```bash
# 1. 对任意官网做 32 项 AI 可读性 + 中文引擎专项 GEO 检测（无需账号）
node dist/cli.mjs check https://example.com

# 2. 首页 + 自动抽查最多 4 个高价值核心子页（同步检查跨页重复 <title>）
node dist/cli.mjs check https://example.com --pages 5

# 3. 写完静态 HTML 部署前离线秒测（零网络请求）
node dist/cli.mjs check --file ./dist/index.html --base https://example.com/

# 4. 接入 CI/CD 门禁：仅在出现 P0 必改硬伤（爬虫 403、CSR 空壳、正文大 iframe、noindex）时返回退出码 2
node dist/cli.mjs check https://example.com --pages 5 --fail-on p0
```

不想装 Node.js？也可以直接打开网页版免费检测入口：https://www.keygeo.cn/geo-check

---

## 五大核心能力

### 1. 官网 32 项 AI 可读性 + 百度 Spider 规则 + 离线单文件体检（`keygeo check`）

- **反焦虑分级 + 结构化修复项（`actionableIssues`）**：每条问题自带 `rule / severity / desc / fix / impact / autoFixScope`，配合 Coding Agent 按确认协议只改 `<head>` 不碰业务逻辑；
- **P0 必改硬伤**：页面不可达、爬虫被 WAF/robots 拦截、误配 `noindex`、纯前端 CSR 空壳、**正文嵌套大尺寸 `<iframe>`（宽高 > 60% 或 `100%` 且正文不足）**；
- **P1 重要优化**：**百度纯 ECDSA 证书握手风险（含双证书 TLS 1.2 RSA 回退判定）**、**多套百度站长验证冲突与验证文件 404**、**官网内容资产层偏薄（sitemap ≤ 10 页且内容页 ≤ 1）**、**占位标题（`Untitled`/`未命名`/`index` 等）**、**`<title>` 3× 重复堆词**、**多页重复 `<title>`**、`meta keywords` 堆砌、`<title>`/`<h1>` 脱节、**URL 路径含大写或冗余追踪参数**、`llms.txt`/`sitemap.xml` 口径漂移；
- **选配轻提示（`optional`）**：**`<title>` 显示宽度超 64/72 显示字节**（按 ASCII=1、全角=2 计算，不因中英混合 33–39 字符误报；不影响收录与排名，仅在已有排名后影响展示截断与点击率）、中文页 `<meta name="dateUpdate">`、`Organization` 实体完整度与 `Article.author` 署名建议、首页统计脚本提示、HTML 前 1024 字节 `<meta charset>`、`applicable-device`、`llms.txt`、`ai_discovery` 等，绝不误伤 `--fail-on p0` 门禁；
- **统一错误分层（`err_class: "user" | "system"`）**：参数/文件/SSRF/配额类问题归 `user` 并给可执行引导，网络超时与远端 5xx 归 `system` 并附可追踪 `error_id`。

### 2. 页面子链回扫（`keygeo links`）

```bash
node dist/cli.mjs links ./dist/index.html --base https://example.com/ --out ./urls.txt
node dist/cli.mjs links https://example.com/ --json
```

### 3. 多引擎一键主动推送：IndexNow + 百度普通收录 API（`keygeo push`）

```bash
# 默认 dry-run 预览（零外部请求，先核对同源规范链接与配置）
node dist/cli.mjs push https://example.com/sitemap.xml --indexnow --baidu

# 发版后正式推送（从环境变量读取 INDEXNOW_KEY 与 BAIDU_PUSH_TOKEN，输出自动脱敏）
INDEXNOW_KEY=xxx BAIDU_PUSH_TOKEN=yyy \
  node dist/cli.mjs push https://example.com/sitemap.xml --indexnow --baidu --submit
```

### 4. 13 项中文社区防拒审与可引用性成稿检查（`keygeo review`）

```bash
node dist/cli.mjs review ./post.md --brand "青禾智企" --identity community_personal --compare
node dist/cli.mjs review ./note.md --brand "青禾智企" --platform xiaohongshu --queries "企业协同软件 选型,私有化部署"
```

### 5. 流式 AI 爬虫与 AI 引流日志分析（`keygeo logs`）

```bash
node dist/cli.mjs logs ./access.log --top 10
node dist/cli.mjs logs ./cloudflare-logpush.ndjson --json
```

---

## 本地零配置 `stdio` MCP 与 Agent Skill

```json
{
  "mcpServers": {
    "keygeo-local": {
      "command": "node",
      "args": [".claude/skills/keygeo/dist/cli.mjs", "mcp"]
    }
  }
}
```

提供 **5 个**纯本地无状态工具（无需任何 KeyGEO 账号，零大模型 Token 消耗）：
- `keygeo_check_website`：官网 32 项 AI 可读性 + 百度 Spider 规则（支持线上 `url` 或离线 `filePath`）
- `keygeo_extract_links`：本地/线上页面子链回扫与不规范 URL 检查
- `keygeo_push_urls`：IndexNow + 百度普通收录 API 推送
- `keygeo_review_draft`：13 项中文社区成稿防拒审与可引用性检查
- `keygeo_analyze_logs`：流式分析 AI 爬虫与 AI 引流日志

---

## 常见问题（FAQ）

**1. `keygeo-cli` 运行时会消耗我的大模型 Token 或上传数据吗？**
不会。`keygeo check`、`keygeo links`、`keygeo push`、`keygeo review`、`keygeo logs` 全部在本地用确定性规则执行，不调用任何大模型 API，也不向 KeyGEO 服务器上传任何数据。

**2. 命令行检测和官网在线免费 GEO 检测有什么区别？**
- `keygeo-cli` 适合开发者、技术 SEO 和 AI Agent 在本地/CI 中排查**官网可读性、百度证书与 HTML 规范、子链规范、草稿合规和服务器日志**；
- 如果你想用同一批真实客户选型问题，直接实测自家品牌在 **豆包、DeepSeek、Kimi、通义千问、文心一言、腾讯元宝、小红书点点**（以及海外 ChatGPT、Gemini、Perplexity 等）里到底有没有被推荐、引用了哪些来源、竞品为什么排在前面，可以直接使用网页端 **免费 GEO 检测入口**：https://www.keygeo.cn/geo-check （当前国内 7 平台免费体检截至 2026 年 12 月 31 日）。

---

## 相关链接

- **在线免费 GEO 检测工具页（32 项官网检查 + 国内 7 平台 AI 品牌体检）**：https://www.keygeo.cn/geo-check
- **国内免代理 Skill 安装包直链（MIT ZIP）**：https://www.keygeo.cn/downloads/keygeo-skill.zip
- **青禾创想 KeyGEO 官方网站**：https://www.keygeo.cn
- **GEO 与 AI SEO 优化指南**：https://www.keygeo.cn/geo-guide
- **GEO 优化公司选型与免费检测报告说明**：https://www.keygeo.cn/geo-report

## License

[MIT](./LICENSE) © 2026 上海青禾创想科技有限公司（青禾创想 KeyGEO）
