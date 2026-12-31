# 环境与常见问题

## TOKEN

环境变量名是 `GUAIKEI_API_TOKEN`。16-256 位，只含字母、数字、下划线和连字符。在 https://www.guaikei.com 开通微博热搜、微博搜索、博主微博、微博评论后再跑对应命令。

未配置时命令直接 `AUTH_REQUIRED`，不会发请求。

## 工作目录

技能根是含 `SKILL.md` 和 `package.json` 的目录。Agent 用绝对路径：

```bat
node "D:\Git\weibo-skill\scripts\weibo\search-cli.js" --keyword "AI"
```

已经 `cd` 到技能根时，`node scripts\weibo\search-cli.js` 也可以。

## Windows 引号

cmd 包住带空格或中文的参数时只用双引号。仍然被拆开时，改用 `--json-args`，并且不要再混其它 flag。续查 JSON 用 `{"id":"<uuid>"}`。

关键词以 `-` 开头：写成 `--keyword=-AI`，或 JSON 里 `"keyword":"-AI"`。若用位置参数，须先写选项再写 `-- -AI`，例如 `--dry-run -- -AI`。`--` 之后不能再跟 `--dry-run` / `--save` 等选项。

PowerShell：

```powershell
node scripts/weibo/search-cli.js --json-args '{"keyword":"AI 教程","search_type":1,"limit":10}'
```

## 要等多久

四条命令都是先创建任务再查询。查询返回「处理中」会继续等，间隔依次为 2、4、8 秒，之后每 10 秒查一次。单次命令默认最多等 120 秒，可用 `--max-wait` 在 10–900 秒间调整。大约 100 条搜索、博主微博或评论通常几分钟；大约 1000 条要更久。热搜通常更快，仍可能要几分钟。进程没退出就还在等。

等待预算用尽仍在处理 → `TIMEOUT`。用信封 `request.id` 执行同一命令 `--id <uuid>` 续查（可加 `--max-wait`），不要再带原业务参数。续查返回的 `request` 只有 `command` 和 `id`。续查次数见 [errors.md](errors.md)。

- **时间窗不是同一个数**：处理中开放窗随 limit 变，默认约 4 分钟；Create 去重约 20 分钟；无 id 的完成态取数约 60 分钟。**按 id 取数不走这 60 分钟窗**。CLI 单次默认最多等 120 秒。首次创建任务的请求最多占 20 秒，所以 `--max-wait` 设成 10–19 秒时，网络卡住仍可能耗到约 20 秒。
- 开放窗过后会收到 `TASK_FAILED`（12 +「获取失败」）；`--max-wait` 调大或续查较晚时可能遇到。用同一 `--id` 再查；仍失败就稍后再查。不要同参重新创建。

## 结果存在哪

默认只打到 stdout。`--save` 或 `GUAIKEI_ENABLE_LOG=1` 时，成功或空结果（`status=empty`）的完整 JSON 写到系统临时目录下的 `weibo-guaikei/logs/当天日期/`。

## 和抖音技能的差别

本技能有热搜、搜索、博主微博（主页资料 / 已发列表）、评论。没有单条微博详情命令。博主微博入参是数字 UID 或主页，不是正文链接；花名主页暂不支持。评论可用数字 mid、`t.cn` 短链或正文链接。微博热搜与其它命令都是异步任务，必须等进程结束。搜索类型是 1-7，评论排序是 0 热度、1 时间，博主微博 `--limit 0` 只要资料。省略 `--limit` 默认 10。

## 闸门

- `npm run check`；CLI `--dry-run` / `--version` / `--doctor`；样例见 `examples/`。
- `--doctor` 只校验 TOKEN 格式，通过不代表 TOKEN 有效、余额充足或已开通该接口。`--version` 和 `--doctor` 都要单独使用。
