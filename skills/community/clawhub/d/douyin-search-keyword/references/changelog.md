# 抖音关键词搜索 (Douyin Search & Analytics) 更新日志

## 2.0.0

- 单次命令默认最多等待 120 秒，新增 `--max-wait`（10–900 秒）调整；到时返回 `TIMEOUT` 与任务 id，可用 `--id` 续查。轮询间隔最长 10 秒。
- 文档并入低粉爆款剧本 `references/low-follower-viral.md`：作品搜索 → 互动初筛 → 博主粉丝（`--limit 0`）；可选把 `play_addr` 交给 `video2text-ai` 转文案。阈值由用户给出。
- 大版本：代码目录改为 `scripts/`，六个命令走公共任务流水线。不考虑与 1.x 入口兼容。
- Create 必须返回任务 uuid；缺失则立即失败。查询只按 `id` 取数，不再按业务字段回落。
- 新增 `--id`：可单独续查；与业务参数互斥。`--dry-run` 只校验格式（含 uuid）。
- stdout 信封在拿到任务 id 后回传 `request.id`。`TIMEOUT` 后续查用 `--id`。
- 上游 12 按文案拆分：「获取失败」→ `TASK_FAILED`；「任务id错误」/「请提供…」→ `INVALID_ARGS`。无包月文案的 14 映射为 `API_ERROR`，不再误判 `PLAN_LIMIT`。
- 文档改写时间窗：开放窗、去重窗、无 id 取数窗、CLI 等待不是同一个数；按 id 取数不走 60 分钟窗。
- `--help` 中 `--json-args` 示例保留反斜杠转义。

## 1.5.4

- 热榜切换到实时接口：`POST /api/douyin/hot/category` + `GET /api/douyin/hot/info`（废弃同步 `GET /api/douyin/hot-search`）。
- 新增可选 `--category`：`default` 热点（默认）、`seeding` 种草、`fun` 娱乐、`social` 社会、`challenge` 挑战；显式非法值直接 `INVALID_ARGS`，不改写成默认。
- 热榜改为异步创建+轮询；成功/empty 可带 `cost`；支持 `--save`（与 search 一致）。
- 出参对齐用户端文档（`word` / `position` / `hot_value` / `label` 等，多为字符串）；更新 schema 与文档。

## 1.5.3
- 用户搜索开放筛选：`--fans`（0–5）与 `--type`（0–3），创建/查询透传后端；非法枚举直接 `INVALID_ARGS`。
- 用户搜索出参对齐后端：补充 `uid`、`unique_id`、`gender`、`verification_type`、`enterprise_verify_reason`、`custom_verify`、`live_status`、`room_id`（原样透出；空值可能省略）；更新 schema / options / readme。
- 修复查询 `errcode=1`（处理中）被映射成 `API_ERROR`、轮询误走「重试」且耗尽不抛 `TIMEOUT` 的问题；现保留内部码 `1` → `pending`，次数用尽仍为 `TIMEOUT`。
- 新增 [SECURITY.md](../SECURITY.md)：唯一外联域名、TOKEN 边界、默认不落盘、只读公开数据。
- 工程闸门：`npm test` / `npm run validate`（`src/tools/pack-validate.js` + `check-version.js`）；覆盖参数、URL/关键词、业务码、dry-run/version 的 `node:test`。
- CLI 支持 `--dry-run`（只校验并打印 `request`，不创建任务）、`--version`、`--doctor`（Node / TOKEN 格式 / HTTPS，不建任务）。
- 新增 `examples/` 脱敏样例信封（success / empty / AUTH / PLAN_LIMIT / dry-run）。
- `package.json` 补 `files`、`test` / `validate` / `check` 脚本。

