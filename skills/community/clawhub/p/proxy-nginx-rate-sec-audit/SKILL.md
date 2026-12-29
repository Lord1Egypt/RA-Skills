---
name: proxy-nginx-rate-sec-audit
display_name: "Nginx / Envoy / Ingress 反向代理安全加固、限流防刷与超时级联冲突审计器"
version: "1.0.4"
description: "Offline lint of Nginx text and normalized Envoy or Ingress routes with Decimal peak estimates."
description_zh: "离线检查代理配置中的敏感路径、限流、连接复用、超时链和缓冲区冲突。"
---
# 使用示例

Python 3.10+，仅标准库。在仓库根目录运行。适用于上线评审、限流复核及间歇性 502、504 排查。
全部策略和示例参数均为拟议 / PENDING_POLICY_PARAM。仅供静态辅助排查，不构成最终审计结论。

~~~text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
~~~

--demo 与 --input 必选其一。--input 接受 UTF-8 JSON 文件路径或 -（标准输入）。
--format 可选 json（默认）或 md。成功返回 0，启用 --strict-exit 后有 CRITICAL 返回 2，
仅 WARNING 仍为 0。参数、读取或输入错误写入标准错误并返回 1。--help 显示帮助。
演示含正常认证路由、公开写入口和别名风险，严格模式返回 2。

下列任一对象可保存为 case.json，预期均无告警。第一个示例峰值为 9，第二个为 12。

~~~json
{
  "kind": "nginx",
  "config": "http { limit_req_zone $binary_remote_addr zone=r:1m rate=5r/s; limit_conn_zone $binary_remote_addr zone=c:1m; server { server_tokens off; ssl_protocols TLSv1.2 TLSv1.3; ssl_ciphers HIGH:!MD5; client_max_body_size 1m; proxy_read_timeout 20s; location /api { limit_req zone=r burst=4 nodelay; limit_conn c 3; } } }",
  "defaults": {"client_s": 30, "upstream_s": 15, "gateway_idle_s": 20, "upstream_idle_s": 25},
  "locations": {"/api": {"public": true, "write": true}}
}
~~~

~~~json
{
  "kind": "envoy",
  "defaults": {
    "server_tokens": false, "tls": ["TLSv1.3"], "ciphers": ["HIGH", "!RC4"],
    "body_bytes": 4096, "client_s": 30, "gateway_s": 20, "upstream_s": 15,
    "gateway_idle_s": 20, "upstream_idle_s": 25
  },
  "routes": [{
    "id": "A", "path": "/auth", "connections": 4,
    "bucket": {"max_tokens": 8, "tokens_per_fill": 2, "fill_interval_s": "0.5"}
  }]
}
~~~

## 输入契约

根对象 kind 必填，取 nginx、envoy 或 ingress。拒绝重复 JSON 键、额外字段及空路由。
所有 JSON 字符串（含键、config 和注释）解码后禁止 C0、DEL、C1（U+0000–001F、
U+007F–009F）和孤立代理码位，转义写法同样检查。JSON 字符串外可正常换行缩进。
数值用十进制 JSON 数或数字字符串，整数部分 1 至 15 位，可带 1 至 6 位小数。
数字字符串允许前导零，计入位数。未加引号的数字遵循 JSON 语法，不能有多余的前导零。
仅接受 ASCII 数字，可带负号，不接受正号、科学计数、布尔或非有限值。负零归零。
除特别注明，数量和时间为正，字节、连接、突发和令牌数须为整数值。
布尔仅接受 true、false。路径、别名、代理目标及列表项为非空可打印 ASCII 标记（不含空格）。
即使被全部路由覆盖，defaults 仍须合法。告警只根据各路由生效的值生成。

### nginx

必填 config 为单行配置文本，指令间可用空格分隔。请先展开所有 include，移除行间注释再合并行。
至少一个字面 location，可分别省略外层 http、server。支持普通前缀、`^~` 前缀和 `=` 精确匹配，
拒绝正则和嵌套 location。`=/assets` 与 `= /assets` 等价，`^~/api` 与 `^~ /api` 等价。
去除修饰符后的路径须以 / 开头且唯一，用于查重、locations 匹配和报告输出。
可选 defaults 仅含下表时间字段。可选 locations 按已有路径映射到对象，仅接受可选 public、write 布尔值。
请显式标注写入口。

以下示例字符均指 JSON 解码后的配置文本。

- 单、双引号仅在词首开始引用。引号内结构符按文本处理，闭引号后须接空格、分号或左花括号。
  未加引号的词内保留引号，如 `can't`、`/ad'min'`。仅词首的 `#` 开始行尾注释，
  右花括号仅在词首结束块，`/a}b` 是完整路径。
