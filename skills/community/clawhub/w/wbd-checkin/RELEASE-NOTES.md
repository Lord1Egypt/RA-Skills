# WorkBuddy 手机签到积分 · 发布说明

> 发布日期：2026-12-14 ｜ 适用：已安装 WorkBuddy 的环境（手机客户端为主通道，电脑客户端为回退自愈）｜ 基线版本：v1.3.0

> **最新：v1.4.4（2026-12-14）文档口径修正补丁**
> - 修正 `SKILL.md` description：「手机端/任意环境」「any machine without the WorkBuddy desktop client」与事实相反——本技能需 WorkBuddy 作宿主，改为「已安装 WorkBuddy 的环境（手机客户端 / 电脑客户端 / 云端沙箱）」。
> - 全文路径由 `~/.codebuddy/skills/...` 改为 `~/.workbuddy/skills/...`，并统一用 `ls -d ...workbuddy-mobile-checkin* | head -1` 定位，兼容市场安装的 `__skillhub` 后缀。
> - 定时任务指令去掉硬编码 `/root/.codebuddy/...`（macOS 不存在），改为按技能目录定位。
> - `doctor.py`：「定时任务入口」检查原先写死 `/root` 路径，非 Linux-root 环境必红且修复命令不可用；改为跨平台候选 + `warn_only`，不再影响健康判定。
> - 经验教训 14 → 16 条（补上 README 早已引用的「关键路径与旁路解耦」「报警与自愈并存」）。
> - 计数修正：doctor「十项」→「十三项」；`TRAVEL_STATUS` 补 `dry_run`；凭证「三处」→「最多三处，macOS 实际两处」。
> - **功能零改动**：脚本仅 `doctor.py` 该项检查的逻辑修正，签到/旅行/退出码契约/自愈行为不变。

> **历史：v1.4.3（2026-12-14）隐私清理重建补丁**
> - 移除文档与脚本中的个人称呼（自愈段落、架构标题、`all-in-one.py` docstring），架构标题不再挂旧版本号。
> - `SKILL.md` 的 `author` 由个人名改为公开账号 `windcool18-maker`。
> - 功能、退出码契约、自愈行为**零改动**；因 ClawHub 版本号不可复用，重建发布为 1.4.3。

> **历史：v1.4.2（2026-12-14）命名统一补丁**
> - 中文名统一为 **WorkBuddy 手机签到积分**，英文标识统一为 **workbuddy-mobile-checkin**——GitHub 仓库名、ClawHub slug、技能目录名、各文档一级标题四处一致。
> - ClawHub 上重复的旧条目 `wbd-checkin`（停在 v1.3.2）已合并进 `workbuddy-mobile-checkin`，旧链接 307 跳转，历史访问与已安装用户不断链。
> - 脚本、退出码契约、自愈行为零改动；本次仅文档与元数据（1.4.1 → 1.4.2）。


> **v1.4.1（2026-12-14）补丁**：仅文档与元数据 —— `SKILL.md` 的 `description` 改为中英双语（供 ClawHub 列表双语展示），版本号 1.4.0 → 1.4.1；脚本、退出码契约、自愈行为零改动。

## 一、本版本要解决的真正问题

v1.3.0 已经把「签到」做成了零 PC 依赖的全自动链条：短信登录拿双令牌、每次运行主动轮换、24 小时内暴露断裂。日常跑没问题。

但把「签到 + 领积分 + Buddy 旅行」当成一整套日常来用，暴露出三个结构性问题：

1. **核心与边缘共用一条通道**。签到在移动端，Buddy 旅行（派猫/收猫）却只有桌面端 `workbuddy-reward-helper` 技能才有。结果是一条通道坏了，两件事同时断——真实发生过：技能目录被清理，签到和旅行一起静默失败 **6 天**，直到有人去看才被发现。
2. **旅行能力没有归属**。想派猫就必须留着 `reward-helper`、必须开着电脑、必须指望它的本地明文备份 token 还有效。一个「顺手的小功能」把整条签到链路拖回了 PC 依赖。
3. **「报警」和「自愈」被当成二选一**。只报警不干活 → 任务空跑，积分白丢；只自愈不报警 → 问题被掩盖，直到两套凭证同时失效那天一起死。两者都不对。

**v1.4.0 的思路：把旅行吸收进来，让核心路径自己扛；桌面退成只读的回退与诊断通道；然后让「干活」和「报警」同时发生。**

