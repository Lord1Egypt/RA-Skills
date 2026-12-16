# WorkBuddy 手机签到积分 · 用户使用说明

> 适用版本：v1.4.4（功能自 v1.3.0 起一致）｜ 适用平台：**已安装 WorkBuddy 的环境**——手机客户端、电脑客户端、云端沙箱

---

## 一、先搞清楚：为什么会"装到手机却还在用 PC 版"

如果你以前在 PC 上装过签到技能，又在手机上装了新版，可能会遇到：

- 手机上明明装好了，用的时候却提示 **401 / 凭证失效**
- AI 说"我先跑 setup.py 注入凭证"——这是 **v1.0.0 旧逻辑**，只有 PC 才有登录态文件，手机必然失败
- 反复重装也没用，第二天又变回旧的

**根因有三层，叠加后表现为"只能在 PC 签到，手机签不了"：**

| 层 | 机制 | 你会看到的现象 |
|---|---|---|
| ① **同名目录互相覆盖** | 技能按目录名/`name` 字段落地，同名不是"并存"而是"覆盖"。PC 旧版先占位，手机新包装进去后两者混写 | 装了新版，行为还是旧的 |
| ② **会话启动时快照** | 技能列表在**对话开始那一刻**加载。你在对话中途装/换技能，这个对话仍在读旧快照 | 装完当场不生效，必须重开对话 |
| ③ **旧版能力缺失（最关键）** | v1.0.0 只会"读 PC 登录态文件"，没有任何手机端登录能力。它一旦被读到，手机上 100% 无法签到 | 提示 401，或让你"重跑 setup.py"死循环 |

> 关键认知：**不是"新版没装上"，而是"新旧同时在，被抽中旧的那个"。**
> 所以解决办法不是"再装一遍"，而是**先清场，再确认身份**。

---

## 二、30 秒自检：我当前生效的是哪个版本？

在对话里直接说：

```
帮我体检签到技能
```

AI 会跑 `skill_guard.py`，输出类似：

```
（以下为 Linux 沙箱示例输出；macOS 上路径形如 ~/.workbuddy/skills/workbuddy-mobile-checkin__skillhub）
当前技能目录: /root/.codebuddy/skills/workbuddy-mobile-checkin
当前版本:     1.3.0（要求 ≥ 1.3.0）
当前能力:     sms_login, refresh_rotate, doctor

关键能力自检:
  ✅ 短信登录（不依赖桌面登录态，不用保持电脑开机）
  ✅ 双令牌主动轮换（长期不断签）
  ✅ 版本号 ≥ 1.3.0

扫描到 2 个签到技能副本:
状态             目录名                        版本     路径
旧版·仅PC令牌      workbuddy-mobile-checkin     1.0.0   /root/.codebuddy/skills/workbuddy-mobile-checkin
当前生效          workbuddy-mobile-checkin     1.3.0   /root/.codebuddy/skills/workbuddy-mobile-checkin-new
```

**判读规则（只看两个字段）：**

| 看到什么 | 含义 | 要做的事 |
|---|---|---|
| 版本 ≥ **1.3.0** 且 `refresh_rotate` ✅ | 正常 | 无需处理 |
| 版本 **1.0.0 / 1.2.0**，或没有 `refresh_rotate` | 旧版 | 按第三节清理 |
| 出现 **"旧版·仅PC令牌"** 字样 | 有旧副本残留 | 按第三节清理后**重开对话** |
| 出现 **两个及以上副本** | 冲突 | 只保留一个，删其余 |

---

## 三、标准修复流程（四步，按顺序做）

### 第 1 步：清场——删掉所有旧副本

让 AI 执行（**先看清单，确认路径后再删**）：

```
帮我体检签到技能，把非当前版本的副本列出来
```

确认清单后，删除 AI 给出的路径。手工执行示例：

```bash
# 手机 Termux / 沙箱环境
rm -rf ~/.workbuddy/skills/workbuddy-mobile-checkin      # 旧版目录

# 如果旧版是带后缀的（例如 -old / _v1.0）
ls ~/.workbuddy/skills/ | grep -i checkin                # 先看有哪些
```

> ⚠️ **删前必看**：确认路径里没有你的 `config.json`（凭证）。如果即将删掉的目录里有凭证，
> 先把它复制到技能根目录 `config.json` 再删，否则要重新短信登录一次。

### 第 2 步：装新版——只装一份

```bash
unzip workbuddy-mobile-checkin-v1.3.0.zip -d ~/.workbuddy/skills/
# 得到 ~/.workbuddy/skills/workbuddy-mobile-checkin/
```

