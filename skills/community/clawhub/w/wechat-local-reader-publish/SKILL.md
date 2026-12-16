---
name: wechat-local-reader
version: 1.1.1
display_name: '微信本地管家'
display_name_en: 'WeChat Local Reader'
description: '微信本地管家：在桌面电脑本地读取你本人本机登录的微信加密数据库，所有查询结果默认脱敏，可生成每日工作简报并推送至邮箱/企业微信机器人/任意 HTTP 端点。CLI 全程零外联，隐私不出本机。当用户想让 AI 梳理微信消息和工作群、每天总结微信内容并推送、把聊天记录接入自动化时使用。不适用于读取他人或共用机账号、移动端微信、或绕过微信客户端保护措施的场景。'
description_zh: '微信本地管家：在桌面电脑本地读取本人本机登录的微信加密数据库，查询结果默认脱敏（手机号/身份证/银行卡/邮箱，规则可配置），可生成工作简报并推送至邮箱、企业微信机器人或自定义 HTTP 端点。CLI 零外联，内置 doctor 一键自检。仅限本人本机数据，不支持手机/平板/鸿蒙等移动端；禁止用于读取他人账号。'
description_en: 'WeChat Local Reader: read your OWN locally-logged WeChat encrypted database on desktop, with masking ON by default for all query output (phone/ID/bank-card/email, plus configurable rules). Build daily digests and push to email, WeCom bot or any HTTP endpoint. The CLI makes zero network calls; a built-in doctor command self-checks the environment. For the account owner''s local data only. Not for other people''s accounts, mobile/HarmonyOS, or bypassing WeChat client protections.'
license: '仅供个人本机数据导出使用，禁止用于读取他人账号。'
allowed-tools: []
disable: false
---

# 微信本地管家

把你**自己电脑上登录的微信**变成可查询、可脱敏的数据源。CLI 只负责取出数据；总结、推送由外部 AI 或脚本完成。

> **v1.1.1 更新**：① **修复 `search` 静默漏检**——微信 4.x 约半数消息为 zstd 压缩内容，原 SQL `LIKE` 无法匹配 BLOB，实测「线损」漏检 66.7%（9 条只返回 3 条）；现改为解压后匹配关键词。② 未指定时间范围时给出性能提示，建议用 `--start-time` 缩小范围。
>
> **v1.1.0 改进**：所有输出默认脱敏（无需逐条加 `--mask`）、新增 `doctor` 一键自检、修复 Windows OneDrive／中文「文档」目录自动探测、多账号目录不再静默错选、脱敏规则支持自定义扩展。

## 何时使用 / 何时不用

- ✅ 用：读取本人本机微信消息与群聊、生成工作简报、按关键词精准检索、导出前脱敏、接入定时自动化。
- ❌ 不用：**读取他人或公司共用机的微信账号**、手机／平板／鸿蒙等移动端数据、需要绕过微信客户端保护机制的场景；用户只是询问「微信怎么备份」「怎么迁移聊天记录」时也不要触发本工具。

## 适用边界

| 平台 | 状态 |
|---|---|
| Windows（Weixin.exe，微信 4.1+） | ✅ 完整支持，开箱即用 |
| Linux | ✅ 可用 |
| macOS | ⚠️ **实验性**：发布包不含编译好的 helper 二进制，需自行编译 C helper 并处理 `task_for_pid` 权限；遇到阻塞建议改用 Windows／Linux |
| 移动端（iOS／Android／鸿蒙） | ❌ 不支持 |

仅用于读取**你本人、本机**登录的账号做个人整理／日报，使用者自行承担合规责任。

## 安全与隐私边界（请准确理解）

