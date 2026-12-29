---
name: dockerfile-sec-bloat-linter
display_name: "Dockerfile 安全红线、非 Root 基线、密钥残留与镜像层体积膨胀静态审计器"
version: "1.0.5"
description: "Offline Dockerfile checks for runtime users, secrets, unsafe installs and layer bloat."
description_zh: "构建前检查 Dockerfile 的运行用户、密钥残留、下载方式、管理端口和依赖缓存，生成按行定位的静态报告。"
---
# Dockerfile 静态审计

适用于构建前自检和流水线红线筛查。仅为静态审计辅助工具，不构成最终审计结论。
Python 3.10+，仅标准库。离线读取单份 JSON，不执行指令，不输出原文、变量名或密钥值。

## 使用示例

在本技能目录执行。--demo 和 --input 必选其一，--format 可选 json（默认）或 md。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input case.json --format json --strict-exit
```

将以下内容保存为 UTF-8 的 case.json，可带 BOM。

```json
{
  "dockerfile": "FROM base:3\nCOPY . .\nRUN pip install -r requirements.txt\nUSER 1001",
  "caps": {"layer_cap": 2, "cache_cap": "15.50"}
}
```

示例有 1 个阶段、4 条逻辑指令、2 条文件层指令。第 2 行 EARLY_COPY、第 3 行 PIP_CACHE，
严重 0、预警 2，缓存罚分 15.50、膨胀分 25.50、安全就绪度 100.00，严格模式返回 0。
演示数据有 5 条严重告警、8 条预警。启用 --strict-exit 时，只要有 CRITICAL 就返回 2，
无告警或只有 WARNING 返回 0。未启用 --strict-exit 时有效输入均返回 0。
输入或参数无效时标准错误输出简短提示，返回 1。

## 输入与边界

根对象只接受必填 dockerfile（非空字符串，至少一个 FROM）与可选 caps（对象）。
拒绝重复 JSON 键和未知字段。所有规则、权重、默认值及自定义上限均为拟议 / PENDING_POLICY_PARAM。
caps 的各字段允许普通十进制数或十进制字符串，整数部分 1 至 5 位 ASCII 数字，最多两位小数。
拒绝布尔、非有限值和指数形式（包括 JSON 数字及参数字符串中的 e 或 E）。负零按零处理。

FROM 去除前置选项后接受 `镜像` 或 `镜像 AS 阶段名`，AS 忽略大小写。
阶段名转为小写后须完整匹配 `[a-z][a-z0-9_.-]*`，且在文件内不得重名。
例如 `Build_1.2-x` 合法，`1build` 非法，`Build` 与 `build` 重名。引用已有阶段也按小写名查找。

Dockerfile 使用 LF、CRLF 或 CR 分行，允许空格和水平制表符分隔参数。
除这些结构分隔符外，拒绝 C0、DEL、C1（U+0000 至 U+001F、U+007F 至 U+009F）及孤立代理码位。
解析后的命令、镜像、用户名、变量、端口和路径等词中不能含制表符。
RUN、COPY、ADD 的 JSON 数组必须非空且只含字符串，解码后每项均禁止全部 C0、DEL 和 C1。
RUN 数组首项为可执行文件名，不能为空或纯空白，后续参数可以为空字符串。
COPY、ADD 至少有一个来源和一个目标，各路径均不能为空。
WORKDIR 要求恰好一个非空路径词，含空格的路径可用引号包裹或反斜线转义空格。
指令名与路径之间允许制表符，引号内或反斜线转义的制表符均返回 1。WORKDIR 只计入逻辑指令数。
CMD、ENTRYPOINT、LABEL、VOLUME、STOPSIGNAL、HEALTHCHECK、SHELL、ONBUILD、MAINTAINER
仅计入逻辑指令数，参数含制表符时仍按 shell 分词检查分隔位置，不解码其中的 JSON 转义。

|caps 字段|默认|合法闭区间|边界处理|
|---|---:|---|---|
|layer_cap|12|整数 0 至 10000|小于或等于不报，首次大于报 LAYER_LIMIT|
|cache_cap|40|0 至 100|缓存罚分达到或超过时取上限|
|bloat_cap|100|0 至 100|膨胀分达到或超过时取上限|
|deduction_cap|100|0 至 100|安全扣分达到或超过时取上限，不改变等级或退出码|

## 规则与计分

跳过空行及整行 `#` 注释。续行按物理行原始末尾判断，优先于去除行尾空格和水平制表符。
只有物理行最后是奇数个连续反斜线时，才移除最后一个反斜线并直接拼接下一有效行。
到文件末尾仍缺少续行内容时返回 1。偶数个连续反斜线不触发续行。
反斜线后若还有空格或水平制表符，该行就不续行。若紧邻这些行尾空白的反斜线有奇数个，
保留第一个空白供分词检查，其余行尾空白忽略。词内的转义空格保留，转义制表符返回 1。
例如按 JSON 字符串写法，`"WORKDIR /app\\ "`、`"WORKDIR \"/app \""` 和 `"WORKDIR /app\\  # note"`
都保留路径末尾的一个空格。`"RUN echo ok\\ \nRUN true"` 计两条文件层指令，
`"RUN echo ok\\\t\nRUN true"` 返回 1。

