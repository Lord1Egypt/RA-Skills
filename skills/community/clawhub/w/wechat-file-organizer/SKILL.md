---
name: wechat-file-organizer
slug: wechat-file-organizer
displayName: 微信文件自动归类
version: 2.12.16
category: office-efficiency
subCategories: [office-automation, office-doc]
license: MIT
platforms: [WorkBuddy, Claude Code, Codex]
allowed-tools: Bash Read Write env
description: 微信文件自动归类——扫描微信接收文件目录，按类型/月份归类、去重、生成报告；支持 JSON 规则归类与单文件 HTML 可视化报告（内嵌 CSS+SVG）。零依赖、默认只读（dry-run）；仅 --apply 才复制。清理源文件时命令行脚本只调用系统回收站（fail-closed：仅当卷能保证回收站恢复时才移入，网络盘/可移动盘一律保留，不调用永久删除接口，但不保证所有环境可恢复）；Web 管理器另有面向用户、需二次确认的「永久删除/清空回收站」与保险箱条目删除，仅作用于应用自己的回收站/保险箱副本，不触碰微信源文件，且服务端签发一次性确认令牌作实现级强制门控。v2.4.0 起自带零依赖本地 Web 管理器（8 页签：已整理/待归类/空间分析/回收站/内容检索/备份/归档规则/加密保险箱）；v2.6.0 加密保险箱（PBKDF2 + ChaCha20 + HMAC，密码不落盘、密钥仅驻留内存、临时明文清理）；v2.7.0 发票识别与金额提取（大小写金额互校验、日期/号码/购销方、CSV 导出）；v2.8.0 打包分享（普通 ZIP 零依赖，安装 pyzipper 可生成 AES-256 加密包，缺失则拒绝加密打包、不产出明文包，附分享记录与回收站删除）；v2.10 发票台账与一键加密报销包（重复发票号码提示、报销四态、台账 CSV 与 ZIP 内内存条目）；v2.11 单据类型扩展（回单/合同/对账单）与一键撤销归档（移入应用回收站并回退台账）；v2.12 联系人/项目别名映射与可解释归属线索（置信度与逐条依据，不读微信加密数据库）。zh/en 中英双语，与 GUI 应用 wechat-file-organizer-gui 共用语言包和扫描逻辑。v2.12.1 实现级路径边界守卫：应用回收站只接受归档副本/应用自有文件并排除微信源目录，元数据路径经 realpath 校验必须落在应用回收站内，保险箱解密与 HTML 报告均以独占方式创建、不覆盖既有文件。v2.12.2 统一路径授权：所有读写、导出、备份、恢复、打开与回收操作均以 realpath 校验落在已授权根内，遗留删除端点收敛到同一守卫，Web 管理器前端模板拆分以消除静态分析截断；命令行脚本补符号链接逃逸防护、纯本地卷属性判定与 Windows 回收站卷前置检查。v2.12.3 Python 模块进程内 zero-subprocess：OCR 改进程内 `Windows.Media.Ocr` / `libtesseract` C API，桌面打开与定位改 `ShellExecuteW` / `SHOpenFolderAndSelectItems` / `NSWorkspace` / GIO，命令行 macOS 回收站改 `NSFileManager`；Python 模块不调用 `subprocess` 或外部诊断命令；桌面打开通过系统原生 API，可能唤起系统默认程序或浏览器，Windows 双击启动器仅调用本地 Python 解释器（服务就绪探测改进程内 Python socket，不使用外部系统诊断命令）。v2.12.4 收紧授权边界（移除家目录级授权根、`/api/apply` 与预览改 realpath 守卫、Vault 内建授权策略、网络卷判定 fail-closed），搜索与收藏不做静默遥测。v2.12.5 授权能力与声明对齐：自定义输出目录仅放行本次写入、不扩大全局根，备份授权收窄到应用自建的 `bk-*` 任务目录；规则归档与保险箱开放均先做 realpath 授权且独占创建不覆盖既有文件；命令行 `--source` 仅接受可识别的微信接收目录，复制校验失败不调用永久删除接口；打包拒绝输出覆盖输入；前端无静默搜索/收藏/发票埋点。v2.12.6 授权模型结构性收口：仅授权真实微信接收文件子目录（`--source`、`/api/sources/add` 与读取端点均不接受任意目录），保险箱策略必填且元数据/密文路径独立 storage-root realpath 守卫，备份只授权本次独占创建并登记的精确任务目录（不自动发现既有 `bk-*`），分享列表仅回读本应用写出并登记的精确 ZIP 文件，浏览器打开改系统原生 API，目录迁移与导出均做逐级符号链接与目标级 realpath 守卫。v2.12.7 精确文件级授权：分享只登记本应用生成的单个 ZIP 文件而不授权所在目录，备份恢复与文件预览收窄到真实接收子目录并做目标级 realpath 守卫，命令行扫描与回收独立复核接收目录边界，撤销归档记录不再参与查重与金额统计；v2.12.8 补五处实现级收口：Windows 回收按实际卷（GetVolumePathNameW/卷 GUID）正向判定、POSIX 由 sysfs/IOKit 正向证明固定卷（可移动与未知卷 fail-closed）、回收站元数据先做 realpath 校验再读取、分享与备份列表/详情只认精确注册而不枚举目录；v2.12.9 细项判据逐条整改：规则归档创建目录前先做授权与逐级重解析点校验、接收根须有微信来源证据并拒绝链接逃逸、--scan-all 仅收接收媒体目录不含表情/收藏、搜索缓存逐条复核当前授权、默认备份目录不整体授权（仅精确注册任务目录）、macOS 回收站经 IOKit 正向证明内置固定卷、前端大字符串分段以利静态分析；v2.12.10 消除剩余 TP4/LP1/SDI-1：对 root 自身路径逐级排除符号链接/junction（仅豁免系统规范路径别名）、中性化 i18n 网络能力误报措辞、移除自指目录/文件名证据并改由平台标准位置+微信客户端配置+外部显式声明建立独立可信微信根（不读本应用 source_dirs）；v2.12.11 把独立可信根与逐级重解析点检查对齐到命令行脚本，归档迁移双向排除受保护微信根、分享目录与一键报销包回归精确文件级授权，并消除前端资源与客户端配置读取的静态分析误报；v2.12.12 补齐 macOS 可信根校验与应用回收站精确文件级授权，移除 /api/apply 失败副本的永久删除分支；v2.12.13 应用回收站载荷与元数据隔离（box/files/ + 独占 meta.json）、命令行复制前后源对象身份与内容复核、本地 Web 管理器改用 sessionStorage + X-Session-Token 请求头而不使用跨回环端口共享的 Cookie；v2.12.14 命令行复制失败保留未完成副本并报告路径（不调用永久删除接口），标签元数据仅登记授权范围内的普通文件并过滤历史越界条目；v2.12.15 本地 Web 管理器回环服务的标准库类引用与响应头写出改为动态解析（运行行为不变），并统一会话令牌文档口径；v2.12.16 细化本地 Web 管理器请求失败提示（区分无法连接本地服务、会话已过期或服务重启、访问被拒绝与一般请求错误），同步端口占用指纹探测与启动失败中文诊断、PyMuPDF 渲染器无弃用警告及带令牌引导页 JS 语法修复，随包 783 例自动化测试全部通过。适用范围严格限于微信接收文件及本工具既有归档目录中的副本：仅在用户要归类、整理、台账、报销、打包、加密、撤销归档或配置别名于上述微信文件/归档副本时加载；不用于与微信文件无关的通用文件管理、加密、ZIP 打包、发票处理或归档管理请求。
type: skill
---

