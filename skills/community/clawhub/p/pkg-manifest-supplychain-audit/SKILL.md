---
name: pkg-manifest-supplychain-audit
display_name: "Python/Node 依赖清单（pyproject/package.json）版本锁定、幽灵依赖与供应链风险审计器"
version: "1.0.0"
description: "Audit raw Python and Node production manifests offline for floating versions, lookalike packages, unsafe hooks and undeclared imports."
description_zh: "发布前检查依赖锁定、疑似仿冒包、安装钩子、幽灵依赖与维护风险，适合离线复核单份原始清单。"
---
# 使用示例

在仓库根目录运行，使用 Python 3.10+ 标准库。每次只检查一份清单。

~~~text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
~~~

将以下内容保存为 input.json，或用 --input - 从标准输入传入 UTF-8 JSON。示例触发一条 UNBOUNDED，得分 95.00，严格模式返回 0。

~~~json
{
  "kind": "requirements.txt",
  "content": "requests==2.1.0\nhelper>=1.2",
  "lockfile": true,
  "integrity": true,
  "imports": ["requests"],
  "transitive": {},
  "watchlist": ["requests", "numpy"],
  "critical_cap": "59"
}
~~~

--demo 与 --input 必选其一。--format 可选 json（默认）或 md。--strict-exit 使存在 CRITICAL 时返回 2。正常或仅预警返回 0，未启用严格模式时严重告警也返回 0。输入或参数错误返回 1，诊断写入标准错误，不输出报告。内置示例有 3 条 CRITICAL、7 条 WARNING，得分 0.00。

## 输入契约

根对象仅接受以下字段。外层 JSON 和内嵌 package.json 均拒绝重复键、非有限数及科学计数法数值。直接依赖、imports、watchlist 和 transitive 各自拒绝规范化后重名。

|字段|类型及含义|
|---|---|
|kind|必填字符串，package.json、pyproject.toml 或 requirements.txt|
|content|必填非空字符串，清单原文，内嵌 JSON 的双引号需转义|
|lockfile、integrity|可选布尔值，分别声明存在锁文件、强制完整性校验。省略表示未知，requirements 中 --require-hashes 等同声明 integrity 为 true，显式传 false 将拒绝输入|
|imports|可选包名数组，默认空。只填已映射到发行包名的生产外部引用|
|transitive|可选对象，默认空。键为包名，值为非空版本规格或来源字符串，Python 也可填任意段裸数字版本，如 1.2.3.4.5|
|watchlist|可选包名数组，替换默认名单，空数组关闭相似名检测|
|critical_cap|可选十进制数或数字字符串，0 至 100（含端点），最多两位小数，默认 59。字符串允许前导零（如 "0059"），负零归零，拒绝布尔值、指数写法、加号及首尾空白|

清单原文在拆行前检查控制字符，内嵌 JSON 与 TOML 解码后再检查所有键和字符串值，包括未计分字段。拒绝 C0、DEL 和 C1（U+0000 至 U+001F、U+007F 至 U+009F）。清单原文和 Node scripts 下的脚本字符串可用制表符、LF 或 CRLF，单独 CR 无效。生产依赖声明、transitive 规格以及 engines.node、requires-python 可用制表符作间隔。键和包名不允许任何控制字符，包名也不允许空白。
包名在规范化前须为 1 至 214 个字符。Python 包名首尾为 ASCII 字母或数字，中间另允许点、下划线和连字符。规范化时转小写并将连续点、下划线和连字符折叠为单个连字符。Node 转小写并保留可选的 `@scope/`，每段允许 ASCII 字母、数字、连字符、波浪号及非首位的点和下划线。
Node 顶层 `name` 和 Python `project.name` 均可省略。提供时按各自包名规则校验，空串、含空格、超过 214 字符或类型错误均返回 1。项目自身不计入直接依赖，也不参与相似名检查。
默认 Python 名单为 requests、numpy、flask、pytest，Node 为 express、lodash、react、axios。

## 规则与边界

全部名单、阈值和计分规则均为**拟议 / PENDING_POLICY_PARAM**。维护下限仅用于筛查，不能证明实际停服日期。

