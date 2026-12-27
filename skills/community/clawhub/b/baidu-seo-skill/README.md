# 百度收录 Skill（实用增强版）

> 把「做完了但没人搜得到」的网页，变成「百度能抓、搜索能搜到」的页面。
>
> 基于百度搜索资源平台官方 `baidu-seo-skill` **v1.0.1** 改写扩展，保留官方全部能力与合规红线，补上普通人第一次用会遇到的东西。

## 这个技能解决什么问题

你用 AI（或自己手写）做了一个网页——房贷计算器、简历生成器、小游戏、产品落地页——文件在本地或已经挂到公网，但**百度搜不到**。这个技能负责：

1. **体检**：按收录视角检查页面缺什么（title、description、dateUpdate、canonical、viewport、JSON-LD、iframe 嵌套、noindex……），分 P0/P1/P2 三级；
2. **改好**：给出最小改动的修复方案，附可复制的代码，甚至一条命令自动补全；
3. **回扫子链**：把页面里所有内链抓成一份清单，人工确认后再上报，避免误报垃圾链；
4. **上报**：提交给百度 spider 抓取，返回 `accepted/rejected`，并可查看上传记录。

## 30 秒开始

```bash
# 1. 装 CLI（首次，约 3–7MB，从官方 CDN 下载并校验 sha256）
python scripts/install.py             # 全平台通用（推荐）
sh scripts/install.sh                 # 或：Linux / macOS

# 2. 体检
<CLI> check --file app/index.html --json

# 3. 自动补全 P0/P1（先预览，再落盘）
python scripts/seo_fix.py app/index.html --url https://your.site/app.html \
  --title "房贷计算器" --description "在线计算月供" --dry-run

# 4. 上报（需要你在浏览器登录百度账号，把 32 位授权码贴回来）
<CLI> login-url          # 生成登录短链
<CLI> exchange --code <授权码>
<CLI> links --file app/index.html --base https://your.site/app.html --out links.txt
<CLI> submit --page https://your.site/app.html --title "房贷计算器" --sitemap-urls-file links.txt
```

## 三种典型用法

| 你现在的情况 | 怎么做 |
|---|---|
| 页面还在本地，没上线 | 只能体检（`check`）。先补 P0，部署拿到公网 URL 后再上报 |
| 页面已在公网，想被搜到 | 完整四步：确权 → 诊断修改 → 子链确认 → 上报 |
| 只想知道页面哪里不友好 | 只跑 `check`，不需要登录、不消耗配额、不会提交任何东西 |

## 扩展脚本（本版新增）

| 脚本 | 作用 |
|---|---|
| `scripts/fetch_page.py` | 抓线上页面源码到本地，喂给只吃本地文件的 `check`；支持 `--insecure` 兜底证书问题 |
| `scripts/seo_fix.py` | 自动补齐 title/description/dateUpdate/canonical/viewport/robots/lang/JSON-LD，`--dry-run` 预览、自动 `.bak` 备份 |
| `scripts/check_batch.py` | 批量体检整个目录，输出 P0/P1/P2 汇总报告（`--json` 可接流水线） |

## 必须先知道的约束

- **每天配额**：每个百度账号主链 **5 条**、子链 **20 条**；单页 sitemap ≤500 条。
- **授权码**一次性、**10 分钟**有效；换来的 `grant_token` 30 天有效，只存你本机 `~/.baidu-seo-skill/token.json`（0600）。
- **只服务 AIGC 页面**：传统站点（企业站、博客、WordPress）走站平「普通收录」，本技能不接管；域名不在允许名单会返回 `-100031`。
- **提交 ≠ 收录 ≠ 排名**：只代表进入抓取队列，收录与分发还取决于内容质量。

## 目录结构

```
baidu-seo-skill/
├── SKILL.md                    # 主文档：流程、话术、错误自纠矩阵、红线
├── agents/baidu-seo-skill.md   # Agent 人设与 SOP
├── references/
│   ├── seo-checklist.md        # P0/P1/P2 全规则 + 逐条修复代码
│   └── api.md                  # CLI 子命令、参数、错误码、实测输出
├── scripts/
│   ├── install.py / install.sh
│   ├── fetch_page.py
│   ├── seo_fix.py
│   └── check_batch.py
├── evals/evals.json
└── plugin.json
```

## 免责与来源

- 能力由百度搜索资源平台官方单文件 CLI 提供（`https://zhanzhang.cdn.bcebos.com/skill/bin/`），本仓库不分发二进制、不修改其行为。
- 官方文档与合规要求以 [百度搜索资源平台](https://ziyuan.baidu.com/webopen/index) 为准。
