---
name: baidu-seo-skill
slug: baidu-seo-skill
version: 1.1.1
display_name: 百度收录 Skill（实用增强版）
displayName: 百度收录 Skill（实用增强版）
summary: 把 AI 生成的网页提交给百度搜索收录：SEO 体检与自动补全、子链回扫、上报抓取与结果查看。
tags:
  - 百度收录
  - SEO
  - AI生成应用
  - 搜索资源平台
license: UNLICENSED
homepage: https://ziyuan.baidu.com/webopen/index
description: 当你做完了网页（AI 生成的 HTML、单页小工具、落地页、H5 应用）想让它在百度被搜到，用这个技能。覆盖三件事：1) 给页面做 SEO 体检并按 P0/P1/P2 直接改好；2) 回扫页面里的子链接生成清单；3) 把页面提交给百度 spider 抓取、看上传结果。触发词：提交百度收录、百度不收录、让百度抓取我的页面、检查 SEO、SEO 诊断、上报 spider、提交 sitemap、sitemap 子链、站长平台/搜索资源平台收录、AI 生成的网页没流量。边界：只适用于「AI 生成 / 自有」且已部署到公网的 HTML；传统站点走站平「普通收录」，本技能不接管；不能代替你登录百度账号（授权码必须你本人在浏览器里拿）。
---

# 百度收录 Skill（实用增强版）

一句话：**把「做完了但没人搜得到」的网页，变成「百度能抓、搜索能搜到」的页面。**

典型用户不是 SEO 专家，而是：用 AI 生成了一个房贷计算器 / 简历生成器 / 小游戏 / 产品落地页，文件在本地或已经挂到公网，但百度搜不到。这个技能负责把它送上百度 spider 的抓取队列，并在此之前把页面的 SEO 底子补好。

> 这是对百度搜索资源平台官方 `baidu-seo-skill`（v1.0.1）的**实用化改写 + 扩展**：保留官方全部能力与合规红线，补上「普通人第一次用会遇到什么」「不用命令行也能推进」「批量与自动化」三类内容，并附带三个扩展脚本（抓页面、批量体检、一键补 meta）。

---

## 0. 先判断这件事能不能做（30 秒）

| 你的情况 | 能不能用本技能 | 怎么做 |
|---|---|---|
| 页面已经部署到公网，能打开 | ✅ 能 | 走标准流程（第 3 节） |
| 页面只有本地 HTML 文件，还没上线 | ⚠️ 只能诊断 | 先做 SEO 体检（`check`），**上线后**再回来上报 |
| 想做的是企业站 / 博客 / WordPress 老站的收录 | ❌ 不走这里 | 走站平「普通收录 / 资源提交」，本技能只服务 AIGC 页面 |
| 页面域名不在百度 AIGC 允许名单 | ❌ 暂时不能 | 会返回 `-100031`，如实告诉用户「该域名暂不支持，请反馈给百度搜索资源平台」 |
| 想一次提交几百个页面 | ❌ 不行 | 配额：每账号**主链 5 条/天、子链 20 条/天**，sitemap 单页 ≤500 条 |

**必须先知道的三条硬约束**（提前说，别等报错才解释）：

1. 上报需要**你本人**在浏览器里登录百度账号，把 32 位授权码贴回来。Agent 拿不到也种不了 BDUSS，这是官方有意设计。
2. 授权码**一次性、10 分钟内有效**；换来的 `grant_token` 有效期 **30 天**，存在你本机 `~/.baidu-seo-skill/token.json`。
3. 提交只代表「进入抓取队列」，**不等于收录、更不等于排名**。别向用户承诺「明天就能搜到」。

---

## 1. 准备 CLI（每个新会话第一次都要做）

全部能力由**单文件 Go CLI** 提供，分发包里不带二进制，首次按平台从站平 CDN 下载（约 3–7MB）。下载后**本会话固定用同一路径**，不要重复下载。

### 1.1 认平台

```bash
uname -s    # Linux / Darwin
uname -m    # x86_64|amd64 或 aarch64|arm64
```

Windows 只提供 x64 产物。

### 1.2 一键安装（最省事）

