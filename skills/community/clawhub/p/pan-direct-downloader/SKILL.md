---
name: pan-direct-downloader
slug: pan-direct-downloader
displayName: 夸克/百度网盘免客户端直链下载器
summary: 不安装百度网盘/夸克网盘官方客户端，直接解析公开分享链接取 CDN 直链下载；提供约 15MB 单文件 Windows exe 图形界面、中英双语、勾选批量、暂停/继续、快照恢复、提取码自动补全、下载前体检（空间/直链/测速/预估耗时）、验收对账单、百度风控安全验证向导、磁盘空间检查、导出直链/aria2c/cURL、服务端权威摘要校验（OSS CRC64 / 百度 MD5）、连接数与全局限速、完成通知与防休眠、断点续传、自动续连、百度一键登录与 8 线程分块加速，并覆盖风控诊断。
license: MIT
description: 不安装百度网盘或夸克网盘客户端下载分享资源。覆盖夸克免登录 stoken 直链、百度登录态 sharedownload 直链、GUI 勾选批量下载、暂停/继续、恢复快照、整段文本自动识别链接与提取码、下载前体检报告、下载后验收对账单、百度安全验证自愈向导、下载前磁盘空间检查、导出直链/aria2c/cURL、服务端权威完整性校验（夸克 OSS CRC64/XZ 与百度 Content-MD5/CRC32）、最大连接数与全局限速、完成通知与防休眠、中英双语界面、断点续传与自动续连、8 路 Range 分块提速、轻量单文件 exe 打包（系统 Edge CDP 登录，无需 Playwright），以及百度 78KB/s 限速、errno=118 违规操作、errno=-20 验证码等风控诊断。本器内所有 API 与下载请求禁用自动重定向，逐跳强制官方域名白名单，禁止跳转到未授权主机；导出的 curl / aria2c 命令仅含已校验直链且已禁用自动跟随跳转（`curl` 不带 `-L`、`aria2c --max-redirect=0`），不含逐跳白名单校验。提供「体检验收版」「体检自愈版」两个差异化构建变体。当用户问「yt-dlp 能不能下百度网盘/夸克网盘」「不装网盘客户端怎么下载」「夸克分享链接怎么直连」「百度网盘下载太慢/每秒只有几十 KB」「百度 errno=118 无法下载」「百度网盘提取码自动填写」「网盘资源批量勾选下载」「网盘直链导出 aria2c/cURL 命令」「网盘下载文件完整性校验」「网盘下载前体检」「网盘下载验收报告」「download quark or baidu share without client」「baidu download errno 118」时使用。
version: 1.6.5
category: dev-programming
subCategories: [dev-script]
platforms: [Windows, WorkBuddy, Claude Code, Codex]
homepage: https://github.com/oracis/pan-direct-downloader
allowed-tools: [Bash, Read, Write]
permissions: [network:pan.quark.cn, network:drive.quark.cn, network:drive-pc.quark.cn, network:drive-h.quark.cn, network:vt.quark.cn, network:*.drive.quark.cn, network:pan.baidu.com, network:passport.baidu.com, network:*.pcs.baidu.com, network:*.baidupcs.com, network:127.0.0.1, file_write:user_selected_download_directory, file_write:baidu_profile_dir, file_write:app_state_dir, file_write:build_output_directory, env:PAN_DL_VARIANT, env:PAN_DL_LANG, shell:local_pyinstaller_or_gcc_build_only]
agent_created: true
---

# 夸克 / 百度网盘免客户端直链下载器

不安装百度网盘、夸克网盘官方客户端，也不依赖浏览器油猴脚本，直接解析分享链接拿到 CDN 直链下载。提供单文件 Windows exe（双击即用）和 Python 源码两种形态，界面支持中文 / English 实时切换。

## 工具权限范围（最小必要）

本技能是本地 Python 下载器，运行时只使用以下能力，不安装钩子、服务或计划任务，不读取其他浏览器配置：

