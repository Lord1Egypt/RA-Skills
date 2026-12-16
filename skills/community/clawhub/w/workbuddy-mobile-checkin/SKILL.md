---
name: workbuddy-mobile-checkin
description: "WorkBuddy 每日签到、积分领取与 Buddy 旅行（派猫猫），运行在已安装 WorkBuddy 的环境里（手机客户端 / 电脑客户端 / 云端沙箱均可）。当用户说签到、每日签到、领积分、查连续签到天数、派猫、收猫时触发。第一步永远是 doctor.py 自检；凭证走短信验证码登录，不依赖桌面登录态、不用保持电脑开机；手机客户端为主通道，仅当手机通道**凭证失效**时才自动退回桌面客户端补做签到与旅行并报警（网络类失败只重试、不回退）；v1.3.0 起每次运行主动双令牌轮换；all-in-one.py 一条命令完成。

EN: WorkBuddy daily check-in, credits and Buddy travel (cat dispatch), running inside an environment where WorkBuddy is already installed (phone client, desktop client, or cloud sandbox). Trigger this when the user says check in, daily check-in, claim credits, check streak, send the cat, or recall the cat. Always run doctor.py first; credentials come from SMS-code login (no desktop login state needed, no need to keep a computer running); the phone client is the primary channel, and only when its credentials fail does it fall back to the desktop client to finish check-in and travel while still alerting (network failures are retried, not failed over); proactive dual-token rotation since v1.3.0; everything in one command via all-in-one.py."
author: windcool18-maker
version: 1.4.4
agent_created: true
---

# WorkBuddy 手机签到积分（双通道 v1.4.4）

> ⚠️ **本文件是分发模板，不包含任何凭证。**
> 首次接触本技能时，**不要**假设"凭证已内置"——先跑 `doctor.py` 判断当前是分发态还是运行态。

## 双通道架构（v1.4.0 起）

| 通道 | 角色 | 实现 | 依赖 |
|------|------|------|------|
| **手机客户端（主）** | 签到 + 旅行 | `checkin.py` + `travel.py`（短信登录双令牌，自动轮换） | 仅需网络；不依赖桌面登录态，不用保持电脑开机 |
| **桌面客户端（辅）** | 回退 + 自愈 | `desktop_bridge.py`（只读检测 reward-helper + 本地明文备份 token） | reward-helper 技能在 + 桌面端登录过 |

统一入口（定时任务推荐）：

```bash
python3 scripts/all-in-one.py          # 签到 + 旅行 + 桌面检测，一条命令
bash    scripts/daily-checkin.sh all   # 同上（含失败重试 2 次 + doctor 根因诊断）
bash    scripts/daily-checkin.sh checkin  # 只签到
bash    scripts/daily-checkin.sh travel   # 只旅行
```

all-in-one.py 输出标记行（定时任务解析用）：
`CHECKIN_RESULT=` / `TRAVEL_RESULT=` / `DESKTOP_RESULT=` / `HEALED=` / `ALLINONE=OK|HEALED|PARTIAL|FAIL`。
退出码：0=全部成功（含幂等 SKIP）或桌面自愈成功（HEALED）；1=部分失败；2=凭证问题且自愈也不可用。

**桌面自愈（v1.1.0，报警与自愈并存）**：移动通道凭证失效（退出码 2）且桌面通道可用时，自动调 reward-helper `main.py all`（WB_REWARD_ALLOW_BACKUP=1）用桌面备份 token 补做签到+旅行，输出 `ALLINONE=HEALED` + 报警行提醒重走短信登录。`--no-heal` 可禁用自愈（仅报警）。**网络/接口类失败（退出码 1）不触发自愈**，由 `daily-checkin.sh` 重试 2 次后报 `PARTIAL`。

旅行状态机（自 reward-helper/travel.py 吸收，决策一致）：
`arrived`→claim 领取；`idle` 且未达上限→depart 派遣（固定咖啡馆 location_id=1）；
`idle` 且达上限→daily_limit_reached；`traveling`→不重复派遣。401 自动轮换重试一次。

## 第 0 步：自检（每次必做）

