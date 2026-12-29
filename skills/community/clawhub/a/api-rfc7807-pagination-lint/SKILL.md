---
name: api-rfc7807-pagination-lint
display_name: "REST API 分页契约、幂等键、RFC 7807 错误规范与 Webhook 签名设计静态审计器"
version: "1.0.0"
description: "Offline REST contract checks for pagination, mutation safety, problem details and webhook signatures."
description_zh: "离线核对结构化端点声明、分页样例、错误响应和签名头，输出中文风险清单。"
---
# REST API 契约静态审计

用于接口评审、联调前自检和发布门禁。仅为静态辅助工具，不构成最终审计结论。
所有审计策略及阈值均为**拟议 / PENDING_POLICY_PARAM**，须由项目方确认。
错误字段完整性采用项目检查口径，不能视为 RFC 7807/9457 对所有成员的强制要求。

## 使用示例

在仓库根目录使用 Python 3.10+。将下列 UTF-8 JSON 保存为 contract.json。

~~~json
{
  "version": "1.2.0",
  "casing": "snake_case",
  "page_cap": 100,
  "endpoints": [
    {
      "id": "items", "method": "GET", "effect": "read", "collection": true,
      "params": ["cursor", "limit"], "max_page_size": 100,
      "fields": ["item_id"], "page": {"returned": 1, "total": 1, "next_cursor": null, "has_more": false}
    },
    {
      "id": "transfer", "method": "POST", "effect": "money",
      "headers": ["Idempotency-Key"],
      "errors": [{
        "status": 429, "headers": ["Retry-After", "RateLimit-Remaining"],
        "body": {"type": "about:blank", "title": "请求受限", "status": 429, "detail": "请稍后重试", "trace_id": "sample"}
      }]
    },
    {
      "id": "events", "method": "POST", "effect": "update",
      "headers": ["X-Signature", "X-Timestamp"], "webhook": {"algorithm": "HMAC-SHA256"}
    }
  ]
}
~~~

~~~text
python -X utf8 scripts/engine.py --input contract.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
~~~

--input 路径与 --demo 必选其一，路径为 - 时从标准输入读取。--format 取 json（默认）或 md。
有效输入默认退出 0。启用 --strict-exit 后有 CRITICAL 返回 2，仅 WARNING 或无发现返回 0。
参数或输入无效返回 1，错误写入标准错误流。示例文件应为 3 个端点、零发现。演示含 2 个严重项和 4 个警告。

## JSON 输入

输入为 UTF-8（可带 BOM）。除 body 扩展外拒绝未知字段。禁止重复键和非有限数字。
JSON 解码后的所有键和字符串值（含扩展内的嵌套内容）均禁止 C0、DEL 和 C1 控制字符
（U+0000 至 U+001F、U+007F 至 U+009F），转义写法同样拒绝。字符串外允许 JSON 格式空白。
数量必须为范围内的 JSON 整数值，允许等值小数及科学计数法（如 100.0、1e2、1000E-1），
拒绝非整数值（如 1e-2）、布尔及数字字符串。一般数量范围为 0 至 999999999999999999。
正负零均按零判断。系数全为零时，任意合法指数均可，例如 `0e1000000000000000000` 和
`-0e-9999999999999999999` 都可用于 total，不能用于要求正整数的 max_page_size。
所有非零 JSON 数字（含 body 扩展值）须能由 Python Decimal 精确表示。存储指数不得低于
`decimal.MIN_ETINY`，调整指数（最高有效位的十进制指数）不得高于 `decimal.MAX_EMAX`。
超出表示范围时输入无效，CLI 返回 1。数量还须满足各字段的范围限制。

- 根对象必填 version（非空无空白可打印 ASCII 字符串）、endpoints（非空对象数组）。
  可选 casing（snake_case 默认或 camelCase）、page_cap（1 至 1000，默认 100）。
- 端点必填 id（唯一，英文字母开头，最多 64 位字母、数字、下划线或短横线）、
  method（GET/POST/PUT/PATCH/DELETE/HEAD/OPTIONS）、effect（read/create/money/update/delete）。
- 端点可选 collection（布尔，默认 false）、params（查询名）、fields（业务响应字段名）、
  headers（请求头名）、errors（错误响应对象数组）、webhook（对象，存在即检查，可选 algorithm 标识符）。
  名称列表默认为空数组且各自不可重复。params、fields 和 body 成员名均为标识符，
  由英文字母或下划线开头，后接英文字母、数字、下划线或短横线。
  请求及响应头名由短横线分隔的 ASCII 字母数字段组成，忽略大小写。