| 能力 | 范围 | 用途 |
|---|---|---|
| 网络访问（夸克 API） | `https://pan.quark.cn`、`https://drive.quark.cn`、`https://drive-pc.quark.cn`、`https://drive-h.quark.cn`、`https://vt.quark.cn` | 读取分享页、换 `stoken`、列目录、换取直链 |
| 网络访问（夸克 CDN） | `*.drive.quark.cn`（如 `https://dl-c-sz-u.drive.quark.cn`） | 仅 HTTPS 下载用户勾选的分享文件 |
| 网络访问（百度 API） | `https://pan.baidu.com`、`https://passport.baidu.com` | 提取码校验、列目录、签名与 `sharedownload` 直链 |
| 网络访问（百度 CDN） | `https://d.pcs.baidu.com`、`*.pcs.baidu.com`、`*.baidupcs.com` | 仅 HTTPS 下载用户勾选的分享文件 |
| 本地回环 | `http://127.0.0.1`（仅系统 Edge 临时调试端口） | 读取本人扫码产生的百度登录 Cookie；不监听常驻服务，不读取其他浏览器配置 |
| 文件写入 | 用户选择的保存目录；百度登录配置目录（用户主目录下，独立 Edge 持久化配置）；应用状态目录（用户主目录下，保存运行时生成的快照与语言偏好 JSON，不随包分发）；构建输出目录（手动打包时） | 写入下载文件与未完成分片；仅由用户本人扫码产生的百度登录态；仅含链接/目录/勾选路径的快照与语言选择 |
| 本地进程 | 系统 Edge（headless / 可见登录窗口）、可选 `py -3.15 scripts/build_exe.py` | 读取或建立百度登录态；手动打包 exe 时调用固定参数列表的 PyInstaller（`shell=False`），需要时以固定参数调用本机 `gcc` 编译随包源码 `scripts/crc64_fast.c`；通过 `PAN_DL_VARIANT` 环境变量选择构建变体 |

**下载域名强制白名单（`scripts/url_guard.py`）**：所有 API 请求与下载请求均关闭自动重定向，由 `guarded_get` / `guarded_post` 在每一跳发起请求之前校验目标，仅允许上表所列官方 API / CDN 主机；协议必须为 HTTPS、端口仅 443、禁止 URL 内嵌凭据，遇非授权域名立即 `BlockedURL` 中止并提示。跨源跳转时自动剥离显式传入的敏感请求头（Cookie / Authorization 等），Cookie 容器限定在百度主域及其子域内，不会被自动附带至其它主机。非 GET API 请求（含凭据 / 表单的 POST）遇重定向直接中止，不重发请求体（避免 307/308 转发凭据）。本地回环仅允许 `http://127.0.0.1` / `http://localhost` 的 Edge CDP 端口，且禁止重定向。验证向导的打开地址也强制 `https://pan.baidu.com`。导出命令（`curl` 不带 `-L`、`aria2c --max-redirect=0`）已禁用自动跟随跳转，不会跟随白名单外的跳转目标；导出文本首行已注明该限制；直链本身在导出前已通过白名单校验。百度直链若需 302 跳转则无法用导出命令下载，应使用本器下载。

`allowed-tools` / `permissions` 仅用于声明上述预期范围，具体权限由宿主运行时决定；用户可随时限制或拒绝。

## 能力边界（先把预期说清）

| 平台 | 列目录 | 下载 | 说明 |
|---|---|---|---|
| 夸克 `https://pan.quark.cn` | 免登录 | 免登录 | 游客态换 `stoken`，公开分享直链稳定，支持 Range 断点续传 |
| 百度 `https://pan.baidu.com` | 游客态可列 | **需登录** | 需本机扫码登录；直链带账号 Cookie + Referer 请求 |

**不做的事**：不破解 SVIP、不绕过百度服务端限速或风控、不下载付费/会员专享/无权限内容。百度非 SVIP 账号受官方限速与风控约束，多线程只能突破单连接限速，突破不了账号级总限制。

## 快速开始

### 方式一：单文件 exe（推荐，Windows 双击即用）

从 GitHub Release 页面下载单文件 Windows exe（约 15MB，仅内置 Python 与 requests，登录复用系统 Edge 的 CDP 接口，不打包 Playwright 或 Node 运行时），双击运行，无需安装 Python、也无需 bat 启动器。Release 页面另附两个差异化变体：体检验收版与体检自愈版。