## 二、v1.4.0 变更清单

| 文件 | 变更 |
|------|------|
| `scripts/travel.py` | **新增**。Buddy 旅行状态机自 `workbuddy-reward-helper/scripts/travel.py` 吸收：`status` → `arrived` 领取 / `idle` 未达上限派遣 / `idle` 达上限 `daily_limit_reached` / `traveling` 不重复派遣；固定咖啡馆 `location_id=1`；幂等；401 自动轮换重试一次；退出码契约与 `checkin.py` 一致（0/1/2） |
| `scripts/desktop_bridge.py` | **新增**。桌面辅助通道**只读**检测：定位 `workbuddy-reward-helper` 技能目录 + 扫描本地明文备份 token（同 reward-helper 口径的多重校验：同 uid、同域名、未过期），**不写任何文件**，不接管流程 |
| `scripts/all-in-one.py` | **新增**。统一入口：一次完成「签到 + 旅行 + 桌面检测」，输出标记行 `CHECKIN_RESULT` / `TRAVEL_RESULT` / `TRAVEL_STATUS` / `DESKTOP_RESULT` / `HEALED` / `ALLINONE`；`--no-checkin` / `--no-travel` / `--json` / **`--no-heal`** |
| `scripts/all-in-one.py`（续） | **新增自愈机制**：移动通道凭证失效（退出码 2）**且**桌面通道可用时，自动调 `reward-helper main.py all`（`WB_REWARD_ALLOW_BACKUP=1`）用桌面备份 token 补做签到+旅行，输出 `ALLINONE=HEALED` + 报警行，退出码 **0**（业务目标已达成，但问题必须被看见） |
| `scripts/wbcommon.py` | 新增旅行 API 常量（`TRAVEL_STATUS/DEPART/CLAIM_API`）、`TRAVEL_UA`、`TRAVEL_LOCATION_ID`、`http_get()`、`build_travel_headers()`（Bearer + `X-User-Id` + 专用 UA） |
| `scripts/doctor.py` | 新增 3 项检查：「旅行模块」（travel.py + wbcommon 常量）、「桌面辅助通道」（reward-helper + 有效备份）、「统一入口」（all-in-one.py）；必需脚本清单补 3 个；**修复 bug**：`rotated_at` 带 `+08:00` 时区，与 naive `datetime.now()` 相减抛异常，改为时区感知比较 |
| `scripts/daily-checkin.sh` | 支持 `all｜checkin｜travel` 三动作（默认 `all`），重试与失败后置 `doctor.py` 根因诊断对三动作均生效 |
| `SKILL.md` | version 1.4.0；新增「双通道架构」章节（主/辅职责表、统一入口、自愈机制、旅行状态机）；新增经验教训 #15（关键路径必须与旁路解耦）#16（报警与自愈要并存） |
| `README.md` | v1.4.0：新增「签到与旅行合一，失效会自动回退」设计章节、自愈决策表、`all-in-one` 标记行契约、命令速查与目录结构更新、变更日志 |
| `USAGE.md` | 补 v1.4.0 用法：`all` 统一入口、自愈结果怎么看、旅行「还在路上」不是失败 |
| `_meta.json` | version 1.3.0 → 1.4.0 |

### 双通道职责（一句话版）

| 通道 | 角色 | 实现 | 依赖 |
|------|------|------|------|
| **移动（主）** | 签到 + 旅行，全部功能 | `checkin.py` + `travel.py`（短信登录双令牌，每次运行自动轮换） | 仅网络，零 PC |
| **桌面（辅）** | 仅检测 + 自愈补做 | `desktop_bridge.py`（只读检测）/ `reward-helper main.py all`（仅自愈时调用） | reward-helper 技能在 + 桌面端登录过 |

## 三、从 v1.3.0 升级（config.json 完全兼容）

```bash
# 1) 解包覆盖（保持目录名不变，不要加 -v2 / -new 后缀）
unzip workbuddy-mobile-checkin-v1.4.0.zip -d ~/.codebuddy/skills/

# 2) 自检（应看到「旅行模块」「桌面辅助通道」「统一入口」三项）
python3 ~/.codebuddy/skills/workbuddy-mobile-checkin/scripts/doctor.py

# 3) 跑一次统一入口（签到幂等：今天签过会 SKIP，不会重复领取）
python3 ~/.codebuddy/skills/workbuddy-mobile-checkin/scripts/all-in-one.py
```

