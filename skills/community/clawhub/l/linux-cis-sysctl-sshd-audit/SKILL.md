---
name: linux-cis-sysctl-sshd-audit
display_name: "Linux 系统内核参数（sysctl）、SSHD 与账户密码基线（CIS）静态加固审计器"
version: "1.0.0"
description: "Offline Linux snapshot checks with weighted readiness scoring and conflict detection."
description_zh: "离线核验单机 SSHD、内核、账户策略与文件风险标记，输出逐项证据和准备度。"
---
# Linux 静态加固辅助预审

适用于交付自检、变更复核。仅供静态辅助预审，不代表运行状态、最终审计结论或官方 CIS 认证。
不执行系统命令，不读取实际账户或扫描文件，不涉及等保问卷和防火墙 ACL。
下列全部阈值、枚举、严重性与权重均为**拟议 / PENDING_POLICY_PARAM**，未绑定特定发行版或 CIS 版本。

## 使用示例

进入技能目录，使用 Python 3.10+。将下面的 JSON 保存为 UTF-8 文件 `snapshot.json`。

```json
{
  "is_router": false,
  "sshd_config": "PermitRootLogin no\nPasswordAuthentication no\nPermitEmptyPasswords no\nProtocol 2\nCiphers aes256-ctr\nMACs hmac-sha2-512\nMaxAuthTries 4\nClientAliveInterval 300\nAllowTcpForwarding no",
  "sysctl_conf": "net.ipv4.ip_forward=0\nnet.ipv4.conf.all.rp_filter=1\nnet.ipv4.tcp_syncookies=1\nnet.ipv4.conf.all.accept_redirects=0\nnet.ipv4.conf.all.accept_source_route=0\nkernel.randomize_va_space=2\nfs.suid_dumpable=0",
  "password_policy": {"min_length": 14, "max_age_days": 90, "deny": 5},
  "files": [{"id": "F1", "world_writable": false, "suid": false}]
}
```