```bash
python3 "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts/doctor.py"
```

输出分两类，按结论走：

| doctor 结论 | 含义 | 下一步 |
|------------|------|--------|
| ✅ 环境健康 | 凭证已注入 | 直接跑 `checkin.py --no-notify` |
| ⚠️ 凭证未注入（分发态） | 新环境 / 沙箱已重置 | 走下方「短信登录」3 步 |
| ⚠️ 轮换停滞（rotated_at 超 3 天） | 定时任务没在跑，或轮换一直失败 | 手动跑一次 checkin.py 验证，再查调度 |
| ❌ **旧版副本** | 同名旧技能残留，会话可能读到旧逻辑 | 跑 `skill_guard.py` 清理，**然后新开对话** |
| ⚠️ 环境异常 | 脚本缺失 / 网络不通 | 按 doctor 给出的修复项逐条处理 |

**为什么必须有这一步**：v1.0.0 的 SKILL.md 写着"凭证已内置，发起请求即可"，执行者据此直接发请求必然 401，然后陷入"重跑 setup.py"的死循环。自检把这类误判消掉。

## 第 0.5 步：确认自己不是旧版（多副本冲突必查）

```bash
python3 "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts/skill_guard.py"
```

**典型故障场景**：用户在 PC 上装过 v1.0.0（只支持读 PC 登录态），又在手机装了新版。
同名目录互相覆盖 + 会话启动时快照，导致手机上被读到旧逻辑 → 提示 401 或要求
`setup.py --path` 找 PC 文件 → **表现为"只能 PC 签到，手机签不了"**。

**出现以下任一信号，先清场再签到，不要在旧版上继续排障：**

| 信号 | 说明 |
|------|------|
| skill_guard 输出含「旧版·仅PC令牌」 | 必须删除该路径 |
| 版本 < 1.3.0，或缺 `refresh_rotate` 能力 | 重新安装 v1.3.0 包 |
| 扫描到 ≥ 2 个副本 | 只保留一个目录名 `workbuddy-mobile-checkin` |
| 用户描述"手机装好了但还是报 401" | 先查副本冲突，再查凭证 |

**清理后必须新开一个对话**——技能在会话启动时加载，当前对话仍读旧快照，等到明天也不会刷新。

> ⚠️ **看到"请运行 setup.py 从 PC 登录态注入"就说明你在跑旧版**：v1.3.0 的手机端
> 首选路径是短信登录（`sms-login.py`），永不要求用户在手机上找 PC 的 `.info` 文件。

## 签到方案优先级

| 优先级 | 方案 | 命令 | 说明 |
|-------|------|------|------|
| 1 ⭐ | **短信验证码登录** | `sms-login.py send --phone 13xxx` → `verify --code 123456` | 手机端 3 步，拿 accessToken + refreshToken，**不依赖 PC** |
| 2 ⭐ | **双令牌主动轮换**（v1.3.0 核心） | `checkin.py` 默认每次运行自动执行 | 每次运行都换新令牌并回写，链条每天走一遍；断裂 24 小时内必被发现 |
| 3 | 已有凭证直接签到 | `checkin.py` | 日常每日签到 |
| 4 | PC 桌面端登录态 | `setup.py` | 仅 PC 在手边时兜底 |

## 轮换策略（v1.3.0 新增，定时任务必读）

```bash
python3 checkin.py                          # 默认 always：每次运行都轮换（推荐定时任务）
python3 checkin.py --refresh-policy auto    # 过期前 3 天才轮换（省调用）
python3 checkin.py --refresh-policy never   # 纯被动续期（v1.2.0 行为，不推荐）
```

**为什么默认 always**：refresh_token 链条最怕"半年不走一次"。被动等 401 才续期，意味着断裂时可能已断了一个月都没人发现。每天主动走一遍，任何问题（令牌被踢、接口变更、domain 变更）都会在 24 小时内以退出码 2 暴露，并推送通知引导重新登录。代价是每次运行多一次 HTTP 请求，可忽略。