## 1.5.2
- 精简 frontmatter：删除 `metadata.keywords` / `metadata.category`；有价值词并入精简 `tags`（触发仍以顶层 `description` 为准）。
- 再删无效字段：`openclaw.emoji`、`metadata.enabled` / `runtime` / `env_desc`（门禁仍靠 `openclaw.primaryEnv` + `requires`）。
- 精简 `metadata.examples`：保留六命令主路径中的 search / user-search / post / comment（舆情+痛点）/ detail；去掉 hot、获客编排、链式占位与参数变体。
- HTTP 429/5xx：可重试（429→`RATE_LIMITED` 且 `noRetry=false`；与业务裸 2 区分）；`classifyPollError` 不再把所有 `ApiError` 一刀切为 fail。
- Create 成功读取出参 `id`（任务 uuid）：有 `id` 时查询 `/info` **只传 `id`**（不带 keyword/url 等业务字段，避免 uuid 未命中时静默回落他单）；无 `id` 或形态不符时仍只按业务字段查。
- `pickTaskId` 校验标准 36 字符 uuid 形态，脏值视为缺失。
- `contract.md` 写入「上游异步任务」约定；明确 CLI 入参/出参 schema 与 stdout 信封**不含**任务 uuid。
- 执行示例改为 `node "<SKILL_ROOT>/scripts/douyin/…"`；faq 去掉宿主写死路径，统一用 `<SKILL_ROOT>` 占位。
- 搜索/用户搜索结果 enrich 与评论对齐：非对象元素原样跳过，避免 `null` 解引用 TypeError。
- 布尔 flag（如 `--save`）：裸 flag 为 true；`--save=false`/`0` 为 false；非法赋值报错（与 `--json-args` 布尔语义对齐）。
- 业务码映射：`410`（TOKEN 停用 Gone）/`405`（未开通）/`77`（过期）→ `AUTH_ERROR`；未知数字码兜底 `API_ERROR`（不再裸透出 `"410"`）；传输层补 `HTTP_404`/`HTTP_410` 中文说明。

## 1.5.1
- Windows cmd / PowerShell 双壳可复制示例写入 `SKILL.md`；硬规则「cmd 只用双引号」。
- `references/faq.md` 增加引号/拆参失败症状表、双壳例与绝对路径例。
- 五 CLI 支持 `--json-args`（与传统 flag 互斥；键名用 `keyword`/`url`/`sort` 等）；`parseCliArgs` 统一入口；SKILL/faq 补例。
- stdout 信封顶层可选 `cost`（透传取数接口花费估算；热榜/错误省略）。
- 成功结果默认不落盘；`--save` 或 `GUAIKEI_ENABLE_LOG=1` 时写入系统临时目录 `douyin-guaikei/logs/`（不再写技能目录 `logs/`）。
- `backendCodes`：在余额文案判断之后将裸 `errcode === 14` 稳定映射为 `PLAN_LIMIT`（详情 14=余额仍靠 errmsg 先命中）。
- 补全 `requestApi` 创建重试注释：以 `noRetry` 为准（频控等稳定业务码不重试）。

## 1.5.0
- 补齐 `CheckDayMoney` 日消费上限：`errcode 18` / 对应文案 → 稳定 `DAILY_LIMIT`（禁止同参重试）。
- 收口：统一「errmsg 优先」映射（`PLAN_LIMIT` / `INSUFFICIENT_BALANCE` / `RATE_LIMITED` / `DAILY_LIMIT`）。
- 分层披露：`SKILL.md` 压缩为执行卡（保留价值与场景）；NL 映射 / 输出契约 / 错误全表 / 追问 / FAQ 下沉到 `references/`，SKILL 保留入口总表；命令参数详表对调到 `readme.md`（GitHub 默认页）。
- 抽出 `validate/aweme.js`（`parseDouyinAweme`）；`detail-cli` 改为依赖 aweme，不再挂靠 `validate/comment`；`comment.js` 保留 re-export 兼容。
- 成功与错误共用 `writeJson` drain；`finishSuccess` 先落盘再刷 stdout，再 stderr 提示后 `exit(0)`，降低管道截断与崩溃丢日志风险。
- 分享文案抽链补齐中文引号/书名号等停止符与尾部清理，避免 `「」『』“”‘’` 污染 URL。
- `references/contract.md` 信封 `timestamp` 示例与 `time.js` 对齐：`YYYY/M/D HH:mm:ss`（`/` 分隔、月日不补零）。