```bash
python -X utf8 engine.py --input snapshot.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

`--demo` 与 `--input PATH` 必须二选一。可选 `--format json|md` 默认 json，`-h` 或 `--help` 查看帮助。
示例文件 21 项全通过，得分 100.00（27/27），退出 0。演示得分 55.56（15/27），含严重项和预警，默认退出 0，加 `--strict-exit` 后存在 CRITICAL 时退出 2。
仅 WARN 或全 PASS 退出 0。参数或输入错误写入标准错误并退出 1，标准输出为空。两种报告格式的输入校验和退出码一致。

## 输入约定

顶层仅允许示例字段，除 `is_router`（布尔，默认 false）外均必填。所有 JSON 对象禁止重复键。UTF-8 文件起始处可有一个 BOM，必须在任何空白之前。文件 BOM 与三个配置文本各自的 BOM 独立处理。

- `sshd_config`、`sysctl_conf` 为非空白字符串。`password_policy` 为对象（仅允许示例三个键，可缺项）或非空白字符串。
- 三种配置文本各自允许在第一个字符位置放一个 BOM（U+FEFF），可直接写入或在 JSON 中写作 `\ufeff`。解析首条指令或 Match 前先移除它。移除后仅剩空白或空串、重复 BOM、其他位置出现 U+FEFF 均报输入错误。
- 配置文本以 LF 或 CRLF 分行。允许制表符，拒绝其余 C0 控制字符（含孤立 CR）、DEL、全部 C1、U+2028、U+2029 及孤立代理码位。注释和 Match 之后的文本也做上述字符校验。Unicode 水平空格（Zs，含 U+00A0）在分词前统一转为空格。
- 三种配置文本逐行检查指令名，包括未知指令、Match、Match 后的指令及 PAM 类型。跳过行首水平空白后，名称截至首个水平空白、等号、适用的注释符或行尾。名称内（含首尾）及其后连续水平空白和等号之后的第一个字符均不得含**名称禁用字符**，违规退出 1。
- 名称禁用字符包括 Unicode 格式字符（`Cf`）、非间距标记（`Mn`）、四个韩文填充字符（U+115F、U+1160、U+3164、U+FFA0）和盲文空白（U+2800，`So`）。类别按 Python `unicodedata.category` 判定。为覆盖默认可忽略码位（`Default_Ignorable_Code_Point`）中的保留位置，另明确禁用 U+180F、U+2065、U+FFF0–U+FFF8、U+E0000–U+E0FFF（含端点），即使当前 Python 将其归为未分配（`Cn`）也拒绝。U+2800 不按水平空格处理。注释正文和引号内的值允许这些字符，仍须满足上述 BOM、控制字符限制和各项取值规则。
- JSON 只解码一次。示例的 `sshd_config` 追加 `\nPermitRootLogin yes` 会产生冲突（92.59，严格模式退出 2），追加 `\nMatch all\nPermitRootLogin yes` 仍为 100.00（退出 0）。若追加 `\nPermitRootLogin\u200b yes`、`\nPermitRootLogin\u034f yes`、`\nPermitRootLogin\ufe0f yes` 或 `\n\u200bMatch all\nPermitRootLogin yes` 中的任一项，均退出 1，不生成报告。
- SSH、内核和独立账户指令每行一项，以水平空白或等号分隔键和值，值支持单引号、双引号。键不区分大小写，取完整键名，先做 Unicode NFC 规范化，再用 Python `str.lower()` 转小写后精确匹配。例如 `\u212Aernel.randomize_va_space` 与 `Kernel.randomize_va_space` 对应同一项，适用相同的范围和冲突检查。此规范化仅用于赋值键名。忽略未知指令。已识别项缺值、值格式非法或未闭合引号均报输入错误。
- 以上赋值行中，引号外未转义的 `#` 开始注释，内核另支持 `;`。注释符前无需空白。紧跟值时保留该值（如 `PermitRootLogin no#说明`），紧跟已识别的键时表示缺值（如 `PermitRootLogin#说明`、`fs.suid_dumpable;说明`），与键后留空白再写注释一样退出 1。
- JSON 解码后，配置行先去掉首尾水平空白。赋值的值和 PAM 普通词按相同规则分词，去掉配对引号并拼接相邻片段。引号外反斜杠仅可转义空格、制表符、单引号、双引号、反斜杠和该行适用的注释符。双引号内仅可转义双引号和反斜杠，单引号内均按字面读取。其余反斜杠保留并参与完整格式校验，未配对的行尾转义报错。例如 `\#` 在引号外表示字面量 `#`，内核的 `\;` 同理。
- `AuthenticationMethods public\key`、`PASS_MIN_LEN 1\4` 均退出 1，无引号、单引号、双引号三种写法结果相同。这里展示的是解码后的配置文本，JSON 字符串中一个反斜杠写作 `\\`。
- 内核键支持全点号或全斜杠分隔，按示例点号键合并。等号赋值可在键前紧接一个 `-`，例如 `-net/ipv4/ip_forward=1` 与 `net.ipv4.ip_forward=1` 参与同一项核验。单独的 `-键名` 不提供取值。路由器也校验赋值格式和范围。
- 账户文本支持独立行 PASS_MIN_LEN 或 minlen（对应 min_length）、PASS_MAX_DAYS（对应 max_age_days）、deny，以及下述 PAM 规则。
- `files` 为数组，每项必须且仅含唯一脱敏 id（正则 `[A-Za-z][A-Za-z0-9_-]{0,31}`）与两个布尔标记 world_writable、suid。空数组表示无证据。
- 数值为 0 至 2147483647 的整数或对应字符串，最多 32 字符，须完整匹配 `-?[0-9]+(?:\.0+)?`，允许全零小数部分及负零。JSON 数字还须符合 JSON 语法。JSON 数字和文本数值均禁止科学计数法、布尔及非有限数。内核开关限 0/1，rp_filter、tcp_syncookies、randomize_va_space、suid_dumpable 可取 2。

```text
password requisite pam_pwquality.so minlen=14
PASS_MAX_DAYS 90
auth required pam_faillock.so deny=5
```

PAM 行按“类型 控制字段 模块 参数…”读取。识别 auth、account、password、session，类型后接水平空白，不区分大小写，可紧接在一个 `-` 后，如 `AUTH`、`-session`。模块可带路径，按区分大小写的文件名和参数名匹配。