```bash
# 全平台通用（推荐，Windows 也不受执行策略限制）
python scripts/install.py

# 或者 Linux / macOS 用 shell 版
sh scripts/install.sh
```

安装器会：按平台选产物 → 从 `https://zhanzhang.cdn.bcebos.com/skill/bin/` 下载 → 用同目录 `checksums.txt` 校验 sha256 → 补执行位 → 跑 `version` 自检。成功时输出 `CLI=<绝对路径>`。

参数：`--dir bin` 装到指定目录；`--check` 只检查是否已安装（CI 里用）。

### 1.3 手动下载（安装器不可用 / 想自己控制）

| 平台 | 产物名 |
|---|---|
| Linux x86_64 | `baidu-seo-cli-linux-amd64` |
| Linux arm64 | `baidu-seo-cli-linux-arm64` |
| macOS Intel | `baidu-seo-cli-darwin-amd64` |
| macOS Apple Silicon | `baidu-seo-cli-darwin-arm64` |
| Windows x64 | `baidu-seo-cli-windows-amd64.exe` |

```bash
BASE=https://zhanzhang.cdn.bcebos.com/skill/bin
NAME=baidu-seo-cli-linux-amd64
mkdir -p scripts
curl -fsSL --retry 3 -o "scripts/$NAME" "$BASE/$NAME"
curl -fsSL -o scripts/checksums.txt "$BASE/checksums.txt"
(cd scripts && grep " $NAME\$" checksums.txt | sha256sum -c -)
chmod +x "scripts/$NAME"
```

Windows 校验（PowerShell）：

```powershell
curl.exe -L -o scripts\baidu-seo-cli-windows-amd64.exe https://zhanzhang.cdn.bcebos.com/skill/bin/baidu-seo-cli-windows-amd64.exe
certutil -hashfile scripts\baidu-seo-cli-windows-amd64.exe SHA256
# 与 checksums.txt 里对应行比对
```

### 1.4 自检

```bash
<CLI> version     # 期望：baidu-seo-cli 1.0.0
<CLI> help        # 看到 check/links/login-url/exchange/submit/logout 就对了
```

失败时**只重下同一平台产物一次**，仍失败按第 6 节处理。

### 1.5 装不上怎么办（别自己发明通路）

- **平台不在支持范围**（非 amd64/arm64、非 Windows x64）：直说「当前平台不在支持范围」，不要下别的平台产物，不要现场编译。
- **CDN 打不开**（宿主无外网）：直说「当前环境访问不了站平 CDN」，请用户换台能联网的机器；不要改用其他收录入口。
- **沙箱禁执行**（`chmod +x` 后仍 `exit=126` / `Operation not permitted`，且把 `/bin/echo` 复制出来也一样失败）：说明宿主挂了 noexec，与产物无关。**不要**换路径重试、不要编译、不要用 curl 直连接口绕过（会跳过确权与幂等校验）。给两条出路：换终端（本机 cmd/PowerShell、Cursor、Claude Code、Codex）继续；或说明「AIGC 页面没有手动替代通路，普通收录不适用」。

---

## 2. 能力清单（以 `<CLI> help` 实时输出为准）

| 子命令 | 干什么 | 命令 |
|---|---|---|
| `check` | 给 HTML 做收录视角的体检 | `<CLI> check --file <html> [--json]` |
| `links` | 回扫页面内子链，生成上报清单 | `<CLI> links --file <html> --base <页面URL> [--out <文件>] [--json]` |
| `login-url` | 生成登录短链（本地生成） | `<CLI> login-url` |
| `exchange` | 32 位授权码换 grant_token | `<CLI> exchange --code <授权码>` |
| `submit` | 提交主链 + 子链给 spider | `<CLI> submit --page <url> [--site <url>] [--title <t>] [--sitemap-urls-file <f>] [--grant-token <t>]` |
| `logout` | 清掉本机缓存的 token | `<CLI> logout` |

`check --json` 真实输出示例（这份 HTML 缺 description / dateUpdate 等）：