- 反斜杠使下一字符不参与分词。转义单引号、双引号或反斜杠时去掉转义符，
  `\t`、`\r`、`\n` 会产生控制字符，按输入错误处理。其余转义保留反斜杠，
  如配置中的 `/adm\in`（JSON 字符串写作 `"/adm\\in"`）与 `/admin` 不同。
- 未加引号的 `${name}` 按变量文本保留，名称只允许一个或多个英文字母、数字或下划线。

|层级|允许的块和指令|
|---|---|
|根层|最多各一个 events 和 http。有 http 时，根层不得并列服务、路由、上游或路由审计指令。省略 http 时根层兼作 http 层|
|http 层|最多一个具名 upstream，最多一个 server。省略 server 时直接放置 location。有 server 时全部 location 必须在其内部|
|server 块|只允许 location 子块。http、server、events 块均不带参数|
|events、upstream、location 块|均不接受子块。upstream 内的 server 地址为分号结尾的普通指令，keepalive_timeout 只允许一条单值指令|

任何层级的 include、未知块、错层块或块与指令混用均为输入错误。
一般路由审计指令按 http、server、location 同名就近覆盖。allow 和 deny 作为一组继承，
本层出现任一条时整组替换上层列表。`return` 按下述执行顺序处理。
每层同名路由审计指令只允许一条（allow、deny 可多条）。即使被覆盖或不会执行，也验证格式、数值范围和区名引用。
server_tokens、limit_req_dry_run、limit_conn_dry_run 只接受 on 或 off，satisfy 只接受 all 或 any。
internal 不带参数。allow、deny、auth_basic、auth_basic_user_file、auth_request、alias、proxy_pass 各接受一个非空参数。
ssl_protocols 接受一个或多个协议，ssl_ciphers 接受一个套件表达式。

`return 状态码 [正文];` 接受一个或两个参数。状态码仅含 ASCII 十进制数字，按数值校验 0 至 999，
允许前导零，不受数量字段的 15 位长度限制。正文占一个参数，可用引号表示空字符串或带空格的文本。
例如 `return 0403;` 和 `return 403 "";` 均表示拒绝，`return 403 a b;`、`return 9999;` 为输入错误。
单参数跳转形式仅识别小写 http 或 https 后接冒号和双斜杠，或以 `$scheme` 开头的目标，
按 302 处理，不算拒绝。这里只检查目标前缀。

**无条件返回的执行顺序**

1. server 的 `return` 先于 location 选择。此时仍按每个已列出的路径及其 public、write 标注出报告，
   但 location 内的所有指令均不生效，包括 `internal` 和另一条 `return`。
   为兼容省略外层的配置片段，解析器也接受 http 层的 `return`，作为 server 未声明时的默认返回。
2. 没有上层返回时，才采用 location 的配置。location 的 `internal` 在该层 `return` 前限制外部访问。
3. 任一生效的 `return`（包括跳转）均在请求限速、并发检查、ACL 和认证之前结束处理，
   与这些指令的书写顺序无关。即使已继承或显式声明，也不计入保护或限额，仍按公开性及路径标注检查缺失限额。
4. 直接返回不访问上游或别名内容。跳过 ALIAS、DYNAMIC_HOST、TIME_GAP、CLIENT、EARLY_504、
   IDLE_502、BUFFER、BUFFER_GAP。继续检查生效层的版本、协议、套件和请求体上限。

使用同一 http 层声明 limit_req_zone 键 zone=名称:容量 rate=正整数r/s 或 r/m、
limit_conn_zone 键 zone=名称:容量。区名由字母数字、下划线或短横组成，不重复。
使用 limit_req zone=名称 [burst=正整数] [nodelay]、limit_conn 名称 正整数。
速率数值、burst、连接数及 proxy_buffers 数量仅接受 1 至 15 位 ASCII 十进制数字。
相应 dry_run 为 on 时仍验证区名和数量，
但不计入限流或并发保护。
对没有生效 `return` 的路由，proxy_read_timeout 覆盖 gateway_s，唯一 upstream 块的
keepalive_timeout 覆盖 gateway_idle_s。按单池片段估算，即使未写 proxy_pass 也沿用该池，
不解析实际目标与池名的对应关系。面向客户端的 keepalive_timeout 不作为连接池参数。
时间支持整数 ms、s、m、h，裸数为秒。
大小为整数，裸数为字节，支持二进制 k、m、g（大小写均可）。client_max_body_size 对应 body_bytes，可为 0。
时间和大小的原始数字串至多 15 位，换算为秒或字节后整数部分也至多 15 位，含限流区和连接区容量。
例如 `client_max_body_size 931322g;` 在范围内，`931323g` 换算后为 16 位字节数，返回 1。
该上限不限制由合法输入算出的峰值等结果。
proxy_buffer_size、proxy_buffers 数量 大小、proxy_busy_buffers_size 分别对应首部、缓冲组、繁忙容量。