分词后的模块字段（含路径）不得含上述名称禁用字符。当类型和模块匹配下述取证组合时，每个参数的首个等号前的名称也受相同限制。若当前词没有等号、下一词以等号开头，则当前词整体按参数名检查。等号后的值按对应参数规则校验，例如 `note="deny\u200b = 9"` 中的内容不作为参数名或取证值。

四种类型均先对整行分词，再选择证据。普通词支持引号和 `#` 注释。以 `[` 起始的词可含空格，内部仅将 `\]` 还原为右方括号，引号和 `#` 均按字面读取。闭合符后须为空白、`#` 注释或行尾。缺少闭合符、闭合符后紧接其他字符或普通词引号未闭合均退出 1，即使是 session 或无关模块也一样。例如 `[deny=9` 和 `[deny=9]x` 均无效，`[conf=/policy/session deny=9 file.conf] deny=5` 中只有第二个参数可提供 deny 值。

仅从 auth 或 account 的 `pam_faillock.so` 读取 `deny=数值`，仅从 password 的 `pam_pwquality.so` 读取 `minlen=数值`。匹配组合中的该参数须在分词后为一个连续的 `名称=数值`，等号两侧不得留空白。裸参数名、拆分赋值或空值（如 `deny`、`deny = 9`、`deny=`）均退出 1，即使已有独立的 `deny=5`。裸词去除名称禁用字符和末尾水平空白后若匹配该参数名，也按缺值报错。JSON 中的 `deny\u200b = 9` 和 `minlen\u200b = 8` 在各自匹配的组合中均退出 1。其他选项和类型与模块的其他组合不提供证据。若仅在 session 或 password 的 `pam_faillock.so` 中出现 deny，该项记缺失 WARN。

## 判定边界与评分

|检查项|PASS 条件|显式不通过|权重/项|
|---|---|---|---|
|PermitRootLogin|no、prohibit-password、without-password、forced-commands-only|yes 为 CRITICAL|2|
|PasswordAuthentication|no，或 yes 且 AuthenticationMethods 恰为 publickey|其他 yes 为 CRITICAL|2|
|PermitEmptyPasswords|no|yes 为 CRITICAL|2|
|Protocol|分词后仅单个字面值 `2` 通过|单个 `1` 或由 1、2 组成的任意多项逗号列表（含 `2,2`）均为 CRITICAL，其他格式报输入错误|2|
|Ciphers、MACs|显式列表全部在下述白名单|WARN|2|
|MaxAuthTries、ClientAliveInterval|分别 1–4、正整数秒|WARN|1|
|AllowTcpForwarding|no、local、remote|yes、all 为 WARN|1|
|sysctl 七项|完整键名和精确目标值见示例，路由器略去 net.ipv4.ip_forward|WARN|1|
|min_length、max_age_days、deny|分别 ≥14 字符、1–90 天、1–5 次|WARN|1|
|world_writable、suid|每个标记分别要求所有文件均为 false|WARN|1|

Ciphers 允许 aes128-ctr、aes192-ctr、aes256-ctr，以及分别附加 `@openssh.com` 后缀的 aes128-gcm、aes256-gcm、chacha20-poly1305。
MACs 允许 hmac-sha2-256、hmac-sha2-512 及二者先加 `-etm` 再加 `@openssh.com` 的形式。算法按小写比较，逗号分隔。
各算法名转小写后须完整匹配 `[a-z0-9*@?][a-z0-9@.*?_-]*`，整个列表可带一个前缀 `+`、`-` 或 `^`。带前缀的相对列表无法确定默认集合，记 WARN。格式合法的未知算法也记 WARN。

缺项记 WARN。相同归一值重复只计一次，同一检查项不同值记 CRITICAL，AuthenticationMethods 冲突归入 passwordauthentication。
SSH 开关和方法名按小写比较。AuthenticationMethods 可含空白分隔的多组方法，每组以逗号连接，方法名须完整匹配 `[a-zA-Z0-9:-]+`，只有单独的 publickey 可豁免密码登录。列表比较保留顺序和重复项。数值按整数比较，负零归为 0。
不推断配置覆盖顺序。准备度 = 100 × PASS 权重和 / 适用权重和，Decimal 最终 ROUND_HALF_UP 至两位。非路由器总权重 27，路由器 26。

## 输出与限制