RUN 在 shell 词首识别 `#`。
对 FROM、USER、ARG、ENV、EXPOSE、ADD、COPY、WORKDIR，本工具仅将参数开头或引号外未转义的空格、
水平制表符之后的 `#` 视为注释起点。反斜线转义的空格属于当前词，紧随的 `#` 保留。
例如 `COPY local\ #file /tmp/` 的来源和 `ENV NOTE=local\ #file` 的值均为 `local #file`。
若转义空格后另有未转义的空格再接 `#`，则从该 `#` 开始忽略余下内容。词内仍禁止制表符。
报告使用逻辑指令的首个物理行号。首阶段前只接受 ARG。全文件检查下列规则，运行用户仅看最终阶段。

|级别|代码|命中条件|
|---|---|---|
|CRITICAL|ROOT_USER|最终有效 USER 缺失、root、全零 UID 或变量未解析。引用已有阶段时继承其用户|
|CRITICAL|LATEST|外部基础镜像显式 latest 或省略标签，排除 scratch 和带摘要的引用|
|CRITICAL|REMOTE_ADD|ADD 任一来源以 ASCII 的 HTTP 或 HTTPS 方案开头（忽略大小写），后接 `://` 和至少一个非斜线、非空格、非制表符字符。只匹配前缀，不验证主机名。普通路径和 JSON 数组规则相同，排除目标路径及相似 Unicode 方案名|
|CRITICAL|PIPE_SHELL|curl 或 wget 直接管道至 bash、sh、ash、dash 或 zsh，忽略命令路径和重定向目标。管道前的 shell 取反符 `!` 不影响判定|
|CRITICAL|SECRET|ENV 或 ARG 敏感键有非空值，含引号内的纯空格。排除空值、无默认值的 ARG 和单一变量引用|
|CRITICAL|ADMIN_PORT|EXPOSE 单点或闭区间覆盖 22、23、3389。每端为 1 至 5 位 ASCII 数字，值在 1 至 65535 内且有序。协议可省略，仅接受 ASCII 的 tcp、udp、sctp，忽略大小写|
|WARNING|APT_SPLIT|同一 RUN 中 apt 或 apt-get 只有 update 没有 install，或执行 install 前尚未执行 update|
|WARNING|APT_RECOMMENDS|apt 或 apt-get install 缺少 --no-install-recommends|
|WARNING|APT_CACHE|最后一次 apt 或 apt-get 更新或安装后未在同一 RUN 清理索引。要求 rm 的星号可展开|
|WARNING|PIP_CACHE|pip install 缺少 --no-cache-dir，含常见版本及 python -m pip|
|WARNING|EARLY_COPY|COPY 来源含 . 或 ./，随后在同阶段安装依赖。排除前置选项含 --from 的 COPY，目标路径里的同名文字不影响告警|
|WARNING|TOOLCHAIN|仅一个 FROM 且调用工具或在下列依赖操作中显式安装工具（含 pip install cmake）。全文件只报首次命中，单独命名阶段仍计单阶段|
|WARNING|LAYER_LIMIT|跨阶段文件层指令数首次超限|