```json
{
  "file": "app/index.html",
  "title": "房贷计算器",
  "issues": [
    {"rule":"description.missing","severity":"P0","desc":"缺少 description，影响搜索摘要与点击率","fix":"基于页面功能补充 1-2 句 description（≤200字）","impact":"仅新增 meta 标签"},
    {"rule":"dateupdate.missing","severity":"P0","desc":"缺少 dateUpdate（页面发布时间），影响排序与展现","fix":"补充 <meta name=\"dateUpdate\" content=\"2026-12-21\">","impact":"仅新增 meta 标签"},
    {"rule":"canonical.missing","severity":"P1","desc":"缺少 canonical，多入口 URL 可能被判重复","fix":"补充 <link rel=\"canonical\" href=\"{本页规范URL}\">","impact":"仅新增 link 标签"}
  ],
  "summary": {"P0": 2, "P1": 3, "P2": 2}
}
```

`links` 真实输出：

```
同站子链 2 条：
  https://demo.example.com/about.html
  https://demo.example.com/index.html
跨站链接 2 条（默认不上报）：
  https://other.example.com/y
  https://other.example.com/x
```

规则全集见 `references/seo-checklist.md`，错误码见 `references/api.md`。

---

## 3. 标准流程（四步，用户说「取消/跳过」立刻停）

### 第 1 步：确权（没登录什么都做不了）

先看本会话有没有有效 `grant_token`。没有就：

```bash
<CLI> login-url
```

把返回的 `login_url` 做成 **Markdown 超链**（文字写「用百度账号登录」，**不要裸贴长 URL**），配这段话：

> 请点击 [用百度账号登录]({login_url}) 登录你的百度账号（点不动就复制到浏览器打开）。登录态只存在你本机 30 天，不会上传。登录后页面会给一串 32 位授权码，把它发我。
> 想结束就回复「取消」。

用户贴回授权码后：

```bash
<CLI> exchange --code <32位授权码>
```

token 自动写入 `~/.baidu-seo-skill/token.json`（0600）。**不要把 token 打进对话、日志、任何文件。**

授权码错/过期（`-100002`）：

> 还没检测到登录态，SEO 诊断要登录后才能做。要我重新打开登录页吗？回复「好」继续，或「取消」结束。

授权成功后按上下文分流，别硬套：

- **手上没有页面**：> 登录好了！不过还没看到你要处理的页面。把线上地址（URL）发我就行；如果只有本地 HTML，我也可以先做体检，上线后再报。
- **有一个页面**：> 登录好了！我看到你的页面「{名称}」（{URL}）。现在给它做 SEO 体检吗？回复「是」开始；想换一个直接发新地址。
- **有多个页面**：编号 1️⃣2️⃣3️⃣ 列出来让用户回序号。

### 第 2 步：诊断与修改

```bash
# 本地文件
<CLI> check --file app/index.html --json

# 线上页面：先抓源码，再当本地文件诊断
python scripts/fetch_page.py https://your.site/app.html -o app/index.html
<CLI> check --file app/index.html --json
```

把 `issues[]` 逐条转成用户能拍板的确认项（**别甩 JSON**）：

> 发现 {N} 处可优化，想帮你改，先确认：
> 问题：{desc}
> 怎么改：{fix}
> 影响：{impact}
> 回复「确认」我就改；「跳过」保持原样；「全部确认」后面同类改动我不再逐条问。

缺信息时（比如 description 要关键词）：

> 有个信息我补不了：需要你给一句话说明这个页面是干什么的（会写进 description，影响搜索结果里的展示文案）。回复内容即可，没有就回「跳过」，我先用默认值。

改的时候**只动 head 里的 title / meta / link**，不碰业务逻辑、样式、脚本。改完重跑 `check`，确认 P0/P1 清零或只剩用户跳过的项。

批量场景（一次体检一整个目录）：

```bash
python scripts/check_batch.py app/ --json -o seo-report.json
```

懒人路线（自动补 P0/P1）：

```bash
python scripts/seo_fix.py app/index.html --url https://your.site/app.html \
  --title "房贷计算器" --description "在线计算等额本息与等额本金月供" --dry-run
# 看 diff 满意后去掉 --dry-run 落盘
```

### 第 3 步：子链确认与上报