JSON 对象包含 policy（拟议标签）、disclaimer（免责声明）、is_router（布尔）、score（0.00–100.00）、earned（通过权重）、total（适用权重）、checks（数组）。分数与权重均为十进制字符串。
每项为字符串字段 id（小写 SSH 指令、内核完整键或账户及文件标记名）、actual（观测值或摘要）、expected（目标）、status（PASS/WARN/CRITICAL）、weight（权重）。Markdown 展示同一结果。

只核验首个 Match 之前的 SSH 全局项。Match 不区分大小写，后接水平空白（含 U+00A0）、等号或行尾均结束全局范围。这是快照解析约定，不推断守护进程是否接受对应语法。不展开 Include、默认值、条件块或 PAM 控制流。请提供已合并、脱敏的配置。

下表以示例 JSON 为基础，每次只做一项修改。前两行前缀开头的 `\ufeff` 省略后结果相同。

|修改（按 JSON 字符串内容书写）|结果|严格模式退出码|
|---|---|---|
|在 `sshd_config` 开头加入 `\ufeffPermitRootLogin yes\n`|permitrootlogin 冲突，25/27，92.59|2|
|在 `sshd_config` 开头加入 `\ufeffMatch all\nPermitRootLogin yes\n`|全局 SSH 九项均缺失，12/27，44.44|0|
|在 `sysctl_conf` 末尾加入 `\n\u212Aernel.randomize_va_space=0` 或 `\nKernel.randomize_va_space=0`|kernel.randomize_va_space 冲突，26/27，96.30|2|
|在 `sysctl_conf` 末尾加入 `\n\u212Aernel.randomize_va_space=3` 或 `\nKernel.randomize_va_space=3`|超出 0–2 范围，无报告|1|
|在 `sshd_config` 末尾加入 `\nPermitRootLogin\u1160 yes`|指令名含填充字符，无报告|1|
|在 `sshd_config` 末尾加入 `\nPermitRootLogin\u2065 yes` 或 `\nPermitRootLogin\ufff0 yes`|指令名含默认可忽略码位，无报告|1|
|在 `sshd_config` 末尾加入 `\nPermitRootLogin\u2800 yes` 或 `\nPermitRootLogin\u2800yes`|名称含盲文空白，无报告|1|
|在 `sshd_config` 末尾加入 `\nMatch\u2800 all` 或 `\nMatch all\nPermitRootLogin\u2800 yes`|Match 或其后指令的名称含盲文空白，无报告|1|
|在 `sshd_config` 末尾加入 `\nPermitRootLogin yes` 或 `\nPermitRootLogin\u00a0yes`|permitrootlogin 冲突，25/27，92.59|2|
|在 `sshd_config` 末尾加入 `\nPermitRootLogin#ignored` 或在 `sysctl_conf` 末尾加入 `\nfs.suid_dumpable;ignored`|已识别的键缺值，无报告|1|
|将 `password_policy` 改为 `PASS_MIN_LEN 14\nPASS_MAX_DAYS 90\ndeny=5\nsession required pam_faillock.so [deny=9`，或将末词改为 `[deny=9]x`|方括号语法错误，换成 auth 结果相同，无报告|1|
|将 `password_policy` 改为 `PASS_MIN_LEN 14\nPASS_MAX_DAYS 90\ndeny=5\nauth required pam_faillock.so deny`，或将末词改为 `deny = 9`、`deny=`|PAM 参数格式错误，无报告|1|
|将 `password_policy` 改为 `PASS_MIN_LEN 14\nPASS_MAX_DAYS 90\ndeny=5\nauth required pam_faillock.so deny\u2065=9`，或将末词改为 `deny\ufff0=9`|PAM 参数名含默认可忽略码位，无报告|1|
|将 `password_policy` 改为 `PASS_MIN_LEN 14\nPASS_MAX_DAYS 90\ndeny=5\nauth required pam_faillock.so deny=9`|deny 冲突，26/27，96.30|2|

仅检查指定 all 接口键，不推断其他接口、现有账户或文件例外。文件风险按类汇总，算法异常以摘要呈现。评分不能替代逐项复核。

## 资源索引

- `engine.py` 离线 CLI、拟议规则与演示
- `test_engine.py` 边界、解析及进程内 CLI 回归测试，使用内存快照，无需临时目录或子进程
- `SKILL.md` 输入示例、判定表和输出说明
