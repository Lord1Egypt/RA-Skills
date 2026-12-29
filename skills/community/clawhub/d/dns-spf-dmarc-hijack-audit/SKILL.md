---
name: dns-spf-dmarc-hijack-audit
display_name: "DNS 解析记录（SPF / DKIM / DMARC / CAA / TTL）邮件送达率与子域名劫持风险审计器"
version: "1.0.9"
description: "Audit a DNS snapshot for SPF lookup limits, mail policies, dangling aliases and delegation risks."
description_zh: "离线检查 DNS 区文件、发信策略、未认领端点清单和 DKIM 位数证据。"
---
# 使用示例

在仓库根目录运行，Python 3.10+，仅使用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input snapshot.json --format json --strict-exit
```

`--demo` 与 `--input` 必选其一。`--format` 可选 json 或 md，默认 md。
输入或参数错误在两种模式下均返回 1，标准输出为空，标准错误流给出提示。有效报告默认返回 0，启用 `--strict-exit` 后含 CRITICAL 返回 2，仅 WARN 或无告警返回 0。演示严格模式返回 2。

以下 snapshot.json 示例应返回 0，SPF 查找项为 2，无告警。

```json
{
  "domain": "example.com",
  "sending": true,
  "zonefile": "$TTL 300\n@ NS ns1\n@ NS ns2\n@ CAA 0 issue \";\"\n@ TXT \"v=spf1 include:mail.example.com -all\"\nmail TXT \"v=spf1 mx ~all\"\n_dmarc TXT \"v=DMARC1; p=reject; rua=mailto:reports@example.com\"",
  "dkim": [{"id": "key", "rsa_bits": 2048}],
  "unclaimed": []
}
```

## 输入约定

UTF-8 JSON 对象，可带 BOM。拒绝非法 UTF-8、重复键、未知字段、非有限值、小数和科学计数法（包括 2048.0、2.000e3、2e+3）。JSON 转义解码后，区文件中不得含未配对的 Unicode 代理码位。格式错误仅在标准错误流提示，不输出审计报告。

|字段|约束|
|---|---|
|domain|必填，审计域字符串，按下述域名规则规范化|
|sending|必填，布尔值，表示是否发信|
|zonefile|必填，非空区文件文本，含引用域的 SPF 快照|
|dkim|可选数组，默认空。每项仅含规范化后唯一的选择器 id 和外部核验的 rsa_bits。位数为 JSON 整数或仅含 ASCII 数字的非空字符串，值为 1–65536。字符串允许任意数量的前导零，拒绝符号、小数点和指数|
|unclaimed|可选数组，默认空。已核实未认领的完整目标域名，规范化后唯一|

域名和选择器只含 ASCII 字母、数字、下划线、连字符及分隔标签的点。标签长 1–63，首尾不得为连字符。忽略大小写和一个末点，规范化后全名最多 253 字符。区文件展开后的名称和已提供的 `id._domainkey.审计域` 也须符合此限制。若 `_dmarc.审计域` 超长，跳过本域 DMARC 查询，发信域报 DMARC_MISSING，非发信域不因此告警。

区文件子集采用 `属主 [秒数] [IN] 类型 值`，每条显式写属主。支持 $TTL、$ORIGIN（绝对名）、@、相对名、末点绝对名、单层括号续行及引号外分号注释。指令、类别 IN 和记录类型仅接受 ASCII，忽略大小写。Unicode 仿形词返回 1。

同一行相邻字段须用普通空格、水平 TAB 或续行括号分隔。拒绝裸字段和引号段粘连及两个引号段直接相连，如 `TXT"abc"`、`issue";"`、`"a""b"`。引号外的分号可直接开始注释。只有 CR、LF、CRLF 结束物理行。注释到行末整段忽略，U+0085、U+2028 和垂直制表符不会使注释中的记录生效。字段值拒绝 C0、DEL 和 C1 控制字符（U+0000–001F、U+007F–009F），包括引号内的 TAB。

TTL 必须显式给出或继承 $TTL，范围 0–2147483647。支持 TXT、NS、CAA（标志 0–255，标签仅含 ASCII 字母或数字且非空，忽略大小写，值为单个字段）、CNAME、A、AAAA、MX（优先级 0–65535，目标可为单点）、SOA（两个名称及五项 0–4294967295 的整数，时间用秒）。区文件数值字段使用 ASCII 十进制数字。请先展开省略的属主、转义、通配符与其他指令。

单段 TXT 可不加引号，多段 TXT 须分别加双引号。同一规范化属主下，先按有序的 TXT 分段去重，再将每条记录的各段无缝拼接以解析策略。只有段数、顺序和各段内容完全相同才算重复，空段也计入。引号、续行和 TTL 不参与去重，TTL 仍逐行检查。例如 `"v=spf1 -all"` 与 `"v=spf1 " "-all"` 是两条 SPF 候选，触发 SPF_CONFLICT。DMARC 同样按分段区分候选。

### 发信策略解析

- SPF 版本从首字符开始匹配 ASCII `v=spf1`，忽略 ASCII 大小写，只能紧接普通空格或记录结束。Unicode 仿形版本不计入候选。选中唯一策略时先校验整条记录，再计算可达项。记录只接受可打印 ASCII，机制以空格分隔。即使在 all 之后，非法机制或掩码也返回 1。
- 支持带可选 `+ - ~ ?` 限定符的 all、ip4、ip6、a、mx、ptr、include、exists。ip4、ip6 可带单前缀，a、mx 可带域名及 `/IPv4长度`、`//IPv6长度` 或两者。前缀长度分别为 0–32、0–128，除单个 0 外不得以零开头，不接受点分掩码。
- a、mx、ptr 的显式域名和 include、exists、redirect、exp 的参数按完整域名处理。在通用域名约束之外，RFC 7208 §7.1 要求字面结尾为点加末标签，可再带一个末点。末标签仅含字母、数字和非首尾连字符，不能全为数字。单标签、`a:192.0.2.1` 和 `-all mx:mail.123` 均返回 1。普通 DNS 记录仍用通用域名规则。
- exists 和 exp 可使用宏占位，也可直接以宏结尾。支持 `%{i}` 这类写法，宏字母限 `s l o d i p v h`，可依次附加十进制截取数、反转标记 r 和任意个分隔符 `.-+,/_=`，字母忽略大小写。截取数可省略，显式给出时必须大于 0，允许前导零。即使在 all 后，`%{i0}` 和 `%{i00r}` 也返回 1，`%{i1}` 有效。各宏以单个 x 占位检查域名格式和长度，不求值。其他动态引用请先替换为快照值。
- 修饰符名称以 ASCII 字母开头，后续可有 ASCII 字母、数字、连字符、下划线或点，值非空。每条记录的 redirect 和 exp 各最多一次，忽略大小写，任何位置重复都返回 1。exp 只校验语法，不展开解释文本，不计入查找项。其他符合上述格式的修饰符可重复，忽略其内容。
- DMARC 首标签须从首字符开始匹配 `v=DMARC1`，标签名忽略 ASCII 大小写，等号两侧及值后可有普通空格，版本值严格区分大小写，后接分号或记录结束。每个标签须含等号，名称以 ASCII 字母开头，后续可有 ASCII 字母、数字、下划线或连字符。标签以分号分隔，分号后可有普通空格，末尾可有一个分号。中间或末尾的空标签（含 `;;`、`; ;`）均返回 1。
- p 接受 none、quarantine、reject，adkim 和 aspf 接受 r 或 s，均忽略 ASCII 大小写。先检查本域全部 DMARC 候选的每个标签，包括重复项。标签格式错误、对齐模式非法或旧版 pct 无效均返回 1。通过这些检查后才判定多记录或重复标签冲突。仅对唯一且无重复标签的策略检查 p、t、rua 和旧版 pct 告警。
- 识别测试标记 `t=y`，忽略 ASCII 大小写和等号两侧的普通空格。此时报告 DMARC_TESTING，仍按声明值展示和检查 p，不推断实际处置。其他 t 值不作语义校验，也不触发此提示。重复 t 与其他重复标签一样报冲突。
- rua 按逗号分隔，至少一个可识别的 `mailto:` 地址即可。支持 ASCII 子集，本地部分长 1–64，以点分隔非空段，段内限字母、数字及 `_+~-`。主机名长 1–253，标签长 1–63，仅含字母、数字及非首尾连字符，不接受空标签或末点。不解析其他 URI 参数，也不验证投递能力。
- RFC 9989 附录 A.6 已移除 pct。本工具仅检查旧版配置，缺省时按 100 展示。接受 0–100 的十进制整数值文本，允许零小数部分和负零，`-0.0` 归一为 `0`。越界或格式错误返回 1。该值不代表实际覆盖率。