### envoy / ingress

两者使用相同的归一化 JSON，需先从有效配置提取参数。必填 routes 为非空对象数组。
各项必填 id（字母开头，后续字母数字、下划线或短横，总长至多 64，唯一）、path（以 / 开头）。
可选 defaults 可含下表前三组，路由同名字段优先。其余字段只能在路由上提供。

|组|可选字段和类型|
|---|---|
|安全|server_tokens 布尔，tls、ciphers 字符串数组，body_bytes 非负整数|
|时间（秒）|client_s 客户端、gateway_s 网关读取、upstream_s 服务 SLA、gateway_idle_s 网关连接池空闲、upstream_idle_s 上游空闲|
|缓冲（字节及个数）|header_bytes、buffer_count（至少 2）、buffer_bytes、busy_bytes|
|标注|public 默认 true，write、protected 默认 false，均为布尔|
|代理|alias 别名和 proxy_pass 目标为字符串，按前缀路由检查|
|限流|connections 并发整数。rate 和 bucket 两对象至多给一个，以下内部字段均必填|
|rate|rps 正数、burst 非负整数、nodelay 布尔|
|bucket|max_tokens 容量、tokens_per_fill 单次补充量（不超过容量）、fill_interval_s 补充间隔秒数|

## 规则与边界（拟议 / PENDING_POLICY_PARAM）

|触发条件|级别与代码|
|---|---|
|版本披露开启或未确认关闭，协议为空或含 TLSv1.2、TLSv1.3 之外的项|WARNING TOKENS、TLS|
|套件缺失或数组为空，或有 RC4、3DES、DES、MD5、aNULL、eNULL、NULL、EXPORT、LOW 标记|WARNING CIPHERS 或 WEAK_CIPHER|
|请求体上限缺失或等于 0，代理目标的授权部分（authority）含变量|WARNING BODY、DYNAMIC_HOST|
|非精确匹配前缀不以 / 结尾且 alias 以 / 结尾|CRITICAL ALIAS|
|公开未保护路径首段为 metrics、admin、.git|CRITICAL EXPOSED|
|公开的 auth、login、api 首段或公开写入口缺少请求限速|NO_RATE，未保护写入口 CRITICAL，其余 WARNING|
|上述入口缺少独立并发上限|WARNING NO_CONN|
|五个时间未给全，或仅给部分缓冲参数|WARNING TIME_GAP、BUFFER_GAP|
|client_s < gateway_s 或 gateway_s < upstream_s|WARNING CLIENT、EARLY_504，等于或大于均不触发|
|upstream_idle_s < gateway_idle_s|CRITICAL IDLE_502，等于或大于均不触发|
|busy_bytes 小于 max(header_bytes, buffer_bytes) 或大于 (buffer_count − 1) × buffer_bytes|CRITICAL BUFFER，两端相等均允许|

三种输入均按原路径区分大小写，首段须完整匹配，后接 / 或路径结束。
`/Admin` 不触发 EXPOSED，`/API` 不因首段触发 NO_RATE 或 NO_CONN。部署若忽略大小写，
请另行核对等价路径，显式 write 标注仍独立生效。

仅比较已提供且生效的参数。公开未保护指 public 为真且 protected 为假。公开路由即使有认证仍检查限流。
Nginx 默认公开。生效的 internal 或直接返回 403/404/444 视为受保护且默认非公开，
locations 中的 public 可覆盖公开性，保护判定不变。其他直接返回码本身不提供保护。

未直接返回时，按配置顺序查找第一条目标为 `all` 的访问规则。若为 `deny all`，计作受限；
若为 `allow all` 或没有兜底规则，ACL 本身不算保护。其后的规则不能改变结果。
此前的特定地址规则可能构成例外，不推演地址范围或逐个客户端的可达性。

未直接返回时，按以下规则判断认证保护。这个判定同时影响 EXPOSED 和公开写入口的 NO_RATE 级别。