凭证无需任何迁移：`config.json` 结构未变，`travel.py` 复用同一份 `access_token` / `uid` / `domain`。
升级后第一次运行若输出 `TRAVEL_STATUS=departed`（刚派遣）或 `traveling`（还在路上），均属正常。

> 桌面回退是**可选**的。没有装 `workbuddy-reward-helper` 的纯手机环境，`DESKTOP_RESULT=NO_SKILL` 只是提示，不影响签到与旅行。

## 四、定时任务（改成 `all`，一条命令管两件事）

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

`all` = 签到 + 旅行 + 桌面检测。也可写 `checkin`（只签到）或 `travel`（只旅行）。

建议两次调度：

| 时刻 | 动作 | 说明 |
|---|---|---|
| 早间 | `all` | 签到 + 派猫出门 |
| 午后 | `all` | 签到幂等 SKIP + 收猫领奖励（旅行时长服务端浮动 1–4 小时，`traveling` 属正常） |

任何一步失败都有明确退出码，调度方只需认 `0/1/2`；`HEALED=yes` 时必须报警并提示重走短信登录。

## 五、发布前自验记录（2026-12-14，本机实测）

| 验证项 | 方法 | 结果 |
|---|---|---|
| 语法 | `ast.parse` 全量脚本（不产 `__pycache__`） | ✅ 通过 |
| 正常路径 | `all-in-one.py` 实跑 | ✅ `ALLINONE=OK`：签到 `SKIP`（连续 71 天 / 7100 分，`rotated=yes`）+ 旅行 `traveling`（猫 13:19 到达）+ `DESKTOP_RESULT=OK`（2 份有效备份，最新到期 2027-06-23） |
| **自愈路径** | 注入失效 token 模拟移动凭证失效 | ✅ 第 4 步自动触发 → 桌面通道补做成功 → `ALLINONE=HEALED` + 报警行，退出码 0 |
| 禁自愈 | `--no-heal` 同条件复跑 | ✅ 只报警不干活，`ALLINONE=FAIL` |
| 无副作用 | 自愈测试后复跑真实通道 | ✅ `ALLINONE=OK`，凭证链未受影响 |
| doctor | 十项检查 | ✅ 结论「环境健康」，含新增 3 项 |
| 泄漏自检 | 全包 grep `eyJ` / `config.json` / `*.bak` / 日志 | ✅ 无明文令牌、无凭证文件、无 `__pycache__`、无编辑备份 |

## 六、上传到技能仓库

打包产物：`workbuddy-mobile-checkin-v1.4.0.zip`（需过泄漏自检）

1. 浏览器打开 **https://www.skillhub.cn/publish**（需登录技能作者账号）
2. 选择「更新已有技能」，slug 填 `workbuddy-mobile-checkin`
3. 上传 zip，版本号确认 `1.4.0`，发布
4. 发布后在技能详情页确认文件列表：`scripts/` 下应有 **10 个文件**
   （`wbcommon.py` / `checkin.py` / `travel.py` / `desktop_bridge.py` / `all-in-one.py` /
   `sms-login.py` / `setup.py` / `doctor.py` / `skill_guard.py` / `daily-checkin.sh`），
   缺 `travel.py` 或 `all-in-one.py` 说明传错了包（只传了 1.3.0 的包）。

> 自动化会话内上传会被沙箱策略拦截（auth.proxy 对上传路径返回 403），上传动作需本人在浏览器完成。
> GitHub 仓库同步需单独 push，两者不是同一条链路。

## 七、已知权衡（不阻断发布，写在这里备查）

- **自愈成功后退出码仍为 0**：有人认为凭证失效就该返回 2。取舍是——业务目标（签到+派猫）确实达成了，报 2 会让调度方把「已完成」当「失败」；但报警行与 `HEALED=yes` 不会省，下次运行还会再次尝试移动通道，问题不会潜伏。
- **桌面通道只检测不自愈时静默失败**：检查本身失败（异常）只 warn，不阻断——诊断信息不该把签到拖下水。
- **旅行时长浮动（服务端 1–4 小时）**：午后调度命中 `traveling` 是常态，不是 bug。奖励可次日领取，不会丢失。
- **桌面回退依赖 `reward-helper` 的本地明文备份 token**：该 token 目前主份到期 2027-01-06，滚动备份多为 2026-11-09（实测仍有效，说明该口径偏保守）。若客户端登录态变更导致备份全失效，自愈能力降级，但移动主通道不受影响。
- **旅行接口 UA 硬编码 `WorkBuddy/5.3.14`**：服务端若校验 UA 版本，需随客户端升级更新，否则旅行步骤会以 `TRAVEL_RESULT=1` 暴露，签到不受影响。