## 判定边界

除 SPF 查找上限外，下列风险分级与建议阈值均为拟议 / PENDING_POLICY_PARAM。

|条件|结果|
|---|---|
|SPF 已知查找项的静态上界 ≤10 / >10|不报超限 / CRITICAL SPF_LIMIT，提示潜在超限。按 RFC 7208 §4.6.4，实际执行到第 11 项才会因超限产生 permerror|
|预算内可达 all 或 +all，或两个地址族全部来源均通过且无可能的非 pass 或超预算路径（含与 include、redirect 联合覆盖）|CRITICAL SPF_OPEN|
|静态展开时引用成环 / 同一属主多条不同 SPF 候选|CRITICAL SPF_CYCLE / SPF_CONFLICT|
|预算内可达 ptr / 静态展开时缺引用域 SPF|WARN SPF_PTR / SPF_UNKNOWN|
|预算内可达 all、+all、?all，或预算内走到末尾仍无生效 redirect|WARN SPF_END|
|发信域缺 SPF 或 DMARC / 未提供 DKIM 证据|CRITICAL SPF_MISSING、DMARC_MISSING / WARN DKIM_UNKNOWN|
|多条不同 DMARC 候选或标签重复 / 缺少或无效 p|CRITICAL DMARC_CONFLICT / DMARC_INVALID|
|p=none / 无可识别 rua 邮件地址 / 旧版 pct <100|WARN DMARC_NONE / DMARC_RUA / DMARC_PCT|
|唯一无冲突的 DMARC 记录含 t=y|WARN DMARC_TESTING，单独出现时严格模式仍返回 0|
|RSA <2048 / =2048 或更高|WARN DKIM_WEAK / 无提示|
|直接 CNAME 目标精确命中未认领清单|CRITICAL DANGLING_CNAME|
|同一别名有多个不同目标，或同名 CNAME 与任一其他支持的记录类型共存|CRITICAL CNAME_CONFLICT|
|本域缺少非空 CAA issue / 不同 NS 名称数为 0 或 1|WARN CAA_MISSING / NS_MISSING 或 NS_SINGLE|
|任一记录 TTL <30 或 >86400 秒|WARN TTL_LOW 或 TTL_HIGH，两端等值均通过|