**稳健性设计**：
- 轮换请求带 `X-Domain`，失败自动切换备用域（`www.codebuddy.cn` ↔ `copilot.tencent.com`）
- 旧 refresh_token 自动转存 `refresh_token_prev`，轮换失败时用它兜底重试
- 令牌回写三处配置，原子写入 + 0600，写坏一处不影响其他两处

## 短信登录（首选，3 步）

```bash
cd "$(ls -d ~/.workbuddy/skills/workbuddy-mobile-checkin* | head -1)/scripts"

# 1) 发验证码到手机（有效期约 5 分钟）
python3 sms-login.py send --phone 13xxxxxxxxx
# 2) 用户回复 6 位验证码后换取令牌，自动写入 3 处配置
python3 sms-login.py verify --phone 13xxxxxxxxx --code 123456
# 3) 直接签到（本次运行即完成首次轮换）
python3 checkin.py --no-notify
```

`uid` 自动从 JWT `sub` 提取；`expiresAt` 秒/毫秒自动归一化。

## 失败自救决策树

```
签到失败
├─ 退出码 2 + CREDENTIALS_MISSING → 无配置文件 → 短信登录（方案 1）
├─ 退出码 2 + CREDENTIALS_INVALID → 401/403
│   ├─ 有 refresh_token → checkin.py 已自动轮换重试（含 prev 备份 + 双 domain）
│   └─ 仍失败 → sms-login.py refresh；再失败 → 重走短信登录（约 30 秒）
├─ 退出码 2 + CREDENTIALS_EXPIRED → 过期且轮换未成功 → 同上
├─ 退出码 1 → 网络/服务问题 → daily-checkin.sh 已自动重试 2 次；doctor.py 确认接口可达性
├─ rotated=no 但退出码 0 → 签到成功但轮换没发生（无 RT 或轮换静默失败）→ 尽快补短信登录获得 RT
└─ 脚本不存在 → 技能目录被沙箱重置 → 从仓库重新解包，或跑 doctor.py 看缺哪个
```

## API 一览

| 用途 | 请求 |
|------|------|
| 发验证码 | `POST https://www.workbuddy.cn/v2/plugin/login/send-sms` `{"phone":"..."}` |
| 换令牌 | `POST https://www.workbuddy.cn/v2/plugin/login/token` `{"login_method":"phone","phone":"...","sms_code":"..."}` |
| 轮换续期 | `POST https://copilot.tencent.com/v2/plugin/auth/token/refresh`，headers `X-Refresh-Token` + `X-Auth-Refresh-Source: plugin` + `X-Domain`（失败自动切备用域） |
| 查状态 | `POST https://copilot.tencent.com/v2/billing/meter/checkin-activity-status`，headers `Authorization: Bearer <AT>` / `X-User-Id` / `X-Domain: www.codebuddy.cn` |
| 领积分 | `POST https://copilot.tencent.com/v2/billing/meter/daily-checkin`，headers 同上 |

## 退出码契约（定时任务汇报依据）

| 退出码 | 输出标记 | 汇报口径 |
|-------|---------|---------|
| 0 | `RESULT=OK credit=.. streak_days=.. total_credits=.. rotated=yes/no` | 签到成功 |
| 0 | `RESULT=SKIP streak_days=.. total_credits=.. rotated=yes/no` | 今日已签到，不重复领取 |
| 1 | `RESULT=FAIL reason=.. rotated=..` | 网络/接口失败，稍后重试 |
| 2 | `RESULT=CREDENTIALS_*` | 凭证缺失/失效 → 引导短信登录重新授权 |

## 凭证存储（三处，读写必须一致）

```
/root/.codebuddy/checkin/checkin_config.json     易失目录（仅 Linux root 沙箱存在；macOS 上不写）
<技能根>/config.json                            随技能保留
<技能根>/scripts/config.json                    随技能保留
```

字段：`access_token` / `refresh_token` / `refresh_token_prev`（轮换自动备份）/ `uid` /
`domain` / `enterprise_id` / `expires_at` / `rotated_at`（上次轮换时间）。
**所有以 token 命名的字段都是账号钥匙，整体按敏感数据处理。**
五个脚本统一 import `scripts/wbcommon.py`，三处路径只有这一份定义，杜绝不同步。
**沙箱重置只丢第一处，后两处仍可恢复。** macOS 上没有 `/root` 那条，实际只写后两处（doctor 显示 2/3 属正常）。文件权限 0600。