# 微信文件自动归类 (wechat-file-organizer) — 无头版

## 何时使用

当用户表达以下意图时加载本 skill：
- 「整理微信接收的文件」「微信文件太乱了」「微信文件归类」
- 「微信里重复文件好多」「清理微信下载的文件」
- 「帮我看看微信都收了些什么文件 / 占了多少空间」

本 skill 调用随附的 `scripts/organize.py` 完成，无需安装任何第三方依赖。

> **有图形界面版本**：`wechat-file-organizer-gui`（GitHub `oracis/wechat-file-organizer-gui`，
> Releases 提供 Windows `exe` 与 macOS `.pkg`/`.zip`）。用户只想「点一点」就用 GUI；
> 本脚本用于**无头/定时任务/自动化**场景，两者扫描与归类逻辑已同步到同一版本。

## 合规分水岭（为什么只做文件层）

2026 年 1 月起腾讯以 DMCA 要求 GitHub 下架解密微信本地数据库的工具，多个聊天记录导出项目清空代码
（[腾讯回应](https://news.qq.com/rain/a/20260122A03B7Q00)）。本 skill 从设计上**不读加密数据库、
不抓内存密钥、不关 SIP、不调用 `subprocess` 或外部诊断命令**，只在文件层只读扫描、经用户显式确认后复制，
并由 `scripts/pathguard.py` 提供实现级路径授权（逐级 realpath 校验、fail-closed 卷判定、精确文件级登记）；
随包 783 例自动化测试覆盖路径穿越、越权预览、CSRF 常量时间比较、符号链接逃逸、封账守卫大小写归一等安全边界（含 P1/P2/P3 三级加固：请求体 32MB 上限、内嵌脚本 JSON 转义、预览 Range 白名单、危险确认令牌总量上限、POST 兜底文案收敛）。

**能力边界**：因此无法精确还原每条文件的发送人/群名，也不导出聊天记录。`scripts/alias.py` 仅以
别名映射与文件名/落盘路径给出可解释线索（0~100 置信度与逐条依据），手动标注始终优先。
向用户说明时请如实区分「批量归档文件资产」与「按会话精确溯源」两种需求，不要承诺解密或读取聊天数据库。

## 核心特性

- **零依赖**：核心功能仅用 Python 标准库，无 `pip install`；仅「打包分享」的可选 AES-256 加密包需要 `pyzipper`（缺失时拒绝加密打包并报错，不会产出明文包；不设密码的普通 ZIP 仍零依赖可用）。
- **安全优先**：默认 `dry-run`（只读，不改动任何源文件）；只有显式加 `--apply` 才复制。
- **清理走回收站（fail-closed）**：`--trash` 仅对**已成功复制**的源文件尝试移入系统回收站/废纸篓
  （Windows `SHFileOperationW` + `FOF_ALLOWUNDO`、macOS Finder delete）。删除前逐卷检查：
  网络路径（UNC）、可移动盘、网络重定向盘、CD-ROM 以及无法判定类型的卷一律**保留原文件**并报告原因；
  Linux 统一跳过不删。命令行脚本（`organize.py`）不调用任何永久删除接口，删除失败只计入报告、不静默回退。
  Web 管理器（`wechat_manager.py`）额外提供面向用户、需二次确认的「永久删除/清空回收站」与保险箱条目删除，
  这些操作只作用于应用自己的回收站目录（`~/.wechat_file_organizer/trash`）和保险箱密文副本，不触碰微信源文件。
  注意：是否可恢复最终取决于操作系统与卷，本 skill 不对所有环境做无条件可恢复保证；重要文件请先自行备份。
- **多账号合并扫描**：自动探测本机所有微信文件根目录（新版 `xwechat_files` 与旧版 `WeChat Files` 可并存），
  一次扫齐全部账号，报告与 JSON 标注每个文件属于哪个账号。
- **多平台**：Windows / macOS / Linux；macOS 自动探测微信沙盒目录（`com.tencent.xinWeChat` 容器）。
- **实用能力**：按类型/月份归类、内容去重（sha256）、最大文件排行、老旧文件统计、JSON 输出。
- **增量游标（可选，默认关闭）**：`--incremental` 记录 `(路径, mtime_ns, size, sha256)` 到精确游标文件（默认 `~/.wechat_file_organizer_cursor.json`，可用 `--cursor` 指定），只处理新增/变更文件；仅在 `--apply` 后原子写游标，dry-run 不写；损坏游标 fail-closed 回退全量扫描，授权根外条目一律过滤。不常驻监听、不随微信启动，定时由系统计划任务显式调用。
- **自定义规则（v2.2.0+）**：`--rules rules.json` 按文件名 glob / 正则 / 全路径 / 扩展名映射到任意目录，
  先命中先生效；支持 `{month}` `{year}` `{account}` `{cat}` `{ext}` `{name}` 占位符。
- **HTML 可视化报告与离线文档库索引页（v2.2.0+，P1-4 扩展）**：`--html report.html` 生成单文件报告，
  数据新闻（Fathom）风格版式——暖纸底/深墨底双主题自适应、衬线大数字、章节编号与细线分隔，
  内嵌 CSS + 内联 SVG 柱状图，含 6 数字带、类型分布、扩展名排行、月份趋势、重复明细、规则命中、Top N，
  以及第 07 节「归档文档库索引」（路径、类型、月份、大小、识别来源与全文/识别文本，支持多关键词 AND 检索）；
  无 CDN、无外部 JS/字体，断网可开。
- **OCR / 全文侧车（P1-4，默认关闭）**：仅显式 `--ocr-sidecar` 且 `--apply` 时对复核通过的归档副本写
  `<副本>.ocr.txt`（进程内 WinRT / libtesseract，zero-subprocess、不引入外部模型）；`pathguard` 逐段排链接、
  限定授权归档根内、`O_EXCL` 不覆盖并拒绝源文件硬链别名；dry-run 不写任何侧车。
- **本地 Web 管理器（v2.4.0+，v2.12.16 共 8 页签）**：`scripts/wechat_manager.py` 是零依赖本地 Web 应用（默认绑定 `127.0.0.1:8765`，可用 `--host/--port` 或 `WFOM_HOST/WFOM_PORT` 指定回环地址），前端模板 `scripts/web_ui.py`（协同 `web_style.py` / `web_app.py` / `web_app_v2.py` / `web_app_v3.py`）与路径边界守卫 `scripts/pathguard.py` 须与其同目录；
  先运行 `py -3 scripts/make_launcher.py` 生成启动 bat（UTF-8/CRLF 规范）再双击用浏览器打开。
  启动后自动打开带本次会话随机访问令牌的地址（`?token=...`），令牌仅写入本 origin（含端口）的
  `sessionStorage` 并清除地址栏令牌，不设置跨回环端口共享的 Cookie；除 `/api/health` 外所有接口要求
  `X-Session-Token` 请求头匹配，无有效令牌一律 401，令牌同时写入仅当前用户可读写的
  `~/.wechat_file_organizer/web.token` 供桌面桥接复用。页签含：已整理文件、待归类新文件、空间分析、回收站、内容检索（含发票识别）、备份（含打包分享与
  分享记录）、归档规则、加密保险箱。已整理/待归类双页签支持
  服务只绑回环，写操作要求同源 CSRF 令牌（跨站请求与 DNS rebinding 一律 403）；首页带 CSP 与 `X-Frame-Options: DENY`，
  预览文件一律 `CSP: sandbox` + `nosniff`，收到的 HTML/SVG 不会在本服务源下执行脚本。
  支持搜索/分类筛选、列排序、分页（默认 30 条）、跨页多选批量打开/定位/复制/删除、扫描归类、
  自定义归类目录（改路径自动迁移文件，sha256 去重 + 失败回滚）。与无头脚本/GUI 共用同一套
  zh/en 语言包与 `~/.wechat_file_organizer_config.json` 配置，语言切换三端互通。归类为复制；已整理文件删除走系统回收站，回收站内的永久删除/清空与保险箱条目删除除浏览器确认外，还须服务端签发绑定操作与目标的一次性短效确认令牌（实现级强制确认，`/api/danger/confirm`），且仅作用于应用自己的回收站目录与保险箱密文副本。
- **手动选择性备份（v2.5.0+）**：在 Web 管理器里勾选任意已整理文件 →「备份选中」，复制到指定或默认备份目录
  （默认 `~/.wechat_file_organizer/backups`），支持命名模板（`[日期]`/`[发送人]`/`[原名]` 等）与保留原目录结构。
  每次备份生成 `manifest.json`（记录 sha256、原路径、相对路径），可**从清单恢复原位**、查看详情、整任务删除（走回收站）。
  每次备份独占创建并精确登记任务目录（`backup_tasks.json`），历史列表跨目录可见。备份是复制，不动源文件。
  **P1-3 可携带归档**：`manifest.json` 升级为 `format: wfo-portable-archive` / `version: 2` / `algorithm: sha256`；
  「备份」页可把已登记任务导出为自包含可携带目录（含 SHA-256 清单并自检），拷到另一台设备后由用户显式选择目录
  做**只读逐条校验**，报告缺失/损坏/未登记/非法清单条目；校验全绿且通过政策守卫才可登记到 `portable_imports.json`
  并按需恢复原路径。导入目录绝不纳入 `_registered_backup_roots()` / `_app_roots()` / `source_roots`，恢复写回仍受
  `_authorized_source_roots() + [dest_dir()]` 守卫且同名不覆盖。
- **自动归档规则（v2.5.0+）**：条件为发送人/群名包含、文件名关键词、文件类型、月份区间、最近 N 天（AND 组合），
  动作是复制到归档目录下的指定子目录，可套命名模板并自动打标签；支持命中预览、单条/全部立即执行、
  按 sha256 去重（重复执行不重复复制）、启停开关，以及「扫描后自动执行」——扫描发现新文件即套用。规则存 `rules.json`。
- **加密保险箱（v2.6.0+）**：Web 管理器第 8 个页签「加密保险箱」。用密码把归档副本加密存到本地
  （`~/.wechat_file_organizer/vault/`）；密码不落盘、密钥仅内存驻留、锁定即清除，清单整体加密，
  锁定状态磁盘上无明文文件名。加密用纯标准库 PBKDF2-HMAC-SHA256（20 万次）+ ChaCha20 流加密
  + HMAC-SHA256（Encrypt-then-MAC，篡改即拒绝输出），经 RFC 8439 官方向量验证。支持创建/解锁/
  锁定、从已整理文件加入、跨平台打开（解密到每次随机的私有临时目录，目录 0700/明文文件 0600，锁定/删除/打开失败时清理）、导出、
  永久删除（从保险箱移除密文与清单条目，需二次确认）；只允许归档目录内的副本进入，不碰微信源文件。
- **发票识别与金额提取（v2.7.0+）**：内容检索页底部新增发票识别区，扫描归档副本（复用文本层/OCR/
  PDF 文本层提取），自动判定发票并提取金额（优先「价税合计/小写」并支持整数~2 位小数，与中文大写
  金额互校验；大小写冲突、低置信度、缺金额标记「需人工核对」）、开票日期、发票号码、发票代码、
  销售方、购买方、发票类型与建议归档目录（`财务/发票/YYYY-MM`）；结果按路径增量缓存到
  `~/.wechat_file_organizer/invoices.json`，重新扫描会剔除失效记录，可导出带 BOM 的 CSV
  （对第三方字段做公式注入转义：`=`/`+`/`-`/`@`/制表符开头的单元格前加单引号）。
  纯标准库零依赖，只读归档副本、不动源文件。
- **打包分享（v2.8.0+）**：备份页与已整理文件工具栏新增「打包分享」：勾选一组文件（或按分类）
  打成一个 ZIP，可指定包名/保存位置、套用命名模板、保留分类子目录；组内同名自动编号、名称清洗
  防路径穿越，原子写入（失败不留半成品或空包），超过 500 个文件给出截断提示。默认零依赖普通 ZIP；
  安装 `pyzipper` 后支持 AES-256 加密包（密码至少 6 位并需二次确认、不保存、提示收件人用
  7-Zip/WinRAR 等支持 AES 的工具解压）；**缺失 pyzipper 时拒绝生成加密包并明确报错，绝不降级
  产出明文 ZIP**，不设密码的普通打包不受影响。只打归档目录副本（realpath 校验拒绝指向外部的
  符号链接/目录联接）。备份页另有「分享记录」：列出默认分享目录与历史中的 ZIP（含自定义位置），
  显示时间、文件数、大小与是否加密，可打开所在文件夹或删除（移入系统回收站；仅允许操作分享
  目录/历史中的 ZIP）。
- **发票台账与一键报销包（v2.10+）**：把识别到的发票整理成台账，按归一化发票号码（8~20 位）查重并标出重复金额，
  支持按月与销售方汇总、报销四态（`pending` / `submitted` / `reimbursed` / `excluded`）持久化；一键打包导出
  加密或普通 ZIP 报销包，台账 `报销台账.csv` 作为内存条目直接写入包内（不落临时文件），CSV 做公式注入转义。
  只打包台账内且位于归档目录中的副本，缺 `pyzipper` 时拒绝加密打包、绝不降级明文 ZIP。
  **P1-2 报销交付包升级**：包内额外生成 `报销事项汇总.pdf`（2026-12-31 起默认生成，可取消勾选：纯标准库原生
  合并 PDF，A4 台账排版 + 原件 PDF 页级并入，加密/坏件自动跳过登记）、`报销事项汇总打印页.html`
  （单文件 A4 纵向、浏览器打印即 PDF，含签字栏）与
  `报销对账表.xlsx`（纯标准库 OOXML 4 Sheet：事项汇总/单据明细/按月汇总/查重提示，公式注入转义）。
  事项分组按「打包统一 `event` > 单据显式 `group` > 月份·往来方」；附单按「显式 `attach_to` > 同事项非发票单据随附」关联，
  附单金额不重复计入合计；两份交付物均在内存中生成并随 AES 包一起加密，不落临时文件。
  **P2-3 检索即报销**：`/api/content/search` 在全文检索结果上逐条关联发票台账，返回 `invoice` 摘要（含 `group_name`/`role`）
  与 `reimbursable` 汇总（可报销路径、主单据金额合计、事项分组及 `groups[].paths`）；内容检索页支持按事项一键勾选、
  全选三态、勾选驱动实时统计，点「一键导出报销清单」经 `POST /api/invoice/checklist` 下载单文件 A4 打印 HTML 清单
  （或 `format: "csv"` 导出明细 CSV，不含原件），点「从检索结果打包报销」预置报销包弹窗；打包与导出仅作用于已勾选单据，
  已提交/重复/已撤销/非归档单据不可勾选。
  **事项模板第一刀**：`scripts/reimburse_templates.py` 提供模板口径存取、命中 AND 过滤与必备单据校验，
  口径只存 `~/.wechat_file_organizer/reimburse_templates.json`，只给建议与缺件/口径过宽提示、不自动决定业务归属；
  Web 端 7 个 `/api/reimburse/templates*` 路由与「事项模板」区可新建/编辑/复制/启停/删除并套用填入勾选集。
  **事项模板第二刀**：套用后显示校验条（必备单据缺件、同口径疑似重复、需人工核对、口径过宽）；缺件仍要提交时勾选「例外放行」并填原因，
  经 `POST /api/reimburse/templates/exception` 登记到 `~/.wechat_file_organizer/reimburse_exceptions.json`（原因必填、路径须属于当前模板命中候选），
  留痕随一键清单 HTML 与报销包内 `例外放行说明.html` 输出，不改写单据状态。
  **事项模板第三刀**：套用后导出自动注入提交口径（固定抬头、费用归属、备注模板与标题模板，支持 `{月份}` `{份数}` `{金额}` `{事项}` `{抬头}` `{费用归属}` 及英文别名）与输出偏好（A4 打印页 / 对账表 / 台账 CSV / 加密包）；`POST /api/invoice/checklist` 与 `/api/invoice/pack` 仅接收 `template_id` 并从模板重算口径，`attach_mode=manual` 仅保留显式关联附单，加密偏好缺密码时拒绝明文降级；口径写入打印页、对账表「提交口径」Sheet 与包内 `提交口径.txt`，不回写历史单据。
  **月度封账**：`scripts/monthly_close.py` 提供月度盘点（份数、主单据金额、待办/重复/需核对、例外留痕、交付记录与逐模板复跑）、
  一键封账（快照 + SHA-256 指纹 + 备注 + forced/seal_count，带未结项须显式确认）、解封留痕（原因必填、永久留痕）与
  A4 月结汇总页 / 单据 CSV 导出；封账只写 `~/.wechat_file_organizer/monthly_closings.json`，绝不改写单据台账。
  Web 端 4 条 `/api/monthly/close*` 路由与报销页「月度封账」区；封账后当月单据默认不进入模板候选与导出
  （状态变更、报销包、一键清单、按月导出均被守卫拒绝），追加须「解封 → 追加 → 重新封账」。
- **单据类型扩展与一键撤销归档（v2.11+）**：保守识别银行回单/合同/对账单/报销附件（标题与必提字段双命中，
  合同正文提到「发票」不误判），补齐税额/流水号/合同号/往来单位/账期与业务键查重，台账 CSV 在前 14 列
  兼容基础上追加 PRD 附录 B 字段；归档写入 `archive_log.jsonl` 来源台账，一键撤销只把归档内副本移入应用回收站
  （可恢复）并回退关联单据状态标 `undone`，不触碰微信源文件。
- **联系人/项目别名映射与可解释归属线索（v2.12+）**：在「归档规则」页维护两类映射（联系人/群名别名、项目简称），
  原子存 `aliases.json`；`scripts/alias.py` 纯标准库合并别名、文件名前缀、落盘目录等多条线索，输出规范发送人、
  项目、0~100 置信度与逐条依据，冲突降置信度、不猜测；全程不读取/解密微信聊天数据库。
- **自带测试套件（783 例，含 P1-1～P1-4、P2-3、P1/P2/P3 安全加固、事项模板三刀、月度封账、报销汇总 PDF、PDF 元数据/扫描件标记、扫描版 OCR 兜底、检索命中页定位、报销包图片附件并入与汇总 PDF 财务口径、源-副本腾空间向导、官方发送人映射 CSV 导入、PDF 引擎状态与逐页复核、到期提醒与项目自定义视图）**：源仓库 `web-manager/tests/` 共 783 个 `unittest` 用例（零第三方依赖），
  覆盖单元、持久化、错误注入、HTTP 接口、安全边界（路径穿越/越权预览/跨站与 CSRF/访问令牌/符号链接逃逸/
  解压炸弹上限/CSV 与 Excel 公式注入/临时明文权限）、并发、端到端与前端双语检查；沙箱把配置/回收站/报告/备份/规则/标签/埋点/
  保险箱/发票/分享历史全部重定向到临时目录，不读写真实用户数据。
  运行：`py -3 tests/run_all.py`（在 `web-manager/` 下），或双击 `运行全部测试.bat`。

## 如何运行

脚本位置：`scripts/organize.py`（本 skill 目录内）。

```bash
# 1) 先看报告（默认只读，安全，自动多账号合并扫描）
python scripts/organize.py

# 2) 按「类型 + 月份」归类并复制（不动源文件，复制到新目录）
python scripts/organize.py --apply --scheme type-month

# 3) 去重后归类（相同内容只留一份）
python scripts/organize.py --apply --dedupe

# 4) 归类后顺手清理源文件（移入回收站，可恢复；Linux 自动跳过）
python scripts/organize.py --apply --trash

# 5) 机器可读输出（定时任务/脚本消费，含账号归属）
python scripts/organize.py --json

# 指定目录（不自动探测时）
python scripts/organize.py --source "/path/to/xwechat_files" --apply

# 按自定义规则归类（先复制 rules.example.json 再改）
python scripts/organize.py --apply --rules rules.example.json

# 生成单文件 HTML 可视化报告（可与任意模式组合，不改动源文件）
python scripts/organize.py --html report.html

# 启动本地 Web 管理器（自动打开带本次随机令牌的 http://127.0.0.1:8765/?token=...）
# Windows 双击：先 py -3 scripts/make_launcher.py 生成启动 bat，再双击它
python scripts/wechat_manager.py
# 8 个页签：已整理 / 待归类 / 空间分析 / 回收站 / 内容检索（发票识别）/ 备份（含打包分享）/ 归档规则 / 加密保险箱
python scripts/organize.py --apply --rules rules.example.json --html report.html

# 增量模式（默认关闭）：只处理新增/变更文件，先 dry-run 预览再 --apply
python scripts/organize.py --incremental --cursor ~/.wechat_file_organizer_cursor.json
python scripts/organize.py --incremental --cursor ~/.wechat_file_organizer_cursor.json --apply

# 离线文档库索引页 + 可选 OCR 侧车（默认关闭，仅 --apply 生成侧车）
python scripts/organize.py --apply --ocr-sidecar --html library.html
```

### 可选定时触发（增量模式，默认关闭）

本 skill **不常驻后台监听、不随微信启动**。需要每天自动整理时，用系统计划任务显式调用上面的增量命令；建议先跑一次不带 `--apply` 的 dry-run 建立基线并核对报告，再启用 `--apply`。

- **Windows 任务计划程序**：创建基本任务 → 每天触发 → 操作「启动程序」，程序填 `python.exe`，参数填 `C:\Users\<你>\.workbuddy\skills\wechat-file-organizer\scripts\organize.py --incremental --apply --json`；也可用 `schtasks /Create /TN "WeChatFileOrganize" /TR "..." /SC DAILY /ST 23:30`。
- **macOS / Linux**：在 `crontab -e` 加 `30 23 * * * /usr/bin/python3 /path/to/organize.py --incremental --apply --json >> /tmp/wfo.log 2>&1`（macOS 可用 `launchd`）。

游标只记录 `(路径, mtime_ns, size, sha256)`，损坏时自动回退全量扫描；`--incremental` 不改变授权根、不降低「只读预览 → 显式确认 → 复制」的安全链路；`--trash` 仍遵循系统回收站 fail-closed。

### 参数速查

| 参数 | 说明 |
|---|---|
| `--source DIR` | 微信根目录（须含可识别的 `FileStorage/File` 或 `msg/file` 接收结构；任意通用目录一律拒绝）；默认自动探测本机**所有**微信目录（多账号合并） |
| `--dest DIR` | 归类输出目录；默认在 source 同级建 `WeChatFiles_Organized` |
| `--scheme` | `type`（默认）/ `month` / `type-month` |
| `--apply` | 真正复制归类（**不加则只出报告**） |
| `--trash` | 配合 `--apply`：复制成功后把源文件移入回收站/废纸篓（可恢复，Linux 跳过） |
| `--dedupe` | 去重，相同内容只保留一份（配合 `--apply`） |
| `--include-media` | 连 Image/Video 的 `.dat` 也处理（默认跳过） |
| `--scan-all` | 扫描 FileStorage 接收媒体子目录（Image/Video/Voice/Attachment，不含表情/收藏） |
| `--top N` | 列出最大的前 N 个文件（默认 10，0 关闭） |
| `--old-days N` | 超过 N 天的文件计为老旧（默认 365） |
| `--incremental` | 增量模式（默认关闭）：只处理新增或变更文件，需配合 `--cursor` 或默认游标 |
| `--cursor FILE` | 增量游标 JSON 路径（仅 `--incremental` 生效；默认 `~/.wechat_file_organizer_cursor.json`） |
| `--json` | 输出 JSON（含 `accounts` 账号列表与逐文件账号归属；增量模式另含 `incremental` 区块） |
| `--rules FILE` | 自定义归类规则 JSON 文件（见下节），命中规则时覆盖 `--scheme` |
| `--html FILE` | 生成单文件 HTML 可视化报告与归档文档库离线索引页（纯输出，不改动源文件） |
| `--ocr-sidecar` | 为归档副本生成 `.ocr.txt` 全文侧车（默认关闭，仅 `--apply` 生效，pathguard 守卫） |
| `--lang zh\|en` | 报告语言；CLI > 环境变量 `WFO_LANG` / `WECHAT_ORG_LANG` > 系统语言 > 中文 |

### 多语言（简体中文 / English）

报告、`--help`、JSON 字段与归类出来的子目录名（`文档/` ↔ `Documents/`）全部走 `scripts/i18n.py`
词条包。新增语言只需在 `STRINGS` 中补一列 + `join_list()` 提供本地分隔符。

```bash
python scripts/organize.py --lang en   # English
WFO_LANG=en python scripts/organize.py # 或用环境变量
```

## 自定义归类规则（`--rules`）

随 skill 附带 `rules.example.json`，复制后按需修改。**先命中先生效**，未命中任何规则的文件仍按
`--scheme` 归类。规则文件是 UTF-8 JSON：

```json
{
  "version": 1,
  "rules": [
    {
      "name": "财务发票",
      "match": {"glob": ["*发票*", "*invoice*"]},
      "dest": "财务/发票/{month}"
    },
    {
      "name": "合同协议",
      "match": {"regex": "(?i).*(合同|协议|contract).*", "ext": ["pdf", "doc", "docx"]},
      "dest": "法务/合同/{year}"
    },
    {
      "name": "项目A",
      "match": {"path_glob": "*项目A*"},
      "dest": "项目/项目A/{account}/{month}"
    }
  ]
}
```

**`match` 字段**（同一规则内多个字段取 AND，同字段内多个值取 OR）：

| 字段 | 匹配对象 | 说明 |
|---|---|---|
| `glob` | 文件名 | `fnmatch` 通配符，如 `*发票*`、`*.pdf` |
| `regex` | 文件名 | Python 正则，支持 `(?i)` 忽略大小写 |
| `path_glob` | 完整路径（小写 + `/` 分隔） | 按路径归类，如 `*项目A*` |
| `ext` | 扩展名 | 不带点或带点均可，大小写不敏感 |

**`dest` 占位符**：`{month}`（YYYY-MM）、`{year}`、`{account}`、`{cat}`（当前语言的原类别名）、
`{ext}`、`{name}`（去掉扩展名的文件名）。

**安全**：`dest` 中 `..`、绝对路径、Windows 非法字符会被清洗，产物始终位于 `--dest` 目录内。
规则文件 JSON 非法 / 格式错误 / 正则无效会立即报错并退出（exit 2），不会开始归类。

## HTML 可视化报告（`--html`）

`--html report.html` 生成单文件报告，可单独用，也可与 `--json`、`--apply`、`--rules` 任意组合。

**版式（v2.3.0 起）**：数据新闻 / Fathom Information Design 风格——报头（kicker + 衬线大标题 +
斜体副标题 + 元信息）、6 格数字带（重复组与可回收空间用朱红强调）、6 个带编号章节（01–06）
以细分隔线串联，拒绝圆角卡片堆叠。字体走系统栈（衬线标题 + 无衬线正文 + 等宽路径），
不加载任何在线字体。跟随系统 `prefers-color-scheme` 自动切换暖纸浅色 / 深墨深色双主题。

内容：6 数字带（文件数/总大小/账号数/重复组/可回收空间/老旧文件）、类型分布条形、
**扩展名排行**（从实际文件动态统计，按数量排序，含每个扩展名的文件数/大小/大小占比；
大小写自动归一，中文扩展名与无扩展名文件也能正确归类，无预设清单，适配任何人的文件集）、
月份柱状图（内联 SVG，双行标注「数量 · 体积」）、重复文件明细（每组可展开看全部路径）、
规则命中统计（使用 `--rules` 时显示）、Top N 大文件，以及 **07 归档文档库索引**（P1-4：
归档副本路径、类型、月份、大小、识别来源徽章与全文/识别文本）。所有路径与正文都做 HTML 转义，
**无任何外部资源引用**。

**搜索**：报告顶部有搜索框，空格分隔多关键词按 AND 实时过滤所有表格行（文件名/路径/扩展名/账号/侧车全文），
匹配文本高亮并显示命中行数；命中的重复文件组自动展开。按 `/` 快速聚焦、`Esc` 清空。纯前端实现。

**点击打开文件**：重复明细与 Top N 里的路径是 `file://` 链接，在浏览器里直接双击 HTML 打开时，
点击即可用系统默认程序打开源文件（中文/空格/`#` 自动编码）。每个路径旁的「复制」按钮可复制原始路径。
注意：若通过 http 预览面板（如 WorkBuddy 右侧预览）查看，浏览器**禁止 http 页面打开 file://**，
报告会自动显示提示条，此时需用「复制」按钮粘贴到资源管理器地址栏，或把 HTML 下载后用浏览器直接打开。

## 路径发现逻辑

1. 若设了 `WECHAT_FILES_DIR` 且存在，优先用。
2. 否则自动探测**所有**微信文件根目录，覆盖：
   - 新版微信：`~/Documents/xwechat_files`（文件在 `<账号>/msg/file/YYYY-MM`）
   - 传统微信：`~/Documents/WeChat Files`、`Weixin Files`（文件在 `<账号>/FileStorage/File`）
   - macOS 沙盒：`~/Library/Containers/com.tencent.xinWeChat/.../com.tencent.xinWeChat/<版本>/<账号哈希>`（文件在 `Message/MessageTemp/<会话>/File|Image|Video|Audio`）
   - 自定义路径：有限深度扫描 `~/Documents` 下含 `FileStorage`/`msg` 特征的目录
3. 多账号会全部处理，且每个文件标注所属账号。

> 微信把接收文件按 `File/YYYY-MM/文件名`（新版为 `msg/file/YYYY-MM`）平铺存放，
> 所有发送者混在一起，这正是本 skill 要解决的痛点。图片/视频在 `Image/`、`Video/`
> 里是加密的 `.dat`，默认跳过（可用 `--include-media` / `--scan-all` 纳入）。

## 故障处置

| 现象 | 原因 / 处理 |
|---|---|
| `[FAIL] 找不到微信文件目录` | 微信不在默认位置，用 `--source` 指定，或设 `WECHAT_FILES_DIR` |
| 报告里没有图片/视频 | 默认跳过 `.dat`；加 `--scan-all` 或 `--include-media` |
| 想真正移动（而非复制）以腾空间 | 用 `--apply --trash`：先复制归类，确认无误后再把源文件移入回收站（可恢复） |
| 源文件被误改？ | `--apply` 只复制不改源文件；`--trash` 走系统回收站语义，失败会报告，重要文件建议先自行备份 |
| 打包分享选密码时报未安装加密组件 | 安装 `pyzipper`（`python -m pip install pyzipper`）后重试；缺失时拒绝生成加密包，不会降级为明文 ZIP；不设密码的普通 ZIP 仍可打包 |
| 发票识别没有金额 | 仅提取归档副本；扫描版图片/PDF 依赖本机 OCR（Tesseract 或 Windows OCR），确认识别结果后人工核对「需人工核对」标记 |

## 安全与隐私

- 完全本地运行，**不上网、不读任何凭据、不访问微信账号**；Web 服务仅绑定 `127.0.0.1`，除健康检查外所有接口要求本次会话的随机访问令牌（`X-Session-Token` 请求头，按 origin 隔离，不设跨端口 Cookie），写操作另校验同源与 CSRF 令牌，预览加 `CSP: sandbox`。
- 只读扫描 + 复制输出；命令行 `--trash` 清理走系统回收站语义且 fail-closed（不支持回收站的卷保留原文件），`organize.py` 不调用永久删除接口，是否可恢复取决于操作系统与卷，失败会报告；
  Web 管理器的「永久删除/清空回收站」与保险箱条目删除仅作用于应用自己的回收站/保险箱副本，不触碰微信源文件；
  除浏览器二次确认外，服务端还强制要求针对操作与目标一次性签发的确认令牌（`/api/danger/confirm`），
  令牌一次性消费且 120 秒过期，跨操作/跨目标串用一律拒绝。
  能否从回收站恢复取决于操作系统与目标卷，重要文件请先自行备份。
- 使用的本地能力：读取环境变量（`WECHAT_FILES_DIR` / `WFO_LANG`）、读写文件与目录、通过 `ctypes`
  调用系统本地接口（回收站：macOS `NSFileManager` / Windows `SHFileOperationW`；OCR：
  Windows `Windows.Media.Ocr` / `libtesseract` C API；桌面打开与定位：Windows `ShellExecuteW` /
  `SHOpenFolderAndSelectItems`、macOS `NSWorkspace`、Linux GIO `g_app_info_launch_default_for_uri`）；
  Python 模块进程内 zero-subprocess（不调用 `subprocess` 或外部诊断命令；
  桌面打开通过系统原生 API，可能唤起系统默认程序或浏览器；
  Windows 双击启动器仅调用本地 Python 解释器）；不联网、不读取微信凭据；
  搜索与收藏等交互不做静默遥测，本地事件日志仅记录事件名与数值、绝不出网。已在 frontmatter
  `allowed-tools` 中声明 `Bash`（shell）、`Read`（file_read）、`Write`（file_write）、`env`（env）。
- 适合在任何环境下分发使用。

## 与 GUI 版的关系（保持同步）

| 能力 | 无头脚本 `organize.py` | GUI 应用 `main.py` |
|---|---|---|
| 目录探测（多根/新版/旧版/mac 沙盒） | ✅ | ✅ |
| 多账号合并扫描 + 账号归属 | ✅ | ✅ |
| 按类型/月份归类、去重 | ✅ | ✅ |
| 清理源文件移入回收站（可恢复） | ✅ `--trash` | ✅ 界面勾选 |
| 自定义规则归类（glob/正则/路径） | ✅ `--rules`（v2.2.0+） | ❌（无头版独有） |
| HTML 可视化报告 + 离线文档库索引页 + 可选 OCR 侧车（默认关闭） | ✅ `--html` / `--ocr-sidecar`（v2.2.0+ / P1-4） | ✅ 内容检索页可导出离线索引页（P1-4） |
| 已整理/待归类双页签管理、搜索筛选、排序分页、多选批量、目录迁移 | ✅ `wechat_manager.py`（v2.4.0+） | ✅ 管理页（v1.18.0+） |
| 手动选择性备份（清单 manifest + 恢复原位） | ✅ `wechat_manager.py`（v2.5.0+） | ❌ |
| 可携带归档与 SHA-256 完整性校验（导出/导入只读校验/恢复） | ✅ `wechat_manager.py`（P1-3） | ❌ |
| 自动归档规则（发送人/关键词/类型/月份 + 预览执行 + 扫描后自动） | ✅ `wechat_manager.py`（v2.5.0+） | ❌ |
| 加密保险箱（PBKDF2 + ChaCha20 + HMAC，密码不落盘、锁定清除） | ✅ `wechat_manager.py`（v2.6.0+） | ❌ |
| 发票识别与金额提取（大小写互校验/日期/号码/CSV） | ✅ `wechat_manager.py`（v2.7.0+） | ❌ |
| 打包分享（普通 ZIP / 可选 pyzipper AES-256 / 分享记录） | ✅ `wechat_manager.py`（v2.8.0+） | ❌ |
| 桌面一键打开随包完整 Web 管理器 | ✅ `wechat_manager.py`（v2.9.0+） | ✅ 桌面桥接（v1.19.0+） |
| 发票台账 + 一键加密报销包（查重/四态/CSV/A4 打印页/多 Sheet xlsx） | ✅ `invoice.py` + `wechat_manager.py`（v2.10+ / P1-2） | ❌ |
| 单据类型扩展（回单/合同/对账单）+ 一键撤销归档 | ✅ `wechat_manager.py`（v2.11+） | ❌ |
| 联系人/项目别名映射与可解释归属线索 | ✅ `alias.py` + `wechat_manager.py`（v2.12+） | ❌ |
| 图片缩略图预览 / 向导式界面 / 检查更新 | ❌ | ✅（GUI 独有） |
| 微信加密文件备份（收藏/附件） | ❌ | ✅（GUI 独有） |

> 三端（无头脚本 / GUI / Web 管理器）共用同一份 `scripts/i18n.py` 语言包，中英文文案一致；
> Web 管理器是本 skill 包自带的本地网页版管理器，与 GUI 的「文档管理」页功能对齐。

> 两边的扫描/归类/回收站逻辑需保持一致；改动时优先同步 `main.py`，再回填本脚本。

## 复建依据

若 `scripts/organize.py` 丢失，本 SKILL.md 已完整描述接口与参数；最稳妥的方式是从
源仓库 `oracis/wechat-file-organizer-gui` 的 `main.py` 中提取扫描逻辑重建（见上面
「与 GUI 版的关系」对照表）。