|告警码|触发条件与级别|
|---|---|
|LOCKFILE、INTEGRITY|声明为 false 或未知时各记一次 WARNING|
|WILDCARD、UNBOUNDED、FLOATING|WARNING，每个直接依赖最多一项。Python 未指定版本、两种清单的 * 或 latest 及 Node 的 x 记 WILDCARD。仅有一个 >= 数字下限记 UNBOUNDED，比较符后允许空格或制表符，数字前的小写 v 不改变分类，如 >= v1.2 与 >= 1.2 等价。其他非固定范围或标签（含 ^、~、~=、部分版本）记 FLOATING|
|RAW_SOURCE|CRITICAL，直接或传递远程来源缺少固定证据，同包同规格的相同告警只报一次。Git 只认仓库路径后 @、# 或 #commit: 引入的 40 位十六进制提交。普通远程文件识别片段中的独立摘要参数或 requirements 的 --hash 参数，sha256、sha384、sha512 分别要求 64、96、128 位十六进制|
|TYPO|CRITICAL，直接包名与名单的最小 Levenshtein 距离为 1。距离 0 或大于 1 均跳过，并列按规范名字典序取首项|
|HOOK|CRITICAL，preinstall、postinstall 各在首次命中时报告一条。命令位置出现 curl、wget、eval（忽略大小写及可选的 .exe 后缀），或出现未引用、未转义的单管道。命令替换内部独立扫描。忽略函数声明名、普通参数、注释、逻辑或、参数展开的字面竖线、简单算术展开中的按位或、case 模式分隔符及 here-document 字面正文|
|DUPLICATE、CONFLICT|直接与传递同名记 WARNING，双方都是固定包版本且规范化后不同则改为 CRITICAL。范围与来源均不推断冲突，包括已锁提交的 Node 仓库简写|
|GHOST|WARNING，imports 中的生产引用未在直接依赖声明，即使已经传递引入|
|EOL|WARNING，engines.node 或 requires-python 任一分支下限低于 20 或 3.10（分别按版本分量比较），等于或高于下限不报，未声明不判定|

基础分 100，每条 CRITICAL 扣 25，每条 WARNING 扣 5，最低 0。有严重告警再取分数与 critical_cap 的较小值。Decimal 按 ROUND_HALF_UP 保留两位。

## 输出与复核

JSON 根对象含字符串 kind、policy、disclaimer、runtime_floor、critical_cap、score，整数 direct_count、critical_count、warning_count，以及 findings 数组。每项含字符串 level（WARNING 或 CRITICAL）、code、target（包名、匿名序号、清单、钩子或运行时）、message。Markdown 展示同一摘要和明细。
先核对仿冒候选及安装命令，再复核来源摘要、锁文件和版本冲突。仅供静态排查的辅助工具，不构成最终审计结论。

## 解析边界