**安装纪律（很重要）：**
- 全程只用一个目录名：`workbuddy-mobile-checkin`
- 不要用 `-new` / `-v2` / `-bak` 之类后缀"并存"，那只会制造第二个冲突源
- 备份旧包请挪到技能目录**之外**（例如 `~/Downloads/`）

### 第 3 步：**新开一个对话**（这一步最容易漏）

技能在会话启动时加载。**当前对话读完的还是旧快照，必须新开一个对话**，新版才真正生效。
这不是玄学，是加载时机决定的——很多人"装了没效果"就是卡在这一步。

### 第 4 步：验身份 + 签一次

在新对话里说：

```
帮我体检签到技能，然后签到
```

AI 应先确认版本 1.3.0、能力齐全，再执行签到。看到下面这行即成功：

```
RESULT=OK credit=100 streak_days=5 total_credits=500 rotated=yes
```

`rotated=yes` 表示本次已完成双令牌轮换——这是"长期全自动"的正常状态。

---

## 四、手机端首次授权（只做一次）

旧版之所以"只能在 PC 签到"，就是因为它没有这个能力。v1.3.0 起，手机端**完全不需要 PC**：

### 方式 A：让 AI 代办（推荐）

```
帮我用短信登录，手机号 138****5678
```

AI 执行 `sms-login.py send`，你收到验证码后回复：

```
验证码 123456
```

AI 执行 `verify`，令牌自动写入三处配置，随后自动签到。

### 方式 B：自己跑命令

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"
python3 sms-login.py send --phone 138xxxxxxxx
python3 sms-login.py verify --phone 138xxxxxxxx --code 123456
python3 checkin.py --no-notify
```

**授权成功后你不需要再做任何事**：之后每天运行都会自动轮换令牌，

```
refresh_token ──换──► 新 access + 新 refresh ──► 回写配置 ──► 签到
```

链条每天走一遍，断了 24 小时内就会被发现并通知你。

---

## 五、设置每日自动签到（手机端）

### Termux（安卓）

```bash
pkg install python cronie termux-services
mkdir -p ~/.workbuddy/checkin
cp ~/.workbuddy/skills/workbuddy-mobile-checkin/scripts/daily-checkin.sh ~/.workbuddy/checkin/
sv-enable crond
crontab -e
# 加一行：每天 08:00
0 8 * * * bash ~/.workbuddy/checkin/daily-checkin.sh >> ~/.workbuddy/checkin/cron.log 2>&1
```

**保活**：设置 → 应用 → Termux → 电池 → 无限制（否则系统杀后台，会漏签）。

### WorkBuddy 自动化任务

用技能里给出的健壮指令（自动回落，防目录重置）：

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

`all` = 签到 + 旅行 + 桌面检测（v1.4.0 默认），也可换 `checkin`（只签到）/ `travel`（只旅行）。

退出码只有三种，汇报口径固定：

| 退出码 | 输出 | 含义 | 你该做什么 |
|---|---|---|---|
| 0 | `RESULT=OK / SKIP`、`ALLINONE=OK / HEALED` | 签到成功 / 今日已签 / 桌面自愈补做成功 | 不用管；`HEALED` 见第九节 |
| 1 | `RESULT=FAIL`、`ALLINONE=PARTIAL` | 网络或服务抖动 | 不用管，脚本已自动重试 2 次 |
| 2 | `RESULT=CREDENTIALS_*`、`ALLINONE=FAIL` | 凭证失效（且自愈不可用） | 回第四节重新短信登录（约 30 秒） |

---

## 六、常见症状对照表

| 症状 | 最可能原因 | 处理 |
|---|---|---|
| 手机上提示 401 / 凭证失效 | 读到旧版（只会 PC 令牌） | 第三节四步走，重点是新开对话 |
| AI 让我跑 `setup.py --path ...\.info` | 读到 v1.0.0/v1.2.0 | 同上；v1.3.0 绝不会要求你在手机上找 PC 文件 |
| 装了新版但行为没变 | 当前对话仍是旧快照 | 新开一个对话 |
| 昨天还好，今天又变旧 | 旧副本未清干净，被重新加载 | 体检确认只剩一份 |
| 每天都要重新登一次 | 旧版无 refresh_token 能力 | 升级到 1.3.0（双令牌自动轮换） |
| 签到成功但 `rotated=no` | 无 refresh_token | 补一次短信登录，之后即全自动 |
| 提示"轮换停滞超 3 天" | 定时任务没在跑 | 检查 cron / 自动化任务是否被系统杀掉 |
| 旅行一直 `traveling`，收不到奖励 | 旅行时长服务端浮动 1–4 小时 | 正常，不是失败；次日或午后再次执行即可领取 |
| 输出 `ALLINONE=HEALED` | 移动通道凭证失效，已用桌面备份 token 补做 | **任务已完成**，但要重走一次短信登录恢复主通道（见第九节） |
| `DESKTOP_RESULT=NO_SKILL / NO_TOKEN` | 没装 `reward-helper` 或桌面备份 token 失效 | 只影响"自愈"能力，不影响签到与旅行；纯手机环境属正常 |

---

## 七、三条铁律（贴在这，别忘了）

1. **一个技能只留一份**。同名目录不是"并存"，是互相覆盖；带后缀的"备份"也是冲突源。
2. **换完技能必须新开对话**。旧对话读的是旧快照，等到明天也不会自动刷新。
3. **凭证不进技能目录以外的任何地方**。`config.json` 权限 0600，不发群、不贴帖、不提交仓库。
   怀疑泄露：在 WorkBuddy 客户端退出登录，所有令牌立刻失效。

---

## 八、给维护者的补充说明（为什么这次能根治）

| v1.2.0 | v1.3.0 |
|---|---|
| 旧副本混入后无法自我识别 | `skill_guard.py` 全盘扫描所有副本，标出"旧版·仅PC令牌" |
| doctor 只查自己，不查别人 | doctor 新增「旧版副本」检查项 |
| 版本只写在 SKILL.md，容易被覆盖忽略 | `_meta.json` + SKILL.md 双处版本，代码层校验 ≥ 1.3.0 |
| 能力差异靠人记 | 用文件指纹判定能力（`wbcommon.py` 存在 = 有主动轮换） |

**能力指纹**（用于判断"这是不是旧版"）：

| 文件 | 代表能力 |
|---|---|
| `scripts/wbcommon.py` | 双令牌主动轮换（v1.3.0 独有） |
| `scripts/sms-login.py` | 手机端短信登录（v1.2.0 起） |
| `scripts/travel.py` + `scripts/all-in-one.py` | 签到+旅行双通道、桌面自愈（v1.4.0 独有） |
| 仅有 `scripts/setup.py` | 只能读 PC 登录态 → **旧版** |

---

## 九、v1.4.0 新东西：派猫猫与双通道

### 一条命令做完两件事

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"
python3 all-in-one.py        # 签到 + 派猫/收猫 + 桌面检测
```