按未提前匹配的静态路径累计 include、a、mx、ptr、exists、生效的 redirect，每项一次。按引用次数重复计入，使用任意精度整数。即使超过 10 项也保留静态总数，继续检查所展开记录的语法、缺失、冲突和环。发现环时停止展开，总数未知。

静态上界可能合计互斥路径的成本，SPF_LIMIT 不能证明存在实际超限的来源。例如本域为 `v=spf1 include:mail.example.com mx -all`，mail 有 `A 192.0.2.1` 和 `v=spf1 -ip4:192.0.2.1 a a a a a a a a a ip4:0.0.0.0/0 ip6:::/0 -all`。仅 192.0.2.1 会走到父策略的 mx，共 2 项。其他来源在子策略通过，共 10 项。静态合计为 11，仍报 CRITICAL SPF_LIMIT，严格模式返回 2。快照不完整时，上界仅涵盖已知项。

运行时可达性另按路径判断。父子策略共享 10 项预算，include 和 redirect 在进入子策略前各消耗 1 项。第 11 项使该路径终止，不能继续到后面的 all、IP 机制或记录末尾。SPF_OPEN、SPF_PTR 和 SPF_END 仅在预算内可达时报告。例如 10 个 a 后接 +all，报 SPF_OPEN 和 SPF_END。改为 11 个 a，仅报 SPF_LIMIT，查找数为 11。反复 include 同一条仅含 `-all` 的策略时边界相同。