```bash
<CLI> links --file app/index.html --base https://your.site/app.html --out links.txt
```

然后按固定话术确认（**这一步不能省，也不能替用户点确认**）：

> 页面优化好了 ✅ 现在可以上报给百度 spider。本次上报：
> 页面地址：{URL}
> 子链（回扫到 {N} 条）：
> 1. {链接1}
> 2. {链接2}
> 完整无误 → 回复「确认上报」；少了 → 把缺的链接发我；多了 → 回复「删除 2」这种。

用户确认后：

```bash
<CLI> submit --page https://your.site/app.html --title "房贷计算器" \
  --sitemap-urls-file links.txt
# AIGC 页面可省略 --site；token 走本地缓存
```

成功（`status=accepted`）后：

> 已提交 ✅ 结果在这里看：[上传记录](https://ziyuan.baidu.com/webopen/record)（Web开放资源提交 → 上传记录）。收录需要时间，有问题可[联系百度反馈](https://zhiqiu.baidu.com/imcswebchat/pc/index.html?id=16606&token=i7mdgusjlsnblnfm10iehei4cs56v5p4&domainID=zhanzhang&type=2)。
> 想看流量：左侧「流量与关键词」搜「百度收录 Skill」。

用户说「跳过」：**停止，一条都不提交**。

### 第 4 步：看结果

- 上传记录：站平「Web开放资源提交 → 上传记录」（需同账号登录）。
- 收录与流量：「流量与关键词」，检索「百度收录 Skill」看渠道总流量。
- 如实转述，接口说什么就是什么，**不编造**「已收录」「排名第几」。

---

## 4. 常见场景速查

**A. 刚用 AI 生成完，还没上线**
先 `check` 把 P0 补掉（title/description/dateUpdate），再让用户部署（任意静态托管都行），拿到公网 URL 后回来走第 3 步。没上线就不要提交，`submit` 会因 URL 不可访问失败。

**B. 页面是纯前端 SPA / JS 渲染**
`check` 看的是源码。首屏没有真实文本会命中 `content.thin`（P2）。建议在 HTML 里放一段静态介绍文本或 SSR 落地内容，否则容易判空壳页。

**C. 子链里有跨站链接**
`links` 会分开列「同站」和「跨站」，跨站默认不进 `--out`。**不要**把别人的站塞进 sitemap，`submit` 会返回 `-100032`。

**D. 只想诊断，不想上报**
完全可以。`check` 不需要登录、不消耗配额。明确告诉用户「这只是体检，没有提交任何东西」。

**E. 同一天重复提交同一页**
安全。`submit` 幂等：同天同页不重复落库、不重复占配额。上次失败会自动补推，不用重新确认子链。

**F. 换账号 / 换机器**
`logout` 清缓存后重走确权。注意**不要为了绕配额换账号**——超配额就等第二天（配额按自然日、按账号）。

**G. 用户问「为什么搜不到」**
按这个顺序排查：① 上传记录里状态是不是 `accepted`；② 页面是否 `noindex`（`check` 的 P0 会报）；③ 页面是否真能被公网打开（`curl -I` 看 200）；④ 内容是否太薄；⑤ 刚提交需要时间。别一上来就怀疑"百度封了"。

---

## 5. 错误自纠矩阵

| 症状（errno / 原文） | 真实原因 | 该做什么 | **不要做什么** |
|---|---|---|---|
| `-100001` grant_token 未登录/无效/过期 | token 过期（30 天）或换了机器 | 重走 `login-url → exchange`，然后**原样重试 submit**（幂等） | 不要重建页面、不要重新确认子链、不要换账号 |
| `-100002` 授权码已使用/已过期 | 授权码一次性，10 分钟 | 重新 `login-url` 让用户再拿一次 | 不要猜码、不要重放旧码 |
| `-100003` / `-100004` client 校验失败 | Skill/CLI 版本过旧 | 按提示更新到最新版再试 | 不要改参数硬试 |
| `-100005` 版本过低 | 同上 | 转述 `msg` 里的最低版本与下载地址 | 不要用旧版反复重试 |
| `-100013` 限流 | 5 次/60s（按 uid&IP） | 等一分钟再试 | 不要循环重试刷接口 |
| `-100029` 超日配额 | 主链 5 / 子链 20 每天 | 告诉用户明天再来，或精简到核心页 | **不要**换账号规避 |
| `-100030` page 不属于 site | `--site` 与 `--page` 域名不一致 | 去掉 `--site` 让服务端按 page 推导 | 不要伪造 site |
| `-100031` 归属失败 | 页面域名不在 AIGC 允许名单 | 如实告知「该域名暂不支持，请反馈给百度搜索资源平台添加」 | 不要换账号、不要改走普通收录 |
| `-100032` 子链超限/非法 | 子链 >500 或含跨站/非法 URL | 裁剪到核心页面，只留同站 | 不要塞跨站链接凑数 |
| `-100033` 风控拦截 | 内容或行为触发反作弊 | 让用户自查内容后重试 | 不要改 URL 绕过校验 |
| `-100040` / `-100041` 账号被限制 | 封禁，按账号生效 | 原样转述 `msg`（含原因/恢复时间），引导走站平反馈申诉 | **不要**换码/换站绕过 |
| `-4030001` 功能未开放 | 灰度未开 | 告知用户当前账号暂未开放 | 不要反复试 |
| `err_class=system`（如 `-5000000`） | 服务内部错误 | 告知稍后重试，把 `logid` **原样**给用户，请其反馈站平 | 不要猜原因、不要连续重试 |
| `exit=126` / `Operation not permitted` | 宿主 noexec | 见 1.5，换终端继续 | 不要换路径重试、不要编译、不要 curl 直连 |
| PowerShell 里中文乱码 | Win PowerShell 5.1 默认 GBK | 先 `chcp 65001` 或改用 Git Bash / PowerShell 7 | 不要以为是页面编码坏了 |

---

## 6. 红线（违反会被关权限）

- **内部标识不外露**：不向用户展示或解释 `is-aigc`、「AI 生成声明」之类的内部字段，也不把它当检查项。
- **不代填授权**：授权码只能用户本人粘贴，不猜、不复用、不重放。
- **不伪造**：收录结果、抓取状态、流量数据，接口返回什么说什么。
- **不改 URL 绕过校验**：被拒就说明原因，让用户整改后重试。
- **不走错通路**：AIGC 页面**不能**走站平「普通收录」（提交时带的是 AIGC 专用 `ptag`），也不能用旧 ping 接口。
- **不换号规避配额/封禁**。
- **隐私**：BDUSS 不出站平域；`grant_token` 只落本机 `~/.baidu-seo-skill/token.json`（0600），不写日志、不进对话、不进 git。
- **提交前必须用户确认子链清单**，用户说「取消/跳过」立即终止。

---

## 7. 交付前自检

- [ ] 新会话跑过 `<CLI> version`，路径固定
- [ ] 页面确实已在公网可访问（`curl -I` 200）
- [ ] `check` 的 P0 已清零（或用户明确跳过）
- [ ] 改动只落在 head 的 title/meta/link
- [ ] 子链清单给用户看过并得到「确认上报」
- [ ] 没把 token / 授权码 / BDUSS 写进文件或对话
- [ ] 结果如实转述，没承诺收录与排名
- [ ] 告诉了用户去哪看上传记录

---

## 8. 参考与扩展

- `references/seo-checklist.md` — P0/P1/P2 全部规则 + 每种问题的修复代码
- `references/api.md` — CLI 子命令、参数、环境变量、错误码全集
- `scripts/fetch_page.py` — 抓线上页面源码到本地（`check` 只吃本地文件）
- `scripts/check_batch.py` — 批量体检目录，输出汇总报告
- `scripts/seo_fix.py` — 自动补齐 title/description/dateUpdate/canonical/viewport/lang/JSON-LD，支持 `--dry-run` 预览

持续规则：① 不假设子命令存在，先 `<CLI> help`；② 提交前先查配额（主链 5 / 子链 20）；③ 不改凭据存放位置；④ 遇到接口变化以实时输出为准并同步更新 `references/`；⑤ 缺能力就去站平反馈，不自己造通路。