---

# 附录 · v1.3.0 发布说明（历史存档）

> 发布日期：2026-10-23 ｜ 适用：手机端 WorkBuddy（移动优先）｜ 基线版本：v1.2.0

## 一、本版本要解决的真正问题

v1.2.0 已经能做"短信登录 + 被动续期 + 三处配置"，日常能跑。但把它放到
"长期全自动"的尺度上看，有三个会在第 30~60 天集中爆发的问题：

1. **链条半年不走一次**。v1.2.0 的 refresh 只在 access_token 401 时才触发，
   意味着 refresh_token 链条平均 60 天才被走一遍。链条真的断了（被踢下线、
   接口变更、domain 变更），可能要过一个多月才在某个 401 里暴露，
   而那时连签已经断了，积分已经丢了。
2. **refresh 请求不稳定**。v1.2.0 的 checkin.py 轮换请求**没带 X-Domain**
   （sms-login.py 带了，两个脚本行为不一致），个别账号/域名下直接失败。
3. **PC 登录态里的 refresh_token 会被静默丢掉**。v1.2.0 的 setup.py 定义了
   `RT_KEYS`，但 `deep_extract` 从未匹配它——从登录态文件/JSON 注入时，
   access_token 进配置了，refresh_token 没了，自动续期从起点就断。

外加一个结构性问题：四个脚本各自复制了一份 `CONFIG_PATHS` 和一套读写逻辑，
v1.2.0 经验教训 #4 反复强调"路径必须一致"——靠人记，不如靠代码保证。

**v1.3.0 的思路：把"被动续期"改成"主动轮换"，把重复代码收敛成唯一真相源。**

## 二、v1.3.0 变更清单

| 文件 | 变更 |
|------|------|
| `scripts/wbcommon.py` | **新增**。共享模块：三处配置路径唯一真相源；原子写入 + 字段合并 + 0600 + 旧 refresh_token 自动转存 `refresh_token_prev`；双令牌轮换 `rotate_tokens()`（X-Domain 兜底 + 旧令牌备份重试 + rotated_at 记录）；脱敏 / JWT 解析 / 递归提取 / 过期归一化 |
| `scripts/checkin.py` | **核心升级**。新增 `--refresh-policy always/auto/never`，默认 **always**：每次运行先主动轮换再签到；轮换请求带 X-Domain 且失败自动切备用域；RESULT 行新增 `rotated=yes/no`；401/403 被动兜底保留 |
| `scripts/sms-login.py` | 重构到 wbcommon；`verify` 成功记录 `rotated_at`（链条起点）；`refresh` 复用 `rotate_tokens`，获得双 domain + 旧令牌备份能力；`status` 展示上次轮换时间 |
| `scripts/setup.py` | **修复 RT 丢失 bug**：`deep_extract` 补上 `refresh_token` / `refresh_token_prev` / `rotated_at` 提取；候选路径补 Windows `%LOCALAPPDATA%`；写入走 wbcommon |
| `scripts/doctor.py` | 新增「轮换新鲜度」检查（rotated_at 超 3 天未更新 → 告警，说明调度没跑或轮换一直失败）和「旧令牌备份」检查；必需脚本清单加 wbcommon.py；结论分支补"仅有 RT 可恢复" |
| `scripts/daily-checkin.sh` | 失败后置 doctor.py 根因诊断（汇报直接带病因） |
| `scripts/skill_guard.py` | **新增**。全盘扫描所有签到技能副本（多目录/多命名），按文件指纹判定能力，标出「旧版·仅PC令牌」，输出版本表与可执行清理命令；解决"PC 装过旧版 + 手机装新版 → 手机端被读到旧逻辑签不了到" |
| `scripts/doctor.py`（续） | 新增「旧版副本」检查项（调用 skill_guard.scan），旧版残留直接标红 |
| `USAGE.md`（原 `使用说明.md`） | **新增**。面向用户：多副本冲突三层根因、30 秒体检、四步修复（清场→装一份→**新开对话**→验身份）、症状对照表、三条铁律 |
| `SKILL.md`（续） | 新增「第 0.5 步：确认自己不是旧版」；经验教训 #13（多副本冲突是"装不上"头号原因）#14（旧版要能被识别而非仅被覆盖） |
| `SKILL.md` | version 1.3.0；新增「轮换策略」章节；决策树补 rotated=no 分支；经验教训 #11（链式令牌必须主动轮换）#12（定义了就要用——祭天台 RT_KEYS 死代码）；凭证字段表补新字段 |
| `_meta.json` | version 1.2.0 → 1.3.0 |