界面流程：
1. 直接粘贴「链接 + 提取码」整段文本（如 `https://pan.quark.cn/s/xxxxxx 提取码 1234`），自动补全 `?pwd=xxxx`；也支持带 `#list` 目录锚点或列表视图锚点的链接
2. 点「列出文件」→ 勾选/筛选/全选；下载前自动检查目标盘可用空间
3. 百度文件先点「百度登录」，在弹出的 Edge 窗口扫码或账密登录；成功自动回填并记住登录态
4. 选保存目录 → 点「开始下载」；下载中可点「暂停」，随时点「继续」从 part 分片断点接着下
5. 点「导出直链」可把已选文件导出为直链列表（aria2c 输入）、aria2c 命令或 cURL 命令（百度命令会带登录 Cookie，请勿外传）
6. 右上角「语言」下拉框可在 `中文` / `English` 之间实时切换，记住上次选择；也可用环境变量 `PAN_DL_LANG=zh|en` 或 `--lang zh|en` 指定

默认开启「自动续连」与「多线程分块加速（夸克 / 百度 8 路 Range）」，可按需关闭。底部还可设置「最大连接数（1～16）」「全局限速（KB/s，0 不限）」「完成后通知」「下载期间防止休眠」；百度风控自适应会在用户设定的连接上限内降档，不会越界。

未完成任务会保存为本地快照（应用状态目录下的运行时 JSON，只含链接、目录与勾选路径，不含 Cookie）；下次启动会提示恢复，也可随时点「恢复快照」按钮一键恢复（夸克 / 百度均支持，多个未完成任务时可选择），自动回填链接、目录与上次勾选并断点续传。

### 方式二：Python 源码

仅需 `requests`；百度一键登录复用本机 Microsoft Edge（通过 CDP 协议读取 Cookie，无需 Playwright）：

```bash
py -3.15 scripts/quark_gui.py                    # 启动 GUI
py -3.15 scripts/quark_gui.py --lang en          # 以英文界面启动
py -3.15 scripts/quark_dl.py "<夸克链接>" -l      # 仅列文件树
py -3.15 scripts/quark_dl.py "<夸克链接>" -a -o <输出目录>   # 下载全部
py -3.15 scripts/build_exe.py                    # PyInstaller 打包成单文件 exe
py -3.15 scripts/build_exe.py --variant audit --name "网盘直链下载器-体检验收版"
py -3.15 scripts/build_exe.py --variant heal  --name "网盘直链下载器-体检自愈版"
```

本机 `python` 命令可能被 WindowsApps 商店别名劫持，优先用 `py -3.15` 或绝对解释器路径。

## 核心实现与接口链

### 夸克（`scripts/quark_dl.py`）

1. `POST https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token` 用 `pwd_id` 换游客 `stoken`
2. `GET https://drive-pc.quark.cn/1/clouddrive/share/sharepage/detail` 列分享文件树
3. `GET https://drive.quark.cn/1/clouddrive/share/sharepage/rich_text/preview` 用文件 `fid` 与 `fid_token` 换公开 CDN 直链（视频文件走同前缀的 video 预览接口）
4. `Range: bytes=N-` 断点续传；直链过期自动重取

### 百度（`scripts/baidu_dl.py` + `scripts/baidu_login.py`）

1. `POST https://pan.baidu.com/share/verify` 校验提取码并取 `BDCLND`（URL 解码后作为 `sekey`）
2. `GET https://pan.baidu.com/share/list` 递归列目录（必要时先经 `GET https://pan.baidu.com/share/init`）；分享短码形如 `1xxxx`，其前导 `1` 是固定前缀，接口的 `surl` 参数不带它
3. `GET https://pan.baidu.com/share/tplconfig?surl=1+surl` 取 `sign` 与 `timestamp`
4. `POST https://pan.baidu.com/api/sharedownload` 带 `extra={"sekey": ...}` 换 `dlink`
5. 下载 `dlink` 必须带**百度登录态 Cookie + Referer + 百度 UA**，否则 403