从本域全部 IPv4 和 IPv6 来源开始，逐项跟踪尚未匹配的地址区间及其查找用量。ip4、ip6 和有地址证据的 a 按顺序扣除匹配区间，只有覆盖新地址时才记录限定符结果。走到查找机制时即计 1 项，即使其匹配范围已被前项完全覆盖。

- a 默认使用当前 SPF 记录的属主，也可指定完整域名。目标有 A 或 AAAA 时，按快照中该目标的全部 A 和 AAAA 地址分别应用 IPv4、IPv6 前缀，缺省为 /32 和 //128。仅提供一族时另一族不匹配。零前缀覆盖有记录的对应地址族。
- 目标两族地址都未提供时，a 保留匹配和不匹配两条路径，不扣除区间。mx、ptr、exists 不展开实际查询，也保留两种可能。这些查询缺少地址证据不影响 spf_complete。
- 同一策略内，能走到重复查询的来源上次必未匹配。忽略限定符、大小写和域名的一个末点，a、mx、ptr 省略目标时使用当前属主。a 和 mx 分别按目标及地址族判断，后续相同或更长的前缀不会新增匹配。ptr 按目标、exists 按保留宏文本的目标判断重复，宏占位不与字面 x 合并。重复项仍计费，预算内每个 ptr 位置仍报 SPF_PTR。
- 例如 `v=spf1 exists:x.test -exists:x.test ip4:0.0.0.0/0 ip6:::/0 -all` 查找 2 项，仅报 SPF_OPEN。将前两项换成 `mx -mx` 结果相同。
- 例如当前属主同时有 `A 192.0.2.1` 和 `AAAA 2001:db8::1` 时，`v=spf1 a -a ip4:0.0.0.0/0 ip6:::/0 -all` 查找 2 项，仅报 SPF_OPEN。改为 `v=spf1 -a/0//0 +all` 时查找 1 项，所有来源已被拒绝，后面的 +all 不触发 SPF_OPEN 或 SPF_END。

include 和 redirect 只将仍可到达该项的来源及各自用量传给子策略。include 对子策略返回 pass 的区间应用自身限定符，仅让返回非 pass 的区间继续。redirect 直接采用子策略结果。同一来源可能通过也可能不通过时保留两种路径，缺失或冲突的子策略也按此处理并标记展开不完整。

若子策略绝不通过，仍计入查找项，跳过该 include 的限定符并继续检查。例如本域为 `v=spf1 -include:x.test ip4:0.0.0.0/0 ip6:::/0 -all`，子策略为 `v=spf1 -all`、`v=spf1 ~all` 或 `v=spf1 ?all` 时均查找 1 项，本域报 SPF_OPEN，严格模式返回 2。子策略为 `?all` 时还会在引用域报 SPF_END。

在同一父策略内，能走到重复 include 的来源此前必已在同一目标返回非 pass。按规范化目标名判断重复，忽略大小写和一个末点。后续引用仍计入自身和子树的查找项，沿子策略的非 pass 路径继续，其限定符不再产生匹配结果。不同父策略各自跟踪。例如子策略为 `v=spf1 ip4:192.0.2.1 -all` 时，`v=spf1 include:mail.example.com -include:mail.example.com ip4:0.0.0.0/0 ip6:::/0 -all` 查找 2 项并报 SPF_OPEN。第二个限定符改为 `~` 或 `?` 结果相同。

若 redirect 指向本策略中先前测试过的 include 目标，也只能沿该目标的非 pass 路径返回。例如本域为 `v=spf1 -include:mail.example.com ip4:0.0.0.0/0 ip6:::/0 -all`，mail 为 `v=spf1 -include:x.test redirect=X.TEST.`，x.test 为 `v=spf1 ip4:192.0.2.1 -all`。mail 对所有来源都不通过，合计查找 3 项，仅本域报 SPF_OPEN。