## 三、从 v1.2.0 升级（config.json 完全兼容）

```bash
# 1) 解包覆盖（保持目录名）
unzip workbuddy-mobile-checkin-v1.3.0.zip -d ~/.codebuddy/skills/

# 2) 自检
python3 ~/.codebuddy/skills/workbuddy-mobile-checkin/scripts/doctor.py

# 3) 跑一次（自动补齐新字段：rotated_at、refresh_token_prev）
python3 ~/.codebuddy/skills/workbuddy-mobile-checkin/scripts/checkin.py --no-notify
```

旧 config.json 无需手工改：首次轮换成功后 `rotated_at` / `refresh_token_prev`
自动写入；升级后第一次 doctor 提示"从未轮换"属正常，跑一次 checkin.py 即消。

## 四、定时任务（与 v1.2.0 相同的指令，行为更强）

```
SK=$(ls -d "$HOME"/.workbuddy/skills/workbuddy-mobile-checkin*/ 2>/dev/null | head -1); bash "${SK}scripts/daily-checkin.sh" all
```

每天一次的执行时序：**轮换令牌 → 回写三处配置 → 查状态 → 签到/跳过 → 汇报**。
任何一步失败都有明确退出码；调度方只需认 0/1/2。

## 五、发布前自验记录（2026-10-23，本机实测）

| 验证项 | 方法 | 结果 |
|---|---|---|
| 语法 | `python3 -m py_compile` 全部 6 个脚本 | ✅ 通过 |
| 分发态自检 | 无 config 环境跑 doctor.py | ✅ 正确输出"凭证未注入（分发态）"，退出码 1 |
| **多副本冲突检测** | 在存在 v1.0.0 旧副本的真实环境跑 skill_guard.py | ✅ **真实复现用户故障**：正确识别 `/root/.codebuddy/skills/workbuddy-mobile-checkin` 为「旧版·仅PC令牌 @1.0.0」，输出版本表 + 清理命令，退出码 1；doctor 同步标红「旧版副本」 |
| 轮换失败路径 | 伪造 refresh_token 实跑 checkin.py | ✅ 打满 域名×令牌 全部组合后以 `RESULT=CREDENTIALS_INVALID` + 退出码 2 退出（真实接口返回 401，非模拟） |
| 配置写入 | 单元级验证 write_configs 合并/备份/原子写 | ✅ 旧 RT 正确转存 refresh_token_prev |
| 泄漏自检 | 全包 grep `eyJ` / config.json / 日志文件 | ✅ 无明文令牌、无凭证文件、无 `__pycache__` |

## 六、上传到技能仓库

打包产物：`workbuddy-mobile-checkin-v1.3.0.zip`（已通过泄漏自检）

1. 浏览器打开 **https://www.skillhub.cn/publish**（需登录技能作者账号）
2. 选择「更新已有技能」，slug 填 `workbuddy-mobile-checkin`
3. 上传 zip，版本号确认 `1.3.0`，发布
4. 发布后在技能详情页确认文件列表：`scripts/` 下应有 **7 个文件**
   （wbcommon.py / checkin.py / sms-login.py / setup.py / doctor.py / skill_guard.py / daily-checkin.sh），
   缺 wbcommon.py 或 skill_guard.py 说明传错了包。

> 自动化会话内上传会被沙箱策略拦截（auth.proxy 对上传路径返回 403），上传动作需本人在浏览器完成。

## 七、已知权衡（不阻断发布，写在这里备查）

- **always 策略多一次 HTTP 请求/天**：可忽略，换来 24 小时故障发现半径。
- **轮换成功后若三处配置全部写坏**（磁盘满等极端情况）：下次运行会用配置里旧的
  refresh_token——若服务端是单次有效设计，会失败并回退 `refresh_token_prev`，
  仍失败则退出码 2 引导重登。三处同时写坏概率极低，且最坏结局与 v1.2.0 相同
  （重登），不会更差。
- **X-Domain 双域名兜底**是经验值，非官方文档；个别账号两个域都拒时以退出码 2
  暴露，不静默。
