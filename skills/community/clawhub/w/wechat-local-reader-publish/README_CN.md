# 微信本地管家 · 使用手册（v1.1.1）

> 本 skill 是**独立打包的 Python 版**（`wechat-cli.py`），与上游 `@canghe_ai/wechat-cli` 的 npm 版不同。
> **安装、命令写法一律以本文和 `SKILL.md` 为准**，不要照抄网上的 `npm install -g` 教程。
> 所有命令统一用 `python wechat-cli.py <命令>` 调用；安装脚本**不会**注册全局 `wechat-cli` 命令。

---

## 1. 它是什么 / 不是什么

把**你自己电脑上登录的微信**变成可查询、可脱敏的数据源：CLI 只负责把数据取出来，总结与推送由外部 AI 或你自己的脚本完成。

| ✅ 可以做 | ❌ 不能 / 不该做 |
|---|---|
| 读取本人本机微信消息、群聊、联系人、收藏、统计 | 读取他人账号或公司共用机微信 |
| 关键词精准检索、按时间/成员筛选 | 读取手机 / 平板 / 鸿蒙等移动端数据 |
| 导出脱敏后的 md / txt | 绕过微信客户端保护机制 |
| 接入定时自动化生成工作简报 | 微信备份 / 迁移聊天记录（本工具不做这个） |

**平台状态**

| 平台 | 状态 |
|---|---|
| Windows（Weixin.exe，微信 4.1+） | ✅ 完整支持，默认平台 |
| Linux | ✅ 可用 |
| macOS | ⚠️ 实验性：包内不含编译好的 helper 二进制，需自行编译 C helper 并处理 `task_for_pid` 权限；遇阻建议改用 Windows / Linux |
| 移动端（iOS / Android / 鸿蒙） | ❌ 不支持 |

---

## 2. 安全与隐私边界（先看这里）