## 定时任务指令（健壮写法，防沙箱重置）

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

daily-checkin.sh 已内置：失败自动重试 2 次 + 失败后跑 doctor.py 输出根因分类。

## 经验教训（改动前必读）

1. **运行态升级必须回流仓库**：v1.0→v1.2 的升级只发生在沙箱运行时，没提交回技能仓库，导致新沙箱拉到旧版、升级全部丢失。这是 10/19 故障的根本原因。
2. SKILL.md 必须区分**分发态（无凭证）**与**运行态（已注入）**，且把自检设为第 0 步。
3. 运行时脚本不能只放易失目录，技能目录必须留副本。
4. `setup.py` 与 `checkin.py` 的配置路径必须一致，否则"注入成功但签到读不到"。（v1.3.0 起统一收敛到 wbcommon）
5. 占位符（`PASTE_YOUR_ACCESS_TOKEN_HERE`）必须被识别为"未注入"，不能谎报已注入。
6. 凭证发现必须跨平台（Win/macOS/Linux + 递归字段提取），不能只搜 macOS。
7. 写配置要合并旧字段，否则会覆盖丢掉 `refresh_token`。
8. 短信登录是移动端首选；PC 桌面端登录态降级为兜底。
9. 日志与终端输出一律脱敏（`eyJhbGci****`）。
10. 退出码 0/1/2 必须稳定可判，定时任务才能正确汇报。
11. **链式令牌必须主动轮换，不能等 401**：v1.2.0 的被动续期让链条 60 天才走一次，断裂久久无人知。v1.3.0 默认 always 策略，把"发现问题"的时间从 60 天压到 24 小时。
12. **定义了就要用**：v1.2.0 的 setup.py 定义了 RT_KEYS 却从未在提取逻辑里使用，PC 登录态里的 refresh_token 被静默丢弃——这类"死代码字段"要在 code review 里查。
13. **多副本冲突是"装不上"的头号原因，不是网络问题**：用户 PC 装过旧版、手机又装新版时，同名目录覆盖 + 会话启动快照会让手机读到 PC 专用旧逻辑，症状伪装成"凭证失效"。处置顺序永远是**先 skill_guard 清场 → 新开对话 → 再查凭证**，反过来会浪费大量时间在 401 上打转。
14. **旧版必须能被"识别"而不只是被"覆盖"**：清理靠人肉找目录迟早漏，所以内置 skill_guard.py + doctor 的「旧版副本」检查项，用文件指纹（wbcommon.py 是否存在）判定能力，不依赖版本号字符串。

15. **关键路径必须与旁路解耦**：签到和旅行曾共用同一条通道，目录一被删两者同时断 6 天，而人毫不知情。现在拆成「手机客户端主通道 + 桌面客户端旁路」，任意一侧故障不得拖垮另一侧。
16. **报警与自愈要并存**：只报警会空跑（人不在电脑前就一直失败），只自愈会掩盖（凭证链断了没人知道）。自愈要真的干活，但账必须算清楚——所以 `ALLINONE=HEALED` 退出码仍为 0，同时必打报警行。

## 安全规范

- 严禁在回复、日志、文档中出现 token / cookie / uid 原文，展示用掩码。
- 凭证只存上述三处 config.json（0600），**不写入 SKILL.md**，不复制到工作区，不提交仓库。
- 分发的技能包必须排除：`config.json`、`checkin.log`、`last_checkin.json`、`__pycache__`。
- 泄露处置：在 WorkBuddy 客户端退出登录，所有令牌立即失效。
- **清理旧副本前先确认目录内无 `config.json`**：若有，先复制到技能根再删，否则需重新短信登录。

## 相关文档

- `使用说明.md` —— 面向用户：多副本冲突的成因、30 秒体检、四步修复流程、症状对照表、三条铁律
- `发布说明.md` —— 面向维护者：版本变更清单、自验记录、发布步骤