登录态持久化在百度登录配置目录（独立 Edge 持久化配置，含账号凭据，仅存本机、不上传、不与其他站点共享）。Chrome 运行时独占锁住 Cookie 库，因此改用系统 Edge。`scripts/baidu_login.py` 用标准库实现最小 WebSocket/CDP 客户端，调用 CDP 的 `Storage` 域 `getCookies` 方法读取 Cookie：`saved_cookie_header()` 启动无界面 Edge 打开该本地配置目录读取登录态，不弹出可见窗口、不抓取新凭据；新登录需由用户本人调用 `launch_login()` 在可见 Edge 窗口扫码。exe 打包时配置目录位于 exe 同目录（不可写时回退用户主目录下的应用状态目录），因此登录态在源码与 exe 之间通用。

### 链接识别与导出（`scripts/share_utils.py` + `scripts/quark_gui.py`）

`normalize_share_text()` 从任意粘贴文本识别夸克 / 百度分享链接与 4 位提取码（支持 `提取码：xxxx`、`密码是 xxxx`、`access code: xxxx`、独立 token 等写法），自动补全 `?pwd=` 并保留 `#` 锚点。`remaining_bytes()` + `free_space()` 在下载前按已完成文件与 part 分片计算净剩余字节并检查目标盘可用空间。导出功能通过 `get_direct_url()` 取直链，支持直链列表、aria2c（`-c -x8 -s8 --max-redirect=0 --header=...`）与 cURL（`-C - -H ...`，不带 `-L`）三种格式，可复制或保存为 txt；导出命令均禁用自动跟随跳转。

### 完整性校验、限速与通知（`scripts/crc64_utils.py`、`scripts/crc64_fast.c`、`scripts/notify_utils.py`、`scripts/share_utils.py`）

下载响应头中提取服务端权威摘要：夸克 CDN 返回 `x-oss-hash-crc64ecma`（阿里云 OSS 的 CRC64/XZ，反射多项式 `0xC96C5795D7870F42`、init/xorout 全 1，与官方 `crcmod.mkCrcFun(0x142F0E1EBA9EA3693, initCrc=0, xorOut=0xffffffffffffffff, rev=True)` 等价），百度 PCS 返回 `Content-MD5` / `ETag` 与 `x-bs-meta-crc32`。整文件落盘前核对摘要：通过记「校验通过」；不匹配则删除损坏 part 分片并重新下载；无法取得或计算摘要时明确记为「未验证」（界面日志与验收对账单均为独立状态 `verify_ok=None`，不冒报通过），仅按大小完成。输出目录中已存在且大小一致的文件也必须先复核：用首字节 Range 请求读取响应头取得服务端摘要并与本地文件比对，一致才记为已跳过且已校验；不一致则删除旧文件重新下载；取不到摘要或无法计算时记为未验证跳过，不计入校验通过。CRC64 通过构建时由 `scripts/crc64_fast.c` 编译生成的本地 DLL（slice-by-8，约 890 MB/s；构建产物、不随技能包分发）计算，无该 DLL 时回退纯 Python 查表（小文件）。

`RateLimiter` 以虚拟时钟为多线程共享的全局限速器（写入前按字节数分配时间片，等待期间可被取消打断）；「最大连接数」作为并发天花板，百度风控自适应只在其内降档。`SleepGuard` 通过 Windows `SetThreadExecutionState` 在下载期间防休眠，完成时用右下角轻量浮窗通知替代阻塞式弹窗（可关闭并回退到模态框）。

### 下载前体检、验收对账单与风控自愈（`scripts/precheck.py`、`scripts/verify_report.py`、`scripts/variant.py`、`scripts/baidu_login.py`）

- **下载前体检（两版共有）**：列目录后自动执行 ≤256KB、最多 8s 的 Range 探针，检查净剩余字节与目标盘空间、直链可用性、实测吞吐与预计耗时，给出「可下 / 建议降档 / 暂不建议下载」结论和推荐连接数；也可点「下载前体检」手动复检。探针有单调时钟总 deadline（连接 + 跳转 + 响应头 + 正文合计 ≤8s），超时或用户取消时主动关闭底层响应（socket）并等后台 worker 真正退出后才返回，不会在后台残留读取。
- **验收对账单（`--variant audit`）**：`ReportRecorder` 在下载结束生成一份验收报告文本文件（文件名以 verification_report 开头），逐文件记录字节数、服务端权威摘要、本地实测值与判定，可存档或交付核对。
- **百度风控自愈向导（`--variant heal`）**：`launch_verify_wizard()` 在 `errno=-20` 时用系统 Edge CDP 打开百度安全验证页，等用户本人完成后回读新 Cookie（GUI 提供「我已验证，继续下载」兜底确认），复位风控并从 part 分片断点续传；不代过验证码、不绕过风控。
- 构建变体通过 PyInstaller 运行时钩子设置 `PAN_DL_VARIANT=audit|heal`，源码直接运行默认 `all`（三项全开）。