- `auth_basic` 与 `auth_basic_user_file` 分别按 http、server、location 就近继承。
  只有生效的 `auth_basic` 参数非 `off` 且同时配置了用户文件，才计入 Basic 认证。
  单独声明认证域或用户文件均不足。`auth_basic off;` 关闭继承的 Basic 认证。
  仅核对指令，不读取用户文件，不验证其存在性、权限或内容。
- 生效的 `auth_request` 参数非 `off` 时，独立计入认证，无需 Basic 认证或用户文件。
- 默认 `satisfy all` 下，任一上述认证生效即计作保护。`satisfy any` 下，无 ACL 或只有 deny 时，
  仍计入认证。若有效列表含 allow，则可能单独放行，不单凭认证判定受保护。
  首条兜底规则为 `deny all` 时，ACL 自身仍计作保护。仅有特定目标的 deny 本身不足以保护路径。

|Nginx 路径和配置片段|相关告警和严格模式退出码（假定无其他严重告警）|
|---|---|
|`/admin` 中 `deny all; return 200 ok;`|CRITICAL EXPOSED，2|
|公开写入口 `/api` 中已配置限速和并发，另有 `return 200 ok;`|CRITICAL NO_RATE、WARNING NO_CONN，2|
|server 返回 403，`/admin` 返回 200|无 EXPOSED，0|
|server 返回 200，`/admin` 返回 403|CRITICAL EXPOSED，2|
|`/admin` 中 `deny all; allow all;`|无 EXPOSED，0|
|`/admin` 中 `allow all; deny all;`|CRITICAL EXPOSED，2|
|`/admin` 中 `auth_basic Restricted;`|CRITICAL EXPOSED，2|
|`/admin` 中 `auth_basic Restricted; auth_basic_user_file users;`|无 EXPOSED，0|
|`/admin` 中 `satisfy any; deny unix:; auth_basic Restricted; auth_basic_user_file users;`|无 EXPOSED，0|
|`/admin` 中 `satisfy any; allow unix:; auth_basic Restricted; auth_basic_user_file users;`|CRITICAL EXPOSED，2|
|`/ok` 返回 204，连接池空闲 30 秒、上游空闲 10 秒|无 IDLE_502，0|

Nginx ssl_ciphers 先按冒号拆为非空项。三种模式都按冒号或逗号分隔选择器。
弱标记匹配不区分大小写，边界为选择器首尾、短横、下划线或内部加号。
RSA+RC4、RC4+SHA 等交集表达式会告警。跳过以 !、-、+ 开头的整个排除、删除或重排选择器。
缺少显式上限或协议仅表示配置证据不足。

proxy_pass 支持裸目标或任意大小写的协议名后接冒号和双斜杠。协议名以英文字母开头，
后续可用英文字母、数字、加号、点和短横。去掉该前缀后，首个 /、?、# 之前的部分必须非空。
仅在这一部分检查 $name 或 ${name}（名称为一个或多个英文字母、数字或下划线）。
只在路径、查询或片段中出现变量不触发 DYNAMIC_HOST。

按单个限流键估算一秒放行预算。分钟速率除以 60，排队时峰值取稳态 RPS，
nodelay 时加 burst（缺省 0）。桶稳态为补充量除以间隔，峰值按满桶容量加一秒平均补充量。
这是连续近似，未模拟离散补充相位、毫秒调度、请求时长与多实例，并发数不换算为 RPS。

## 输出与局限

JSON 顶层为 kind、policy（拟议标记）、disclaimer（辅助声明）、routes、alerts。
routes 按输入顺序列出 id（Nginx 自动 L1 起）、path、rps、peak_rps、connections、
times 和 buffers（仅含已给出且生效的对应字段）。Nginx 直接返回时 times 只保留已提供的 client_s，
buffers 为空对象。数值为定点字符串，ROUND_HALF_UP 至最多六位小数，
未配置或未生效的速率、峰值、并发为 null。alerts 每项含 id、level、code、message。
md 显示声明、路由测算及风险列表。表格中路径的竖线和反引号分别显示为 %7C 和 %60，
未配置或未生效的速率、峰值、并发显示为破折号。

仅支持单服务配置片段，先展开 include，拆分多服务和复杂条件。忽略无关普通指令，
不替代完整语法验证、证书验证、密码套件展开、动态变量来源追踪或实际压测。
仅检查列出的路径，无法推断未列出的敏感资源。读取间隔超时与端到端 SLA 的比较仅作提示。

## 资源索引

- engine.py 提供离线 CLI 与脱敏演示。
- test_engine.py 包含规则、示例及 CLI 回归测试。
- SKILL.md 记录输入输出契约和审计边界。