- **CLI 本身零外联**：本工具代码不发起任何 http／socket／上传请求，聊天数据只在本机解密与查询。
- **推送是另一回事，且由你显式配置**：简报的邮件／企业微信／HTTP 推送由外部 AI 或你写的脚本执行，会把**简报内容**发到你指定的地址。请使用脱敏后的内容，不要把原始聊天库外发。
- **脱敏是尽力而为，不承诺 100%**：内置规则覆盖手机号／身份证／银行卡／邮箱；**姓名、住址、单位、工号、客户编号、金额、车牌等未内置**，请用自定义规则补齐，对外推送前人工确认。
- 密钥 `~/.wechat-cli/all_keys.json`、明文解密缓存、导出文件都含敏感数据，**严禁分享／提交 git／云同步**；用完执行 `python wechat-cli.py clean`。
- 第三方算法署名：Windows 微信 4.1+ 的只读 `Config.Cipher` 扫描借鉴自 [TANGandXUE/wcdb-key-tool](https://github.com/TANGandXUE/wcdb-key-tool)（MIT），署名保留在 `wechat_cli/key_scanner_windows.py` 文件头。

## 快速开始

```bash
# 1. 安装依赖（Python >= 3.10）
pip install -r requirements.txt          # 或 bash setup.sh / .\setup.ps1

# 2. 先自检（强烈建议：不读取任何聊天内容）
python wechat-cli.py doctor
python wechat-cli.py doctor --report diagnose.txt   # 导出可贴给开发者的诊断文本

# 3. 初始化密钥（微信电脑版须登录且运行；Windows 建议管理员权限）
python wechat-cli.py init
python wechat-cli.py init --db-dir "<你的 db_storage 路径>" --force   # 自动探测失败时

# 4. 查询（输出已默认脱敏）
python wechat-cli.py sessions
python wechat-cli.py history "群名" --limit 20
python wechat-cli.py search "国网" --limit 50
python wechat-cli.py new-messages --clean
```

安装脚本**只装依赖，不会注册全局命令**。所有命令统一用 `python wechat-cli.py <命令>` 调用（`python -m wechat_cli <命令>` 等效）。如需 `wechat-cli` 这样的短命令，可自行建 shell alias，非必需。

**关闭脱敏（不推荐）**：全局 `python wechat-cli.py --no-mask <命令>`；数据命令也支持尾部 `<命令> --no-mask`；环境变量 `WECHAT_CLI_NO_MASK=1` 等效。

## 命令一览

| 命令 | 用途 |
|---|---|
| `doctor` | 一键自检环境／依赖／进程／目录／密钥／缓存权限／脱敏规则 |
| `init` | 提取密钥并生成配置 |
| `sessions` / `history` / `search` | 会话、聊天记录、关键词检索 |
| `new-messages` | 增量新消息（日报主用） |
| `contacts` / `members` / `unread` / `favorites` / `stats` | 联系人、群成员、未读、收藏、统计 |
| `export` | 导出 md／txt（写文件同样默认脱敏） |
| `clean` | 清理明文解密缓存 |

**所有命令的输出都经过统一脱敏层**，包括此前没有 `--mask` 的 `sessions`／`contacts` 等。

## 自定义脱敏规则

在 `~/.wechat-cli/config.json` 追加（正则 + 替换串）：

```json
{
  "mask_extra_patterns": [
    { "pattern": "工号\\d{6}", "repl": "工号***" },
    { "pattern": "客户编号[:：]\\s*\\w+", "repl": "客户编号:***" }
  ]
}
```

`doctor` 会显示已加载的自定义规则条数并自检内置 4 类规则。

## 接入定时自动化（精简模板）

完整模板、公众号白名单与推送配置见 `README_CN.md`。最小流程：

```bash
python wechat-cli.py doctor                       # 前置自检
python wechat-cli.py search "国网" --limit 50
python wechat-cli.py history "关键工作群" --limit 50
# 交给 AI 按「工作动态 / 待办 / 风险预警 / 明日安排」成文后推送
```

为节省额度，**禁止全量拉取**：用关键词 `search` + 白名单 `history`，不要用 `new-messages` 把数千条订阅号消息全喂给模型。总结时保留「谁对谁说」的原始方向，不得反置。

## 排错（先跑 doctor）

| 症状 | 处理 |
|---|---|
| 任何异常 | 先 `python wechat-cli.py doctor`，按红黄绿结果与修复建议逐项处理 |
| 找不到数据目录 | `doctor` 会显示探测结果；修复后仍失败用 `init --db-dir` 指定 |
| 多个微信账号／多开 | 现已按最近修改时间排序并**打印所选目录**；用 `config.json` 的 `db_dir` 固定 |
| 密钥失效／读不到消息 | 微信升级后执行 `init --force` 重新提取 |
| 缺依赖 | `pip install -r requirements.txt` |
| 明文缓存残留 | `python wechat-cli.py clean` |
| macOS helper 缺失 | 属实验性支持，见「适用边界」 |

## 文件结构

```
wechat-local-reader/
├── SKILL.md              本文件（触发条件 + 最小指令）
├── README_CN.md          完整教程、自动化模板、推送配置
├── wechat-cli.py         根级启动器
├── requirements.txt      click / pycryptodome / zstandard（版本有上界约束）
├── setup.sh / setup.ps1  一键安装
└── wechat_cli/           压平的单一包（无嵌套子包）
    ├── main.py           CLI 入口，注册全部命令
    ├── cmd_*.py          子命令（含 cmd_doctor.py）
    ├── core_*.py         配置 / 解密 / 消息 / 脱敏（core_mask.py）
    ├── key_*.py          跨平台密钥扫描
    └── out_formatter.py  统一输出层（脱敏在此拦截）
```

## 版本与分发

源码与版本号统一为 **v1.1.1**；SkillHub／ClawHub／WorkBuddy 开放平台三个包由同一份源码构建，仅 `name` 与 frontmatter 按平台要求适配（见 `README_CN.md`）。