- Node 仅将 dependencies 和 optionalDependencies 计为直接依赖。devDependencies、peerDependencies 不校验依赖结构或规格，不参与计分。清单须为对象，至少含 name、上述四个依赖区、scripts 或 engines 之一。
- Node 固定版本为三段数字，可带小写 v、前置 = 及其后的空格或制表符。预发布和构建标识以点分段，每段为非空 ASCII 字母、数字或连字符组合。版本主体及纯数字预发布段禁止多余前导零。比较时去掉等号、空白和 v，保留标识及大小写。支持字母开头的简单标签，v 后紧跟数字时按版本解析。
- Python 读取静态 project.dependencies 字符串数组或至少含一项依赖的 requirements。支持 extras、括号包裹的规格及 == 固定版本。直接依赖的数字规格在每个交集项、每个 `||` 分支都须带比较符，括号内同样适用。允许 `== != >= <= > < ~= ~ ^`，拒绝单等号、`pkg (>=1,2)` 和 `pkg (==1 || 2)`。仅 transitive 可用单个裸数字版本。固定版本允许 == 后空格或制表符、可选 v、任意段数字、a/b/rc、.post、.dev 数字后缀及 + 本地标识。比较忽略大小写、数字前导零及发布号末尾的零分量，本地标识的点、下划线和连字符等价。
- requirements 在环境标记引号外识别物理行首或空格、制表符后的 # 注释。先去除注释和注释前紧邻的空格、制表符，再删除行尾反斜杠和紧随的换行，不插入空格。注释内的反斜杠不续行。文件末尾的续行反斜杠缺少换行时返回 1。
- 普通依赖以分号引入环境标记，远程引用要求分号前有空格或制表符。URL 内部的分号和撇号保留为地址字符。只有环境标记中的单、双引号能保护其中的 # 和 `--hash` 文本，这些文本不提供摘要证据。引号状态跨续行保留，须在同一逻辑行内闭合。
- requirements 逻辑行末尾可有多个 `--hash=算法:摘要` 或 `--hash 算法:摘要`。等号后必须紧接算法名，省略等号时用一个或多个空格或制表符分隔。空值、等号后留空白再写摘要等格式错误均返回 1。
- 普通远程文件的单个 # 后按 & 分隔片段参数，完整的 `sha256=摘要`、`sha384=摘要` 或 `sha512=摘要` 可与其他参数并存。Python 远程引用中小写 egg 参数至多一个，须给出合法包名，若已声明包名则规范化后须一致。空值、非法值、重复和冲突均返回 1。匿名引用按 egg 命名，未提供时按直接依赖顺序编号。
- 识别 HTTP、HTTPS、Git、SSH 及带 git+ 前缀的地址，还有 `git@主机:路径`、`git@主机/路径`、github:、gitlab:、bitbucket: 和 Node 的 `组织/仓库#提交`（可省略 #提交）。协议和来源前缀只按 ASCII 忽略大小写，含 Unicode 形似字母的协议返回 1。普通 HTTP(S) 路径以 .git 结尾或带 .git@ 引用时按 Git 处理，.git 同样只按 ASCII 忽略大小写。带协议的地址须有主机，Git 须有仓库路径。用户名与主机之间的 @、主机名及查询参数均不提供提交证据。Node 本地路径（如 `./lib`、`../lib`）不支持，返回 1。
- Python 在 requirements 和 project.dependencies 中优先识别 `包名 @ 远程地址`，允许 extras 和省略空格。`git@https://example.com/pkg.git` 和 `git @ https://example.com/pkg.git` 的包名均为 git。只有在 @ 后未匹配到受支持的远程地址前缀时，才将 `git@主机:路径` 作为匿名简写处理。简写的主机后不能跟 `://`。具名引用同样按规范名检查 TYPO、重名、imports 和传递依赖。
- Git 在查询串和片段之前的路径中优先识别首个 `.git@`（忽略大小写）。此处的 @ 开始引用，其后的斜杠属于引用。例如 `pkg.git@dev/x#` 后即使跟 40 位十六进制提交也报 RAW_SOURCE。其他目录名和末段 .git 后缀前可包含 @，如 `team@dept/pkg.git`。路径中没有 `.git@` 且不以 .git 结尾时，从末段首个 @ 开始解析引用。
- Git 仅接受完整的 `@提交`、`#提交`、`#commit:提交`，均可追加以 `#egg=` 或 `#subdirectory=` 开头的片段，多个参数用 `&` 分隔。查询串、其他引用或多余片段不能拼成固定提交。Python 在提交之后读取 egg，包括 `#提交#egg=包名` 中的首个参数。与显式包名或 transitive 键冲突时返回 1。
- 简单环境标记要求一侧是变量、另一侧是闭合的单引号或双引号字符串。支持 `== != === ~= < <= > >= in not in`，可用括号、and、or 组合。变量限 python_version、python_full_version、os_name、sys_platform、platform_release、platform_system、platform_version、platform_machine、platform_python_implementation、implementation_name、implementation_version、extra。仅校验语法，所有声明都参与检查。
- 数字区间支持逗号或比较符前空白连接的交集与 `||` 分支。通配前缀和 Node 一、二段部分版本覆盖整个前缀，如 `==1.*` 覆盖 [1, 2)，`1.2.x` 与 `1.2` 覆盖 [1.2.0, 1.3.0)。运行时沿用相同边界。上下界倒置或相等且排斥端点时拒绝输入。仅检查显式边界和前缀，忽略 != 排除项，^、~、~= 仅取下限，不做完整版本求解。
- 安装脚本按 POSIX shell 的常用语法静态扫描。换行、命令分隔符及未引用的 if、then、elif、else、while、until、do、!、左花括号等可引出命令，不推断分支能否执行。`for i do wget --version; done` 与 `for i; do wget --version; done` 都触发 HOOK。循环变量和 in 后的枚举词不作为命令。
- 未引用的简单函数名后跟空括号（可有空格或制表符）视为声明，函数体和后续调用仍扫描。`wget() { :; }` 不触发，追加 `; wget` 或在函数体内调用 curl 会触发。
- 未引用或双引号内，未被转义的反斜杠紧接 LF 或 CRLF 时续行，不插入空格。识别 `$(`、`${`、`$((` 和算术结束符 `))` 时允许字符间出现一次或多次续行，嵌套展开也适用。前后缀删除模式的参数名前、名称内及 `#`、`##`、`%`、`%%` 前也允许续行，模式内单引号包裹的命令替换仍为字面文本。逻辑或 `||`、重定向等运算符以及函数名与空括号之间、空括号内部也支持续行。
- 识别变量赋值、前置重定向、env、sudo 和 command 前缀，支持 `env -i`、`env -u 名称`、`sudo -n`、`sudo -u 用户`、`command --` 等。command 的 p、v、V 短选项可分写或合写，含 v 或 V 视为查询。`command -pv curl` 和 `command -p -v curl` 不触发，`command -p curl` 触发。
- 未引用或双引号中的 `$(...)` 和反引号命令替换使用独立的引号及命令位置，单引号引用或已转义的起始符按字面处理。`echo "$(curl --version)"` 触发，`printf "%s" "$(printf "%s" "a|b")"` 不触发。双引号内的参数默认值继承外层双引号，单引号为普通字符。`echo "${x:-'$(curl --version)'}"` 触发，`echo ${x:-'$(curl --version)'}` 不触发。简单前后缀删除模式独立处理引号。`echo ${label:-left|right}` 中的竖线为文本。参数及算术展开内部的命令替换、展开外的管道仍检查。扫描中遇到未闭合的引号、命令替换、参数或算术展开时返回 1。
- 识别路径末段，兼容 Windows 盘符路径的正斜杠和反斜杠写法，也支持以 `.\` 或 `..\` 开头的路径。路径中仍识别 shell 转义，例如 `printf "%s" C:/tmp/a\|b` 的竖线是参数内容，未引用的竖线前有偶数个连续反斜杠时仍按运算符解析。单、双引号可跨行，双引号内可转义引号。词首 # 注释止于物理行末，注释末尾的反斜杠不续行。未实现完整的 shell、cmd 或 PowerShell 解析，无法保证识别全部选项、嵌套解释器、动态拼接或混淆。
- 简单 `$((1 | 2))` 和 `case x in x|esac|y) :;; esac` 不触发 HOOK。进入模式列表后（含可选的左括号后），`esac` 是普通模式词。分支命令和表达式外的管道仍检查。扫描中遇到未闭合的 case 返回 1。命中 HOOK 后停止扫描该脚本。
- here-document 支持 `<<` 和 `<<-`，按声明顺序跳过正文并从结束行后继续。分隔词未引用时，行尾奇数个连续反斜杠中的最后一个与换行一起删除，拼成逻辑行后再匹配结束词。行尾偶数个反斜杠不续行。引用或转义分隔词时正文全按字面处理，逐物理行匹配。仅 `<<-` 在匹配时忽略行首制表符。
- 空分隔词 `<<''` 或 `<<""` 要求实际的空行，正文最后一次换行后直接到达文件末尾不算结束行。非空结束行可省略末尾换行。每层 `$(...)` 内声明的所有 here-document 都须在该层结束前读到结束行，`echo "$(cat <<END)"` 返回 1。扫描中遇到缺失结束行、未引用分隔词的正文逻辑行含 `$(` 或反引号时返回 1。
- Python 3.10 仅支持简单 TOML 表、裸键、单行字符串、布尔值和可跨行的字符串数组。基本字符串支持 `\b`、`\t`、`\n`、`\f`、`\r`、转义双引号、双反斜杠、`\u` 后四位或 `\U` 后八位十六进制 Unicode 标量，拒绝 `\/`、代理码位和越界值。单引号字符串按字面读取。3.11+ 使用 tomllib。解码后仍执行控制字符检查。复杂规格可能被拒绝。
- 不读取源码、锁文件或凭据，不安装、不联网、不执行脚本。控制声明、提交及摘要只检查输入证据，不验证真实性。缺少 imports 或 transitive 时相应检查没有证据。无 SBOM 许可证或漏洞数据库审计功能。

## 资源索引

- engine.py 提供命令行、解析、规则与报告。
- test_engine.py 提供边界、示例、进程内 CLI 回归测试及本目录静态检查。运行 `python -X utf8 -m unittest discover -s 167_pkg_manifest_supplychain_audit -p "test_*.py" -v`。