| 参数 | 作用 |
|---|---|
| `--no-travel` | 只签到 |
| `--no-checkin` | 只旅行 |
| `--no-heal` | 关掉自愈，凭证失效只报警不干活 |
| `--json` | 只输出 JSON 汇总（脚本对接用） |

### 输出怎么看

一行结论 + 几行标记：

```
签到：SKIP（今日已签，连续 71 天）
旅行：已派遣至咖啡馆，预计 13:19 到达
CHECKIN_RESULT=0
TRAVEL_RESULT=0
TRAVEL_STATUS=departed
DESKTOP_RESULT=OK
HEALED=no
ALLINONE=OK
```

| 旅行状态 | 含义 | 要不要管 |
|---|---|---|
| `departed` | 刚派出去 | 不用 |
| `traveling` | 还在路上（1–4 小时浮动） | 不用，下次执行再收 |
| `claimed` | 已领取奖励 | 不用 |
| `daily_limit_reached` | 今日旅行已完成 | 不用 |
| `failed` | 接口失败 | 看 `TRAVEL_RESULT`，一般下次执行自愈 |

### `HEALED=yes` 是什么意思

移动通道的短信令牌失效了，但因为桌面上装着 `workbuddy-reward-helper` 且本地备份 token 还有效，脚本**自动用桌面通道把你的签到和派猫补做完了**。

- **任务算完成**（所以退出码是 0，不用怀疑）
- **但你必须做一件事**：重走一次短信登录，把移动主通道救回来

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"
python3 sms-login.py send   --phone 13xxxxxxxxx
python3 sms-login.py verify --phone 13xxxxxxxxx --code 123456
```

约 30 秒。不做也不会立刻出事——桌面通道还能扛，但下次桌面备份也过期时，两条通道会一起断。**这就是为什么自愈必须同时报警，而不是悄悄换个通道继续跑。**

### 桌面通道是"可选"的

纯手机环境（没有电脑、没装 `workbuddy-reward-helper`）完全没问题：`DESKTOP_RESULT=NO_SKILL` 只是一句提示，签到和旅行照跑。桌面通道的唯一作用是——主通道意外失效时，能替你顶一次。