## 1.4.3
- 新增用户搜索命令 `user-search-cli.js`：按关键词搜抖音用户/达人/账号，返回 `sec_uid`、昵称、粉丝、获赞、作品数等；有 `sec_uid` 时补 `author_url`。
- 意图路由：关键词找对标账号 → 用户搜索；已有主页链接/`sec_uid` → 作品命令；搜视频/图文仍用 `search-cli.js`。
- 包月 Token 用户搜索上限调整为 20（视频搜索/作品仍为 30），超限为 `PLAN_LIMIT`。
- 文档并入公域获客剧本 `references/customer-acquisition.md`（search→comment 线索流水线）；SKILL 增加获客触发与路由。与需求挖掘同时出现时先追问；不编造隐私联系方式。
- 校验修复：后端 errcode 映射改为按 `errmsg` 判别——包月条数→`PLAN_LIMIT`，余额不足（含详情接口的 14）→`INSUFFICIENT_BALANCE`，短时过多→`RATE_LIMITED`；避免详情余额错误被误标为套餐超限。
- 评论结果对 `reply_comment` 同步补 `create_time_str` / `user_url`，与需求挖掘剧本字段约定对齐。

## 1.4.2
- 明确套餐双上限：技能硬上限仍为 10000（按量）；包月 Token 搜索/作品最多 30、评论最多 50。
- 后端 errcode `14` 映射为稳定 `PLAN_LIMIT`；Agent 禁止同参重试，可建议降 `--limit` 或升级套餐（须用户同意）。
- 文档与示例同步：避免包月用户按「搜索 50 条」示例直接踩坑。

## 1.4.1
- 新增作品详情命令 `detail-cli.js`：一条视频或图文的文案、互动和作者，不取评论，也不取博主作品列表。同一链接大约 20 分钟内复用已有任务。
- 需求挖掘改为可执行步骤：先取评论，再按固定四段输出痛点、诉求、差异化信号和样本说明。
- 排序、时间、时长、类型和条数只接受十进制整数。`0x10`、`1e4` 这类写法直接失败，不再换算后继续请求。
- 搜索、评论、作品、热榜的结果结构与约定不一致时返回 `API_SCHEMA_CHANGED`，不再显示成没有结果。作品结果里带错误说明时同样按失败返回。
- 热榜失败最多重试 3 次，不再套用大约 22 分钟的长查询。

## 1.4.0
- 写明搜索大约 9 分钟、作品和评论大约 20 分钟的任务复用窗口。热榜不走这组复用。
- 创建阶段最后一次失败不再打成「还要重试」。stderr 时间与信封一样用北京时间。
- 支持 `--` 结束选项。以 `-` 开头的关键词用 `--keyword=-AI` 或 `node scripts/douyin/search-cli.js -- -AI`。
- 日志文件名加上进程号。
- 查询在任务处理中继续等待，间隔从 2 秒起翻倍，单次最长 60 秒；未完成不再当成空结果。
- 显式给出的非法筛选直接失败，不再改成默认值后继续请求。
- 搜索、作品、评论、热榜共用同一份 JSON 信封。时间固定为北京时间。
- 出参 schema 与实际 stdout 对齐，并补充搜索、评论里会返回的字段。

## 1.3.0
- 增加获取抖音博主互动数据的功能。
- 优化SKILL返回方式。
- 搜索、评论的返回数量上限为 10000；作品 `limit` 为 0-10000，0 表示只取博主信息。此前 1.1.0 搜索上限为 60，1.1.3 作品上限为 200。

## 1.2.2
- bug紧急修复。

## 1.2.1
- 技能细节打磨，优化AI对技能的识别及解析能力。
- 增强参数与命名处理。
- 技能描述、分类和标签进一步优化，适配更多抖音相关业务场景。
- 示例命令更聚焦实际检索和分析场景，便于快速上手。
- 增强环境变量说明与能力边界指引，提升使用与接入体验。