- 仅集合 GET 可选 max_page_size（正整数，声明服务端上限）和 page（响应样例对象）。
  page 成员均可选。total、returned、offset 为非负整数，offset 仅限声明了 offset 的请求，默认 0。
  has_more 为布尔。next_cursor 或 nextCursor 只能出现一个，值为非空无空白可打印 ASCII 串或 null。
- errors 每项必填唯一 status（400 至 599），可选 headers（响应头名数组）和 body（对象）。
  body 中 type、title、detail、instance、trace_id 为字符串，status 同上。扩展值仅做通用 JSON 输入检查。

## 规则与边界

|检查|WARNING|CRITICAL|
|---|---|---|
|集合 GET|缺少 cursor、page_token（也识别 pageToken）或 limit + offset 组合|多个游标或游标与 offset 混用|
|页上限（拟议 / PENDING_POLICY_PARAM）|大于 page_cap 且不超过 1000|未声明或大于 1000|
|分页样例|游标缺下一游标字段，偏移缺 total|偏移带下一游标，has_more 与游标非空性冲突|
|数量一致性|无|returned 超声明上限，非空页 offset + returned 超 total，偏移 has_more 或游标后页信号与数量矛盾（含可判定的 returned 缺省情形）|
|操作|无|GET 非 read，或 POST create/money 缺 Idempotency-Key|
|429|缺 Retry-After 或没有任何 RateLimit-* 头（两类分别检查）|无|
|错误样例|缺 type、title、status、detail、instance 或 trace_id 二选一关联标识，空白文本视为缺失|body.status 与响应状态冲突|
|Webhook|无|算法不是 HMAC-SHA256（忽略大小写），或缺 X-Signature、X-Timestamp 中任一头|
|命名与版本|params、fields、下一游标名违反 casing，或 version 不符合 SemVer 2.0.0|无|

等于或低于建议上限通过上限检查。以下数量规则只在提供 total 时判断后页矛盾。
偏移模式按 params 含 offset 识别，游标模式按含任一游标参数识别，两种模式混用时分别检查。

|模式|提供 returned|省略 returned|
|---|---|---|
|偏移 MORE_CONFLICT|已给出 has_more 且与 `offset + returned < total` 的真假不符|has_more 为 true 且 `offset >= total`，或为 false 且已声明上限并满足 `offset + max_page_size < total`|
|游标 END_CONFLICT|returned 等于 total 且指示后页|total 为 0 且指示后页|

游标指示后页指下一游标非 null 或 has_more 为 true。省略 returned 时，可能的返回条数从 0 起，
上界只取端点声明的 max_page_size。page_cap 和 1000 仅用于审计上限声明。偏移剩余条数恰好等于
声明上限时，has_more 为 false 仍可能成立。游标没有起始位置，不能仅凭 total 大于上限推断存在后页。
显式返回 0 条允许 offset 超过 total。缺少 total 时仍检查返回条数是否超声明上限以及游标与 has_more 的一致性。

snake_case 使用小写字母开头及单下划线分段，段内允许数字。
camelCase 以小写字母开头，仅允许英文字母数字。版本须为三段无多余前导零的数字，
可依次带以 `-` 开头的预发布和以 `+` 开头的构建后缀。后缀各由点分隔的非空标识组成，
仅允许 ASCII 字母、数字、短横线。预发布中的纯数字标识不允许多余前导零，构建标识允许。
符合 version 输入字符要求但不符合上述版本规则时仅报 SEMVER 警告。
仅检查已提供的样例和声明，不从路径或描述猜测操作，不解析完整 OpenAPI，不做差异比较、
真实验签、时间戳新鲜度验证、重放测试、队列模拟或线上请求。未提供 errors 时不评价错误响应。

## 输出与资源索引

JSON 返回 title、policy、disclaimer、casing（字符串），page_cap、hard_cap、endpoint_count、
critical、warning（整数）及 alerts（按检查顺序排列的数组）。每项含字符串 id（$ 表示全局）、
level（WARNING/CRITICAL）、code（规则码）、message（中文说明）。Markdown 展示相同统计与发现。

- engine.py 提供离线 CLI。Python 调用用 `audit(load(raw))` 执行同样的检查，raw 为 UTF-8 字节。
  `load` 负责 JSON 解码、重复键及控制字符检查，`audit` 接收已通过这些检查的契约，数量使用 int 或 Decimal。
  两步均使用独立的 Decimal 上下文，调用方的精度、舍入、指数范围与异常捕获设置不影响审计结果。
- test_engine.py 覆盖分页边界、Decimal 上下文隔离、极端指数、长版本串、异常、文档样例与进程内 CLI 退出码。
- SKILL.md 为契约与使用说明。