### 国际化（`scripts/i18n.py`）

zh/en 各 187 条词条、格式占位符严格一致；语言优先级 `PAN_DL_LANG` > 应用状态目录中的语言偏好设置 > Windows UI 语言 / locale > 中文；后端中文诊断在英文模式下映射成英文并归一化全角标点。切换语言时重建界面并保留链接、Cookie、保存目录、勾选、登录态与日志。

## 限速与风控诊断

### 百度每秒只有 78KB/s

实测 `https://d.pcs.baidu.com` 响应头含 `Accept-Ranges: bytes`、`206 Partial Content`，同一文件单连接可跑 734～1276 KB/s，8 路 Range 并发可跑 1147～1625 KB/s（约 1.3～1.6 倍）。因此几十 KB/s 通常是百度对非 SVIP 的单连接限速或账号/文件级风控降速，不是线路或文件损坏。

GUI 的「多线程分块加速」（夸克 / 百度均支持）把剩余字节切成 2MB 块，8 线程独立写同一 part 分片的不同偏移；失败时只保留连续已完成前缀并截断空洞，保证断点续传文件完整；若服务端忽略 Range 返回 200，自动回退单线程覆盖重写。

### `errno=118：违规操作，无法下载`

`sharedownload` 的动态风控，同一文件、同一账号、同一参数会在 118 与成功之间波动。处理：`get_direct_url` 刷新 `tplconfig` 签名后低频重试（最多 2 轮，间隔 2s），失败则交给自动续连的退避重试；不要高频轰炸接口。

### `errno=-20：验证码输入错误，请重试`

账号级安全验证风控。立即停止重试，提示用户本人在浏览器登录 `https://pan.baidu.com` 完成一次安全验证，再刷新登录态重试。

### 持续拒绝直链

若反复 118 或 403 且返回 `error_code` 31360、31361 或 31064，正规出路是用户自行把分享文件转存到自己的网盘后从个人网盘下载，或开通 SVIP；本工具不提供绕过手段。

## 已知限制

- 百度直链有有效期（约 10 分钟），自动续连每轮重新取直链并按 part 分片续传，最多 200 轮、连续 6 轮无进展自动停止。
- 百度非 SVIP 的账号级限速与风控无法靠客户端消除；多线程只提升单连接带宽利用率。
- 官方客户端专属功能（在线解压、秒传、转存管理）不在本工具范围内。
- 仅处理用户有权访问的公开分享；登录态由用户本人扫码产生并仅保存在本机。

## 防骗声明与免责声明

- **永久免费开源（MIT）**：无会员、无付费版、无广告、无内嵌推广、无第三方解析中转。任何收费售卖、要求付费解锁、带广告弹窗的「网盘直链下载器」均非官方版本，属二次打包或倒卖，请立即退款并向平台举报。唯一官方渠道为 `https://github.com/oracis/pan-direct-downloader` 及其 Release 页面提供的可执行附件。
- **合规边界**：仅供个人学习、技术交流与合法下载自己有权访问的文件，禁止商用；不破解会员限速、不绕过付费权限；不存储、不上传、不分发任何文件内容；内容版权归原权利人所有。
- **平台与风险**：与夸克网盘、百度网盘无任何关联或合作；解析基于公开分享接口，可能随平台调整失效；第三方访问可能触发风控或账号限制（尤其百度网盘），后果自负。登录态仅存本机，导出的 aria2c / cURL 命令可能含 Cookie，请勿外传。
- 软件按「现状」提供，无明示或默示担保。完整条款见仓库 `DISCLAIMER.md`；GUI 右上角「关于 / 声明」可随时查看中英双语版本。