## 1.2.0
- 搜索功能优化，支持类型搜索（视频、图文等）。
- 各项功能细节优化。

## 1.1.5
- 新增抖音视频评论获取功能，支持抓取并分析指定作品的评论内容。
- 更新 schema，新增评论入参与出参 JSON Schema 规范，完善数据结构。
- SKILL.md 说明文档同步更新，增加评论分析与用法示例。

## 1.1.4
- 新增多份 JSON 模式文件，用于命令行结构化输入输出校验。
- 在 references/ 目录下添加文档：更新日志（changelog.md）、配置说明（options.md）。
- 优化 SKILL.md：补充模式文件引用，并完善令牌获取相关说明。
- 为技能元数据补充模式定义，提升兼容性与自检能力。

## 1.1.3
**新增：支持获取抖音作者（抖人）已发布作品，实现竞品账号内容批量抓取。**

- 新增 post-cli 指令，可根据抖音主页 URL 或 sec_uid 一键获取创作者所有公开作品，便于竞品监控和账号内容分析。
- 参数说明、使用范例及常见问题等文档内容同步更新，更清晰指引新功能使用方式。
- 指令参数支持短缩写，limit上限提升至200，提升批量数据抓取能力。
- 关键词搜索、热榜等原有功能保持兼容并优化参数配置，提升整体易用性。
- 调整并精简 Skill 文档，增加使用案例，强调 TOKEN 申请与日志留存说明。
- 示例与文档同步完善，能力标签更明确。

## 1.1.2
- 新增支持抖音热搜榜单查询（hot-cli.js），可独立调用。
- 关键词搜索与热榜查询分别独立为入口（search-cli.js/hot-cli.js）。
- 项目结构优化，API与工具模块化拆分，便于维护与扩展。
- 移除旧 scripts/lib 目录，迁移为 src/api、src/utils、src/validate 目录。
- 更新文档与示例，增强上手指引与使用场景说明。

## 1.1.1
- 更新 JSON 响应中的输出字段，明确标记更多字段，提高下游解析的一致性。
- 无功能或界面变更;文档现在准确反映了输出模式中始终存在的字段。

## 1.1.0
**重大升级：结构化输出、多参数排序与筛选能力增强**

- 增加多维度排序（综合/最多点赞/最新发布）和发布时间筛选（1天/7天/半年），结果更精准。
- 支持自定义返回数量（1~60条）。
- 完全结构化 JSON 输出，字段覆盖互动数据、标签等，适配 OpenClaw 生态。
- 内置参数合法性校验：关键词长度为 2-50 个字符，不能是链接，不能包含 < > " ' &。
- 增强任务轮询&超时重试机制，提升检索成功率和稳定性。
- 技能文档全面更新，提供详细参数表、示例与应用场景说明。

## 1.0.2
- 在SKILL.md中添加了openclaw元数据、使用帮助、许可证、标签和示例，以实现更好的集成与文档化。
- 移除了两个本地文件（.env 和 scripts/last-search.json），以优化代码结构并提升安全性。
- 文档现已更加简洁且以用户为中心，重点在于提供清晰的使用说明和数据字段解释。
- 突出技能特性、合规要点及技术流程。

## 1.0.1
- 更新技能描述，强调支持多维度抖音公开内容检索（视频、图文、用户等）
- 扩展文档，新增适用/不适用场景说明
- 新增环境和token配置的详细步骤与平台限制说明
- 明确数据字段及样例，补充表格形式字段解释
- 强调合规、风控及临时链接有效期注意事项

## 1.0.0
- 提供抖音通用搜索接口，支持视频、图文、用户及社交数据搜索。
- 返回详细信息，包括内容描述、作者、发布时间、点赞数、评论数、分享数、封面图片及视频链接。
- 需要Node.js和有效的GUAIKEI_API_TOKEN环境变量才能运行。
- 输出包含可直接复制的URL，并附有示例响应格式说明。