同一指令同一规则只计一次。缓存罚分为每条 EARLY_COPY 计 20 后受 cache_cap 限制。
膨胀分为缓存罚分加每条其他预警 10 分，再受 bloat_cap 限制。安全就绪度为 100 减去
每条严重告警 20 分的合计扣分，扣分受 deduction_cap 限制。使用 Decimal 和 ROUND_HALF_UP。

### 识别细节

- 敏感键按 ASCII 忽略大小写，匹配整个键或下划线后的完整后缀，同时尝试在小写转大写处拆词。
  词表包括 PASSWORD、PASSWD、PASS、TOKEN、SECRET、SECRET_KEY、API_KEY、PRIVATE_KEY、
  ACCESS_KEY、ACCESSKEYID、AUTHTOKEN、DATABASE_URL。以 _KEY 结尾的词也可省去该下划线，
  所有词均可追加 _VALUE。去除引号后恰为 `$NAME` 或 `${NAME}` 的值属于单一引用，
  NAME 须匹配 `[A-Za-z_][A-Za-z_0-9]*`。引号内的前后空格会保留。
  转义的美元符号按字面量处理，`ENV TOKEN=\$DEMO` 和 `ENV TOKEN="\$DEMO"` 均命中 SECRET。
  此规则同样适用于 ARG 默认值和 `ENV TOKEN 值` 写法。
- 去除 RUN 前置选项后，若以 `[` 开头，优先解析 JSON。合法 JSON 数组必须通过上述参数校验，
  空数组、非字符串项、控制字符、非有限数和指数形式均报错。仅当 JSON 语法不成立时，尝试识别
  独立的 `[` 和 `]` 包围的 shell 测试，如 `[ -d / ]` 或 `[ "$X" = yes ]`。支持单词测试、
  以 `!` 或短横线加单个英文字母起始的测试及常见二元比较（见 engine.py 的 TEST_BINARY）。
  一元和二元测试的操作数允许逗号出现在任意位置，如 `[ a, = a, ] && echo ok`、
  `[ -n foo, ]`、`[ -f ,name ]` 和 `[ -f a,b ]`。单词测试也接受 `[ foo, ]` 和 `[ ,name ]`。
  为避免把残缺数组当作单词测试，若唯一的词首尾有逗号，去掉两端所有逗号后能组成空数组
  或可解码的数组，则拒绝输入，如 `[ , ]`、`[ "sh", ]`、`[ ,1 ]`。此判断也包括非有限数和指数形式。
  先判断完整 JSON 语法，再验证数组元素类型。`[ 1e2 ]` 报错，`[ "echo", "1e2" ]` 中的字符串合法。
  `[ 1e2 = 1e2 ]` 中的 1e2 是 shell 单词。测试不求值，继续检查同一行后续命令及后续指令。
  COPY 和 ADD 无此回退。
- RUN 的 shell 形式识别 `|`、`|&` 管道与常见输入、输出和文件描述符重定向，符号前后可以没有空格。
  管道开头独立、未加引号且未转义的 `!` 只改变退出状态。`!curl`、`'!'`、`\!` 不作取反符。
  `curl file | sh>/dev/null` 命中，`curl file | cat>/tmp/sh` 不命中。连续重定向按顺序读取目标，
  `2>&1>log` 与 `2>&1 >log` 等效。缺少重定向目标按输入错误处理。
  仅含重定向的命令会中断直接管道匹配。`curl file | >out; sh -c true` 不命中，`curl file | >out sh` 命中。
  数组形式按参数直接检查。若首项为上述五种 shell 之一（可带路径），在开头连续的短选项中
  遇到含 c 的选项（如 -c 或 -ec），取紧随的一个参数作为单行脚本，缺失则报错。后续位置参数不作为脚本扫描。
  命令匹配取路径末段，跳过前导变量赋值、then、do、if 及可带路径的 sudo、env。
  例如 `/usr/bin/env /usr/bin/curl file|/bin/sh` 命中 PIPE_SHELL，
  单阶段中 `/usr/bin/env pip install cmake` 命中 PIP_CACHE 和 TOOLCHAIN。