- **CLI 本身零外联**：代码不发起任何 http / socket / 上传请求，聊天数据只在本机解密与查询。
- **推送是另一回事**：简报的邮件 / 企业微信 / HTTP 推送由外部 AI 或你写的脚本执行，会把**简报内容**发到你指定的地址。只推脱敏后的内容，不要把原始聊天库外发。
- **脱敏是尽力而为**：内置覆盖手机号 / 身份证 / 银行卡 / 邮箱；**姓名、住址、单位、工号、客户编号、金额、车牌等未内置**，请用自定义规则补齐，对外推送前人工确认。
- 密钥 `~/.wechat-cli/all_keys.json`、明文解密缓存、导出文件都含敏感数据，**严禁分享 / 提交 git / 云同步**；用完执行 `python wechat-cli.py clean`。
- 推送凭据（SMTP 授权码、webhook key）不要写进自动化 prompt 或版本库，改用环境变量。
- 第三方算法署名：Windows 微信 4.1+ 的只读 `Config.Cipher` 扫描借鉴自 [TANGandXUE/wcdb-key-tool](https://github.com/TANGandXUE/wcdb-key-tool)（MIT），署名保留在 `wechat_cli/key_scanner_windows.py` 文件头。

---

## 3. 安装与首次初始化

```bash
# 1) 依赖（Python >= 3.10），二选一
pip install -r requirements.txt
# 或：bash setup.sh（macOS/Linux） / .\setup.ps1（Windows）
# 说明：脚本只负责装依赖，不会创建全局命令

# 2) 自检（强烈建议，不读取任何聊天内容）
python wechat-cli.py doctor
python wechat-cli.py doctor --report diagnose.txt   # 导出诊断文本贴给开发者

# 3) 提取密钥（微信电脑版须登录且运行；Windows 建议管理员权限）
python wechat-cli.py init
python wechat-cli.py init --db-dir "<你的 db_storage 路径>" --force   # 自动探测失败时
```

多账号 / 多开时，`init` 会按最近修改时间排序、打印全部候选与所选项；也可用 `~/.wechat-cli/config.json` 的 `db_dir` 固定。微信升级后若读不到消息，重跑 `init --force`。

---

## 4. 脱敏（默认开启）

**所有数据命令的输出都经过统一脱敏层**，无需逐条加参数；`export` 写文件同样脱敏。

```bash
python wechat-cli.py history "群名" --limit 20        # 已默认脱敏
python wechat-cli.py --no-mask history "群名"         # 全局关闭（不推荐）
python wechat-cli.py history "群名" --no-mask         # 单命令关闭（不推荐）
```

环境变量 `WECHAT_CLI_NO_MASK=1` 与 `--no-mask` 等效。

**自定义规则**：在 `~/.wechat-cli/config.json` 追加（正则 + 替换串）：

```json
{
  "mask_extra_patterns": [
    { "pattern": "工号\\d{6}", "repl": "工号***" },
    { "pattern": "客户编号[:：]\\s*\\w+", "repl": "客户编号:***" }
  ]
}
```

`doctor` 会显示已加载规则条数，并对内置 4 类规则自检。

---

## 5. 命令一览

> 统一调用形式：`python wechat-cli.py <命令> [参数]`。`--format json|text` 默认为 `json`（大模型友好）。
> 关键词是**位置参数**，写作 `search "关键词"`，不是 `search --keyword "关键词"`。

| 命令 | 用途 | 常用参数 |
|---|---|---|
| `doctor` | 一键自检环境 / 依赖 / 进程 / 目录 / 密钥 / 缓存 / 脱敏 | `--report 文件` |
| `init` | 提取密钥并生成配置 | `--db-dir 路径`、`--force` |
| `sessions` | 最近会话 | `--limit 20`、`--format` |
| `history` | 聊天记录 | `chat_name`、`--limit 50`、`--offset`、`--start-time`、`--end-time`、`--type`、`--media`、`--format` |
| `search` | 关键词检索（解压后匹配） | `"关键词"`、`--chat 名`（可多次）、`--start-time`、`--end-time`、`--limit 20`、`--offset`、`--type`、`--format` |
| `contacts` | 联系人搜索 / 详情 | `--query`、`--detail`、`--limit 50`、`--format` |
| `members` | 群成员列表 | `group_name`、`--format` |
| `unread` | 未读会话 | `--limit 50`、`--format` |
| `favorites` | 微信收藏 | `--type`、`--query`、`--limit 20`、`--format` |
| `stats` | 聊天统计 | `chat_name`、`--start-time`、`--end-time`、`--format` |
| `export` | 导出 md / txt（写文件也脱敏） | `chat_name`、`--format markdown\|txt`、`--output 文件`、`--start-time`、`--end-time`、`--limit 500` |
| `new-messages` | 增量新消息（日报主用） | `--clean`、`--format` |
| `clean` | 清理明文解密缓存 | 无 |

**时间格式**：`YYYY-MM-DD` 或 `YYYY-MM-DD HH:MM[:SS]`。

**消息类型 `--type`**（适用于 `history` / `search`）：`text`、`image`、`voice`、`video`、`sticker`、`location`、`link`、`file`、`call`、`system`。

**收藏类型 `--type`**（适用于 `favorites`）：`text`、`image`、`article`、`card`、`video`。

### 常用示例

```bash
python wechat-cli.py sessions --limit 10
python wechat-cli.py history "关键工作群" --limit 50 --start-time "2026-12-01"
python wechat-cli.py search "国网" --limit 50
python wechat-cli.py search "线损" --chat "群A" --chat "群B" --start-time "2026-12-01" --limit 50
python wechat-cli.py new-messages --clean
python wechat-cli.py export "张三" --format markdown --output chat.md
```

`search` 未指定时间范围时会解压扫描全部消息并给出性能提示，**建议始终加 `--start-time`**。
`new-messages` 的增量水位保存在 `~/.wechat-cli/last_check.json`，删除该文件可重置；`--clean` 输出后删除明文缓存。

---

## 6. 接入定时自动化（精准拉取，省额度）

完整流程模板，直接给 AI 用：

```
你是我的微信日报助理。按以下流程生成今日工作简报：

0) 前置自检：先执行 python "<skill目录>/wechat-cli.py" doctor，
   若有 [FAIL] 项，停止并列出修复建议，不要继续拉取。

1) 精准拉取（禁止全量，订阅号聚合动辄数千条会灌满额度）：
   python "<skill目录>/wechat-cli.py" search "国网"   --limit 50 --start-time "<近7天>"
   python "<skill目录>/wechat-cli.py" search "电力"   --limit 50 --start-time "<近7天>"
   python "<skill目录>/wechat-cli.py" search "政策"   --limit 50 --start-time "<近7天>"
   python "<skill目录>/wechat-cli.py" history "关键工作群" --limit 50 --start-time "<近7天>"
   注意：关键词是位置参数，不要写成 --keyword；v1.1.1 起输出已默认脱敏，无需 --mask。

2) 内容取舍：
   保留：国网/电力/能源/发改/营商/政务/政策/政府/工信/供电/应急/安全/环保/税务等工作类；
        政策新闻、科技前沿、财经宏观、国内外大事作为「资讯参考」单列。
   丢弃：娱乐、八卦、养生、购物、团购、影视、搞笑等，一律不拉取、不总结。
   公众号只取工作 / 国家政府 / 政策类，白名单维护，非白名单不读（省额度）。

3) 结构化输出：工作动态 / 待办 / 风险预警 / 明日安排 四块。
   - 【说话人方向不可反置】A 对 B 说的话只能写成「A 对 B 说/要求/布置」，不得反置。
   - 输出末尾加一行：内部资料勿外传。

4) 推送：把脱敏后的简报正文发到指定渠道；凭据用环境变量，不写进 prompt。
```

---

## 7. 排错（先跑 doctor）

| 症状 | 处理 |
|---|---|
| 任何异常 | 先 `python wechat-cli.py doctor`，按红黄绿结果与修复建议逐项处理 |
| 找不到数据目录 | `doctor` 显示探测结果；仍失败用 `init --db-dir` 指定 |
| 多个微信账号 / 多开 | 已按最近修改时间排序并打印所选目录；用 `config.json` 的 `db_dir` 固定 |
| 密钥失效 / 读不到消息 | 微信升级后执行 `init --force` 重新提取 |
| 缺依赖 | `pip install -r requirements.txt` |
| 明文缓存残留 | `python wechat-cli.py clean` |
| macOS helper 缺失 | 实验性支持，见「平台状态」 |
| `no such option: --keyword` | 关键词是位置参数，写成 `search "关键词"` |

`doctor --report` 导出的诊断文本**不含任何聊天内容、联系人姓名或密钥值**，家目录路径替换为 `~`，微信账号目录名替换为 `<账号目录>`，可安全贴给开发者 —— 工具自身永不联网，由你主动导出、主动分享。

---

## 8. 文件结构 / 版本与分发

```
wechat-local-reader/
├── SKILL.md              触发条件 + 最小指令
├── README_CN.md          本文件（完整手册 + 自动化模板）
├── wechat-cli.py         根级启动器
├── requirements.txt      click / pycryptodome / zstandard（版本有上界）
├── setup.sh / setup.ps1  一键安装依赖
└── wechat_cli/           压平的单一包（无嵌套子包）
    ├── main.py           CLI 入口，注册全部命令
    ├── cmd_*.py          子命令（含 cmd_doctor.py）
    ├── core_*.py         配置 / 解密 / 消息 / 脱敏（core_mask.py）
    ├── key_*.py          跨平台密钥扫描
    └── out_formatter.py  统一输出层（脱敏在此拦截）
```

三份分发包由**同一份源码**构建，只有 `SKILL.md` 的 `name` 与 frontmatter 按平台适配，代码与版本号均为 **v1.1.1**：

| 平台 | `name` |
|---|---|
| SkillHub | `wechat-local-butler` |
| ClawHub | `wechat-local-reader` |
| WorkBuddy 开放平台 | `wechat-local-reader-cn` |

- 调用方式统一为 `python wechat-cli.py <命令>`；包内不含任何 `.pyd/.so/.dll/.venv`。
- **升级**：用新包覆盖 skill 目录即可，`~/.wechat-cli/`（配置、密钥、增量水位）不在包内，不会丢失；若曾用 setup 脚本建过非 editable 的 `.venv`，覆盖源码后重跑一次 setup 脚本。
- **回滚**：恢复备份的旧 skill 目录；`~/.wechat-cli/` 无需改动。