两个地址族都耗尽、遇到 all 或 include 子树对剩余来源必然通过时，截断后续机制及 redirect。截断后不再检查尾部风险或展开引用。例如本域为 `v=spf1 -include:mail.example.com -ip6:::/0 +all`，mail 为 `v=spf1 ip4:0.0.0.0/0 -all`，先拒绝所有 IPv4，再拒绝所有 IPv6，查找 1 项，末尾 +all 不触发 SPF_OPEN 或 SPF_END。

对同一来源的同一种结果，合并路径时同时保留最少和最多查找数。最少值决定后续项是否可达，最多值用于判断是否有路径超预算。两者按地址区间独立累计，超过 10 均以 11 标记，不影响静态总数。判断双栈全部放行时，先排除重复 include 或同目标 redirect 已不可能产生的 pass 路径。其余路径只要有一条返回非 pass 或超预算，就不能判定全部放行。仅将全部来源转交给子策略时，全覆盖告警由子策略报告。仅收到部分来源的子策略不能据此判定双栈全覆盖，但预算内可达的 +all 仍告警。

例如本域为 `v=spf1 include:mail.example.com include:mail.example.com ip4:0.0.0.0/0 ip6:::/0 -all`，mail 为 `v=spf1 -mx a a a a a a a ip4:0.0.0.0/0 ip6:::/0 -all`。首次未命中 mx 的来源最迟在第 9 项通过。只有命中 -mx 的来源会重试，两次共用 4 项，随后由本域放行。静态上界仍为 18，本域同时报 SPF_OPEN 和 SPF_LIMIT。将 a 减为 6 个或增至 8 个，静态上界分别为 16 和 20，告警相同。增至 9 个时，首次引用就可能执行到第 11 项，静态上界为 22，仅报 SPF_LIMIT。

例如将输入示例中的 mail 策略改为 `v=spf1 -mx -a -all`，本域改为 `v=spf1 include:mail.example.com a a a a a a a a ip4:0.0.0.0/0 ip6:::/0 -all`。同一来源从子策略返回非 pass 时，含 include 已用 2 或 3 项。若本域的 a 均未命中，结果如下，三种情况下 spf_complete 均为 true，严格模式均返回 2。

|本域 a 个数|两条路径的查找情况|静态上界|告警|
|---|---|---|---|
|7|分别用 9、10 项|10|仅 SPF_OPEN|
|8|短路径用 10 项，长路径在第 11 项终止|11|仅 SPF_LIMIT|
|9|两条路径均在第 11 项终止|12|仅 SPF_LIMIT|

按域名、来源区间和各区间用量缓存求值结果，同一处风险只报告一次。相同查询的未命中历史限于同一条策略，不跨策略推断未知查询之间的关联。实际邮件可能提前匹配。未模拟 DNS 请求次数、空应答、宏求值或邮件身份验证。

## 输出

JSON 顶层包含 title、domain、sending、policy（拟议阈值）、disclaimer（限制）、spf_lookups（已知查找项的静态上界，以整数字符串表示，环时为 null）、spf_complete（布尔值，本域或静态展开的引用域 SPF 缺失、冲突或成环时为 false，单纯超预算仍为 true）、ns_count（不同名称数的字符串）、dmarc 和 alerts。
dmarc 缺失、名称过长或冲突时为 null，否则为对象，含 p（声明值，无效时 null）、pct（旧版配置的整数字符串）、adkim 和 aspf（s 严格或 r 宽松，默认 r）。对象不单列 t 字段，`t=y` 通过 alerts 中的 DMARC_TESTING 和 Markdown 风险提示展示。
alerts 为数组，每项含 level（WARN 或 CRITICAL）、code、owner、message。Markdown 汇总同一快照和风险。

仅供离线辅助审计，不构成最终审计结论。依据提供的快照和外部证据，不提取公钥，不查询云服务，不追踪别名链、上级策略继承或实际邮件对齐，无法保证送达率。请复核快照完整性及证据时效。

## 资源索引

- `engine.py` 提供离线 CLI 和内置脱敏演示。
- `test_engine.py` 在当前进程内验证规则边界、异常输入、文档示例及退出码，模拟输入文件读取，无需临时文件或子进程。