- 清理索引要求 `rm -rf /var/lib/apt/lists/*`，也接受 -fr 或分开的 -r 与 -f。
  `'/var/lib/apt/lists/'*` 有效，`'/var/lib/apt/lists/*'`、双引号内或反斜线转义的星号无效。
- 依赖操作包括 apt、apt-get、apk、yum、dnf 的 install 或 add，pip 的 install，以及 npm、
  yarn、pnpm 的 ci、install 或 add。EARLY_COPY 标在此前各条符合条件的 COPY 行。
  apt 和 pip 识别常用的带值选项，如 `-o Acquire::Retries=3`、`--retries 3`、`--timeout=5`。
  跳过已识别的独立选项值后，取首个不以短横线开头的参数作为操作。需要独立值的选项位于末尾且缺值时拒绝输入。
- TOOLCHAIN 词表为 `gcc g++ build-essential make cmake clang rustc cargo musl-dev build-base`。
  除直接调用外，还检查依赖操作之后的各参数。系统包取首个 `=` 前的名称，npm、yarn、pnpm
  取首个 `@` 前的名称。pip 忽略包名大小写，取首个 `[`、`==`、`!=`、`~=`、`<`、`>`、`@` 或 `;`
  前的名称并去除尾部空白。版本比较符需要按 shell 语法加引号，如 `pip install 'cmake>=3'`。
  不读取依赖清单。`--no-cache-dir` 仅消除 PIP_CACHE。

### 严格模式对照

默认参数下，前两行依次为 `FROM base:1` 和 `USER 1001`。下表每行独立作为第 3 行。

|第 3 行|告警|安全就绪度|膨胀分|退出码|
|---|---|---:|---:|---:|
|`RUN ! curl file \| sh`|PIPE_SHELL|80.00|0.00|2|
|`RUN ["sh","-c","! curl file \| sh"]`|PIPE_SHELL|80.00|0.00|2|
|`RUN [ -d / ]`|无|100.00|0.00|0|
|`RUN pip install --no-cache-dir cmake`|TOOLCHAIN|100.00|10.00|0|

## 输出

JSON 根对象的字段如下。Markdown 展示相同指标和告警表。

- title、policy、disclaimer 为标题、政策标记和免责声明字符串。
- caps 为补齐默认值的四个参数，layer_cap 为整数，其余为两位小数字符串。
- instruction_count、layer_count、stage_count 为全文件逻辑指令数、RUN/COPY/ADD 总条数和 FROM 条数，均为整数。
- critical_count、warning_count 为严重与预警条数，均为整数。
- cache_penalty、bloat_score、security_score 是 0 至 100 的两位小数字符串。
- alerts 为按行号和代码排序的数组，每项含 line（从 1 起的整数）、level（CRITICAL 或 WARNING）、code 和 message（中文建议），后三项为字符串。

## 局限

这是常见语法的启发式检查，不验证镜像摘要、基础镜像实际用户、签名、端口映射或密钥真伪。
不模拟变量展开、实际重定向数据流、复杂 shell 控制流、递归嵌套脚本、heredoc、ONBUILD 触发或自定义转义字符。
不做完整语法校验，包管理器选项仅覆盖 engine.py 中 APT_VALUES 和 PIP_VALUES 列出的独立取值形式。
未覆盖的形式可能漏报、误报或被拒绝。指令计数不等于实际构建层数，罚分不代表字节数或耗时。

## 资源索引

- engine.py 提供解析、规则、评分、演示和报告。
- test_engine.py 在进程内使用内存输入测试 CLI、边界、对抗输入和文档示例，不创建临时文件或启动子进程。
