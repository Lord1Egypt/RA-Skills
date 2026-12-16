# WorkBuddy 手机签到积分 · workbuddy-mobile-checkin

[![中文](https://img.shields.io/badge/README-%E4%B8%AD%E6%96%87-d73a49?style=for-the-badge)](README.md)
[![English](https://img.shields.io/badge/README-English-lightgrey?style=for-the-badge)](README.en.md)

> 语言：**中文**（当前）｜ [English README](README.en.md) ← 点徽章或这里看英文版

> 名称约定：中文名 **WorkBuddy 手机签到积分** ｜ 英文标识 **workbuddy-mobile-checkin**（GitHub 仓库名、ClawHub slug、技能目录三处完全一致；ClawHub 旧 slug `wbd-checkin` 已合并并 307 跳转到本条目）

> 在**装了 WorkBuddy 的环境**里——手机端、云端沙箱，或电脑客户端——完成每日签到、领积分、查连续天数，顺便把猫派出去旅行（Buddy 旅行）。
>
> **一句话：签到和派猫这件事，从此不用记得开电脑；但运行环境要先装好 WorkBuddy（手机端 / 云端沙箱 / 电脑客户端，任选其一）。**

`v1.4.4` ｜ 短信验证码授权（不依赖桌面登录态、不用保持电脑开机）｜ 双令牌主动轮换（长期全自动）｜ 签到 + Buddy 旅行双能力 ｜ **手机客户端为主通道，凭证失效时自动退回桌面客户端补做并报警** ｜ 纯本地、代码明文

---

## 先看这段：现状与风险（自行判断）

| 项 | 事实 |
|---|---|
| 平台状态 | 曾在 SkillHub 被静态扫描判定 `malicious` 并下架（命中「手机号验证码登录自动化」特征，代码未做规避、保持原样公开）；现以 ClawHub 与 GitHub 为主要渠道，当前版本 v1.4.4 |
| 你能得到什么 | 手机端零电脑依赖：`send` 发码 → `verify` 回码 → 拿令牌，之后双令牌自动轮换，不必每月重录；v1.4.0 起连 Buddy 旅行（派猫/收猫）也一并接管 |
| 它的边界 | 验证码由平台发到你本人手机，必须回填才能换到令牌，脚本无法绕过，也拿不到别人账号的凭据 |
| 已知不足 | `send --phone` 是自由入参且无本地限频，被二次分发后可能被用来给不相干号码触发登录短信（拿不到凭据，但会造成骚扰） |
| 建议 | 自用没问题；要对外二次分发，请自行加「手机号绑定 + 本地限频」再放开（原加固分发版 `wbd-checkin` 已于 2026-12-14 下线，不再提供链接） |

---

## 它解决什么

WorkBuddy 每天签到能领积分，连续签到还有加成。但把签到做成自动化任务的人，几乎都会撞上同一堵墙：

- 挂着定时任务，某天提示「凭证失效，请重新运行初始化脚本」
- 换网络、重装三遍，第二天还是同样的话
- 电脑上好好的，手机上怎么弄都是 401

这不关网络的事。根因有三层，叠在一起才会表现为「只能在电脑签到」：

| 层 | 机制 | 你会看到的现象 |
|---|---|---|
| ① 同名目录互相覆盖 | 技能按目录名落地，同名不是「并存」而是「覆盖」。PC 旧版先占位，手机新包装进去后两份文件混写 | 装了新版，行为还是旧的 |
| ② 会话启动时快照 | 技能列表在**对话开始那一刻**加载完。中途装、换、删，当前对话读的仍是旧快照 | 装完当场不生效，等到明天也不会自己变 |
| ③ 旧版本本身没有手机端能力 | 老版本只会读电脑的登录态文件，一旦被读到，手机上 100% 失败 | 提示 401，然后让你去电脑找 `.info` |

关键认知是这一句：**不是新版没装上，是新旧同时在，被抽中的是旧的那个。**

所以解法也不是「再装一遍」，而是——先清场，只留一份，然后新开一个对话。

---

## 四个核心设计

### 1. 短信验证码登录，把电脑彻底摘掉

v1.3.0 删掉了「读电脑登录态」这条思路，改成发码、回码、拿令牌，全程不碰电脑。
手机号只用于这一次换取令牌，本地不留存，脚本不上传任何东西。

### 2. 双令牌主动轮换，而不是等 401

以前是接口报错才去续期。这个链条最怕「半年不走一次」——等你发现断了，可能已经断了一个月，中间的分全没了。

现在每次运行都主动换一次新令牌并回写配置，链条每天走一遍。任何异常（令牌被踢、接口变更、域名切换）都会在 **24 小时内**以退出码的形式暴露，并推消息让你重新授权。代价是每次多一个网络请求，可忽略。

轮换带双域名兜底（`www.codebuddy.cn` ↔ `copilot.tencent.com`），旧 refresh_token 自动转存 `refresh_token_prev`，新令牌失败时用它兜底重试。

### 3. 能识别旧版，而不只是被旧版覆盖

不靠版本号字符串判断新旧——版本号太容易被覆盖忽略。改用文件指纹：

| 文件 | 代表能力 |
|---|---|
| `scripts/wbcommon.py` | 双令牌主动轮换（v1.3.0 独有） |
| `scripts/sms-login.py` | 手机端短信登录 |
| 只有 `scripts/setup.py` | 只会读 PC 登录态 → **旧版** |

每次执行前先跑自检，输出五种结论之一：环境健康 / 凭证未注入 / 轮换停滞 / 旧版副本 / 环境异常，按结论走不同分支。另有 `skill_guard.py` 把全盘同名目录扫一遍，标出哪个是「旧版·仅PC令牌」。

### 4. 签到与旅行合一，失效会自动回退（v1.4.0）

以前「签到」和「派猫猫」在两条不同的技能里：签到走移动端，旅行只有桌面端的 `workbuddy-reward-helper` 才有。结果就是——手机能签到但派不了猫，桌面能派猫但得开着电脑。**关键路径被边缘功能拖着走。**

v1.4.0 把旅行状态机吸收进本技能，一条命令做完两件事：

```bash
python3 scripts/all-in-one.py
```

同时保留桌面回退，但**只检测、报警、按需自愈**：

| 场景 | 行为 |
|---|---|
| 手机客户端通道健康 | 正常签到 + 派猫/收猫，不碰桌面任何东西 |
| 手机通道**凭证失效** **且** 桌面备份可用 | **自愈**：自动用桌面备份 token 补做签到+旅行，输出 `ALLINONE=HEALED` + 报警行，提醒你重走短信登录 |
| 凭证失效 且 桌面也不可用 | 退出码 `2`，明确让你重新授权 |
| 网络/接口失败（退出码 `1`） | **不回退**：`daily-checkin.sh` 重试 2 次，仍失败则报 `PARTIAL` |
| 桌面通道缺失 | 只提示「桌面回退不可用」，不阻断移动通道 |

为什么不是「静默自动切换」？因为静默回退会把问题盖住——你永远不会发现短信令牌链断了，直到桌面 token 也过期那天一起死。**干活归干活，账要算清楚。** 想彻底关掉自愈只报警，加 `--no-heal`。

旅行状态机（与 `reward-helper` 决策一致，幂等）：

`arrived` → 领取奖励；`idle` 且未达当日上限 → 派遣（固定咖啡馆 `location_id=1`）；
`idle` 且已达上限 → `daily_limit_reached`；`traveling` → 不重复派遣。401 自动轮换重试一次。

---

## 快速开始

### 安装

**方式 A：技能市场（推荐 WorkBuddy 用户）**

在技能市场搜 `workbuddy-mobile-checkin`，或直接把这句话发给 AI：

```
请根据 https://skillhub.cn/install/skillhub.md，安装 @user_29df127f/workbuddy-mobile-checkin
```

**方式 B：直接 clone**

```bash
git clone https://github.com/windcool18-maker/workbuddy-mobile-checkin.git \
  ~/.workbuddy/skills/workbuddy-mobile-checkin
```

**方式 C：下载 Release 包**

从 [Releases](https://github.com/windcool18-maker/workbuddy-mobile-checkin/releases) 取 zip：

```bash
unzip workbuddy-mobile-checkin-v1.4.4.zip -d ~/.workbuddy/skills/
# 得到 ~/.workbuddy/skills/workbuddy-mobile-checkin/
```

路径说明：WorkBuddy 的技能目录是 `~/.workbuddy/skills/`，CodeBuddy 是 `~/.codebuddy/skills/`；经技能市场安装时目录名可能带 `__skillhub` 后缀（如 `workbuddy-mobile-checkin__skillhub`）。文中命令统一用 `ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1` 自动定位，两种情形都能跑。

安装纪律：全程只用一个目录名 `workbuddy-mobile-checkin`。不要用 `-new` / `-v2` / `-bak` 之类后缀「并存」，那只会制造第二个冲突源。

### 授权（只做一次）

对 AI 说：

```
帮我用短信登录，手机号 13xxxxxxxxx
```

收到验证码后回它那串数字。令牌自动写入三处配置，并当场签一次。

也可以自己跑：

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"
python3 sms-login.py send   --phone 13xxxxxxxxx
python3 sms-login.py verify --phone 13xxxxxxxxx --code 123456
python3 checkin.py --no-notify
```

### 定时

在 WorkBuddy 里建一个每天的自动化任务，指令用这一句：

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

`all` = 签到 + 旅行 + 桌面通道检测（v1.4.0 默认动作），也可换 `checkin`（只签到）或 `travel`（只旅行）。

这一行直接定位技能目录再调脚本：不论安装目录带不带 `__skillhub` 后缀都能命中，沙箱/运行时目录被重置也不受影响。

建议挂两次：早间一次签到+派猫，午后一次收猫+补签（幂等，签过就跳过）。旅行时长由服务端在 1–4 小时之间浮动，所以「猫还在路上」是正常输出，不是失败。

> 这不是过度设计。曾经把脚本只放在易失目录，沙箱一重置，任务每次启动都是「文件不存在」，空跑好几天，积分一分没到，而人完全不知道。

---

## 命令速查

| 用途 | 命令 |
|---|---|
| **签到 + 旅行一条命令（推荐）** | `python3 scripts/all-in-one.py` |
| 自检（每次必做第一步） | `python3 scripts/doctor.py` |
| 查多副本冲突 | `python3 scripts/skill_guard.py` |
| 只签到 | `python3 scripts/checkin.py` |
| 只旅行（派猫 / 收猫） | `python3 scripts/travel.py` |
| 桌面回退通道检测（只读） | `python3 scripts/desktop_bridge.py` |
| 只轮换 + 查状态，不领取 | `python3 scripts/checkin.py --dry-run` |
| 看最近一次结果 | `python3 scripts/checkin.py status` |
| 轮换策略切换 | `--refresh-policy always｜auto｜never` |
| 关掉自愈，只报警 | `python3 scripts/all-in-one.py --no-heal` |
| 凭证状态 | `python3 scripts/sms-login.py status` |
| 手动续期 | `python3 scripts/sms-login.py refresh` |
| 从 PC 登录态注入（兜底） | `python3 scripts/setup.py` |

轮换策略三档：

```bash
python3 checkin.py                          # 默认 always：每次运行都轮换（推荐定时任务）
python3 checkin.py --refresh-policy auto    # 过期前 3 天才轮换（省调用）
python3 checkin.py --refresh-policy never   # 纯被动续期（v1.2.0 行为，不推荐）
```

---

## 退出码契约（定时任务汇报依据）

| 退出码 | 输出标记 | 含义 | 你该做什么 |
|---|---|---|---|
| `0` | `RESULT=OK credit=.. streak_days=.. total_credits=.. rotated=yes/no` | 签到成功 | 不用管 |
| `0` | `RESULT=SKIP ...` | 今日已签到，不重复领取 | 不用管 |
| `1` | `RESULT=FAIL reason=..` | 网络/接口抖动 | 不用管，脚本已自动重试 2 次 |
| `2` | `RESULT=CREDENTIALS_*` | 凭证缺失/失效 | 回「授权」一节重新短信登录，约 30 秒 |

`all-in-one.py` 额外的标记行（定时任务解析用）：

| 标记 | 取值 | 含义 |
|---|---|---|
| `CHECKIN_RESULT` | `0` / `1` / `2` | 签到步骤退出码 |
| `TRAVEL_RESULT` | `0` / `1` / `2` | 旅行步骤退出码 |
| `TRAVEL_STATUS` | `departed` / `claimed` / `traveling` / `daily_limit_reached` / `dry_run` / `failed` | 派猫 / 收猫状态（`travel.py --dry-run` 输出 `dry_run`） |
| `DESKTOP_RESULT` | `OK` / `NO_SKILL` / `NO_TOKEN` / `ERROR` | 桌面回退通道可用性 |
| `HEALED` | `yes` / `no` | 本轮是否由桌面自愈补做 |
| `ALLINONE` | `OK` / `HEALED` / `PARTIAL` / `FAIL` | 总体结论 |

退出码：`0`=全部成功（含幂等 SKIP）或桌面自愈成功；`1`=部分失败（网络/接口）；`2`=凭证问题且自愈也不可用。

> `ALLINONE=HEALED` 时退出码仍是 `0`——因为「签到+派猫」这个业务目标已经达成。但报警行不会省，凭证问题下次运行还会再出现，不会被静默吞掉。

没有这套约定，自动化通知就只会变成噪音——定时任务看到 2 才该提醒你，看到 1 就不该来打扰你。

签到是幂等的：今天已经签过，再跑一次直接跳过，不报错，也不重复领取。定时任务跑重复了不会出事。

---

## 目录结构

```
workbuddy-mobile-checkin/
├── SKILL.md                 技能主文档（AI 读取的入口，含决策树与经验教训）
├── _meta.json               版本元数据
├── README.md                本文件（中文，主版本）
├── README.en.md             英文版说明（内容同上，可切换语言）
├── USAGE.md                 面向用户：故障成因、30 秒体检、四步修复、症状对照表
├── RELEASE-NOTES.md         面向维护者：变更清单、自验记录、发布步骤
└── scripts/
    ├── wbcommon.py          共享模块：路径唯一真相源、轮换、脱敏、原子写配置、旅行 API 常量
    ├── checkin.py           签到主程序（默认每次主动轮换）
    ├── travel.py            Buddy 旅行状态机（派猫 / 收猫，v1.4.0 新增）
    ├── desktop_bridge.py    桌面回退通道只读检测（v1.4.0 新增）
    ├── all-in-one.py        统一入口：签到 + 旅行 + 桌面检测 + 自愈（v1.4.0 新增）
    ├── sms-login.py         短信验证码登录 / 续期 / 状态
    ├── setup.py             从 PC 登录态注入（兜底路径）
    ├── doctor.py            环境自检，输出根因分类
    ├── skill_guard.py       多副本扫描，识别「旧版·仅PC令牌」
    └── daily-checkin.sh     定时任务入口（all|checkin|travel，含重试 + 失败后置诊断）
```

---

## 隐私与安全

- **凭证写在配置路径表中所有可写的位置（最多三处）**：Linux root 沙箱的易失目录、技能根、`scripts/` 目录。沙箱重置只丢第一处，后两处还在，不用重新授权。**macOS 上没有 `/root` 那条，实际是两处**——doctor 显示 `2/3` 属正常，不是缺失。
- 文件权限 `0600`，原子写入，写坏一处不影响其他两处。
- 日志和终端输出里所有令牌都是掩码，形如 `eyJhbGci****`。
- 手机号只用于这一次换取令牌，本地不留存；脚本不上传任何内容到第三方。
- 代码全在包里，明文，可以直接打开看它到底发了什么请求、往哪儿发。
- **怀疑泄露的处置**：在 WorkBuddy 客户端退出登录，所有令牌立刻失效。

> 本仓库不含任何 `config.json`、日志或令牌。分发包已排除 `config.json`、`checkin.log`、`last_checkin.json`、`__pycache__`。

---

## 遇到「装好了还是 401」怎么办

**先别重装。** 说一句「帮我体检签到技能」，让它自己告诉你是哪一层出的问题。

标准修复四步，按顺序：

1. **清场** —— 删掉所有旧副本（删前确认目录内无 `config.json`，有的话先复制到技能根）
2. **装一份** —— 只用一个目录名，不要带后缀
3. **新开对话** —— 最容易漏的一步，旧对话读的是旧快照
4. **验身份 + 签一次** —— 确认版本 1.4.4、能力齐全（含 `travel.py` / `all-in-one.py`），再执行

常见症状对照：

| 症状 | 最可能原因 | 处理 |
|---|---|---|
| 手机上提示 401 / 凭证失效 | 读到旧版（只会 PC 令牌） | 四步走，重点是新开对话 |
| AI 让你跑 `setup.py --path ...\.info` | 读到 v1.0.0 / v1.2.0 | 同上；v1.3.0 绝不会要求你在手机上找 PC 文件 |
| 装了新版但行为没变 | 当前对话仍是旧快照 | 新开一个对话 |
| 昨天还好，今天又变旧 | 旧副本未清干净 | 体检确认只剩一份 |
| 每天都要重新登一次 | 无 refresh_token 能力 | 升级到 1.3.0 |
| 签到成功但 `rotated=no` | 无 refresh_token | 补一次短信登录，之后全自动 |
| 提示「轮换停滞超 3 天」 | 定时任务没在跑 | 检查 cron / 自动化任务是否被系统杀掉 |

三条铁律：

1. **一个技能只留一份**。同名目录不是「并存」，是互相覆盖；带后缀的「备份」也是冲突源。
2. **换完技能必须新开对话**。旧对话读的是旧快照，等到明天也不会自动刷新。
3. **凭证不进技能目录以外的任何地方**。`config.json` 权限 0600，不发群、不贴帖、不提交仓库。

---

## 兼容性

- 手机端目前**只验证过安卓**（Termux + WorkBuddy 手机端），iPhone 未验证，建议自己先跑一次再决定是否挂定时任务。
- 电脑端（macOS）可直接运行，通知走 `osascript`；Linux 走 `notify-send`；Termux 走 `termux-notification`。
- 仅在电脑上使用的人没必要装——电脑端本来就有现成路径，多一层反而多一个出错的地方。
- 不愿意把手机号交给一个脚本的人也别装。虽然它只用于换取令牌、本地不留存，但这个判断该由每个人自己做。

---

## 它是怎么被做出来的

这不是一个"设计"出来的技能，是被几次故障逼出来的。过程写在 `SKILL.md` 的「经验教训」里，共 16 条，几条关键的：

- **运行态升级必须回流仓库**。曾有一次升级只发生在沙箱运行时，没提交回技能包，新沙箱拉到的还是旧版，升级全部丢失。
- **运行时脚本不能只放易失目录**，技能目录必须留副本。
- **定义了就要用**。`setup.py` 定义了 `RT_KEYS` 却从没在提取逻辑里使用，登录态里的 refresh_token 被静默丢弃——这类「死代码字段」要在 code review 里查。
- **多副本冲突是「装不上」的头号原因，不是网络问题**。处置顺序永远是：先 `skill_guard` 清场 → 新开对话 → 再查凭证。反过来会浪费大量时间在 401 上打转。
- **关键路径必须与旁路解耦**。签到和旅行曾共用一条通道，目录一删两者同断 6 天；现在是移动主 + 桌面辅。
- **报警与自愈要并存**。只报警会空跑，只自愈会掩盖——自愈要干活，但账要算清楚。

---

## 更新日志

### v1.4.4（2026-12-14）

**主题：把说明改回事实。** 功能一行没动，修的是「文档说的和代码做的不一致」。

- **路径口径**：全文的 `~/.codebuddy/skills/...` 改为 `~/.workbuddy/skills/...`，并用 `ls -d ...workbuddy-mobile-checkin* | head -1` 自动定位，兼容技能市场的 `__skillhub` 后缀目录；CodeBuddy 路径另行注明
- **定时任务指令**：原命令硬编码 `/root/.codebuddy/...`（Linux root 路径，macOS 不存在），改为按技能目录定位的通用写法
- **自愈触发条件写明**：只有手机通道**凭证失效（退出码 2）**才回退桌面；网络/接口失败（退出码 1）只重试、不回退
- **`doctor.py` 修复**：「定时任务入口」检查原先写死 `/root` 路径，在任何非 Linux-root 环境都判红并给出不可用的修复命令；现改为跨平台候选路径 + 可选项（`warn_only`），不再影响健康判定
- **`SKILL.md` description 修正**：原文「手机端/任意环境」「any machine without the WorkBuddy desktop client」与事实相反（本技能需要 WorkBuddy 作宿主），改为「已安装 WorkBuddy 的环境（手机客户端 / 电脑客户端 / 云端沙箱）」
- **经验教训 14 → 16 条**：补上 README 早已引用、但 SKILL.md 中缺失的两条（关键路径与旁路解耦、报警与自愈并存）
- **计数与取值修正**：doctor 检查项「十项」→「十三项」；`TRAVEL_STATUS` 取值表补 `dry_run`；凭证存储「三处」改为「最多三处，macOS 实际两处」

### v1.4.3（2026-12-14）

- **隐私清理**：移除文档与脚本中的个人称呼，`SKILL.md` 的 `author` 由个人名改为公开账号；因 ClawHub 版本号不可复用，重建发布为新版本号
- 功能、退出码契约、自愈行为零改动

### v1.4.2（2026-12-14）

- **命名统一**：中文名统一为「WorkBuddy 手机签到积分」，英文标识统一为 `workbuddy-mobile-checkin`（仓库名 / ClawHub slug / 技能目录 / 文档标题四处一致）
- ClawHub 上重复的旧条目 `wbd-checkin` 已合并，旧链接 307 跳转
- 仅文档与元数据，脚本零改动

### v1.4.1（2026-12-14）

- **说明中英双语**：`SKILL.md` 的 `description` 追加 English summary，ClawHub / 技能市场的列表摘要可中英对照；README 双语（`README.md` / `README.en.md`，顶部徽章切换）此前已就位。
- **仅文档与元数据**：脚本、退出码契约、自愈行为零改动，可直接从 1.4.0 平滑升级。

### v1.4.0（2026-12-14）

**主题：签到与旅行合一，移动主通道 + 桌面回退，报警与自愈并存。**

- **新增** `travel.py`：Buddy 旅行状态机从 `workbuddy-reward-helper` 吸收（`status` → `depart` / `claim`，固定咖啡馆 `location_id=1`，幂等，401 自动轮换重试），退出码契约与 `checkin.py` 一致
- **新增** `desktop_bridge.py`：桌面回退通道**只读**检测——`reward-helper` 技能存在性 + 本地明文备份 token 有效性（同 `reward-helper` 口径四重校验），不写任何文件
- **新增** `all-in-one.py`：统一入口，一条命令完成「签到 + 旅行 + 桌面检测」，输出 `CHECKIN_RESULT` / `TRAVEL_RESULT` / `DESKTOP_RESULT` / `HEALED` / `ALLINONE` 标记行；`--no-heal` 可禁用自愈
- **新增自愈机制**：移动通道凭证失效且桌面备份可用时，自动回退桌面通道补做签到+旅行，输出 `ALLINONE=HEALED` + 报警行，退出码仍为 `0`（业务目标已达成），但问题不会被静默
- `wbcommon.py`：新增旅行 API 常量、`http_get()`、`build_travel_headers()`（Bearer + `X-User-Id` + 专用 UA）
- `doctor.py`：新增「旅行模块」「桌面辅助通道」「统一入口」三项检查；**修复** `rotated_at` 带时区导致 `datetime` 相减报错的 bug
- `daily-checkin.sh`：支持 `all｜checkin｜travel` 三动作，默认 `all`；重试与失败后置诊断对三动作均生效
- `SKILL.md`：升 v1.4.0，补双通道架构、自愈机制、旅行状态机文档
- `README.md` / `README.en.md`：中文为主、英文可切换的双语说明

**设计取舍**：桌面通道做成「检测 + 报警 + 按需自愈」，而不是静默自动切换。静默切换会把凭证链断裂掩盖到下一次双重失效，等于把 24 小时暴露变成无限期潜伏。

**自验记录**：正常路径 `ALLINONE=OK`（签到 SKIP + 旅行 traveling + 桌面 OK）；模拟凭证失效触发自愈 `ALLINONE=HEALED` 并打印报警行；`--no-heal` 只报警不干活；`doctor.py` 十三项检查全部通过（其中「定时任务入口」为可选项，显示 ⚠️ 不影响健康判定）。

### v1.3.0（2026-10-23）

- **新增** `wbcommon.py`：三处配置路径唯一真相源；原子写入 + 字段合并 + 0600 + 旧 refresh_token 自动转存；双令牌轮换（双域名兜底 + 旧令牌备份重试）
- **新增** `skill_guard.py`：全盘扫描同名技能副本，按文件指纹标出「旧版·仅PC令牌」
- `checkin.py`：默认 `--refresh-policy always`，每次运行主动轮换；轮换带 `X-Domain`；RESULT 行新增 `rotated=yes/no`
- `sms-login.py`：重构到 wbcommon，`refresh` 获得双域名 + 旧令牌备份能力
- `setup.py`：修复 refresh_token 被静默丢弃的 bug；补 Windows `%LOCALAPPDATA%` 候选路径
- `doctor.py`：新增「轮换新鲜度」「旧令牌备份」「旧版副本」三项检查
- `daily-checkin.sh`：失败后置 `doctor.py` 根因诊断
- **新增** `USAGE.md`（用户使用说明）

### v1.2.0

- 引入短信验证码登录，手机端不再依赖 PC
- 被动续期 + 三处配置

### v1.0.0

- 初版，只支持读取 PC 桌面端登录态

---

## 致谢

技能由 [@windcool18-maker](https://github.com/windcool18-maker) 维护。故障复盘与设计取舍的原始记录见公众号文章
[《每天领积分总忘记？不用PC，手机自动签到 workbuddy》](https://mp.weixin.qq.com/s/g9eyb029Q2XrRdDSk7HBzA)。

## License

[MIT](LICENSE)
