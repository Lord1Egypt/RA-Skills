# 网页数据获取与导出

## API 分页与全量核对

优先生成 `scaffold_export.py 目标目录 --mode api`。配置文件用 `list.url`、`list.params`、`list.rows_key`、`list.total_key`、`fields.id`。只读设计任务可静态核对模板参数，勿执行脚手架。以下能力适用于 2.9.0 正式版生成的 API 项目。HTML 和浏览器项目的默认上限为 50 页。

| 需要 | 命令或配置 | 注意 |
|---|---|---|
| offset 翻页 | `list.paging=offset`，`list.offset_key`，`list.limit_key` | 从 0 起，按实际返回行数推进 |
| page 翻页 | `list.paging=page`，`list.page_key`，`list.limit_key` | 从第 1 页起，每次加 1 |
| 分页控制 | `list.page_size`，`source.max_pages`，`source.delay` | API 新项目默认最多 10000 页、间隔 0.5 秒。CLI --max-pages、--delay 优先，其次是 list 下同名设置，最后取 source |
| 单次请求超时 | `source.timeout` | 以秒为单位，支持小数，必须为有限正数。新配置 30 秒，未配置时沿用 60 秒。检查登录、每一页和每次重试分别计时，整个导出可能更长 |
| 导出全部命中行 | 不传 --state 或 --full | 不更新 ID 状态，保留原始重复行 |
| 日常新增 | `--state` | 扫描指定范围，只写历史中没有的 ID。零新增时不生成工作簿 |
| 核对 | `--full` | 只读统计源端唯一数、已导数、待补数和仅历史数。禁止和 --check、--limit、本地筛选同用 |
| 核对并补漏 | `--full --state` | 仅写缺失 ID，可先加 --dry-run 试算。不会删除仅历史 ID |
| 输出位置 | `output.dir` 和 `output.file_template` | 相对目录以导出项目为基准，支持 ~。自动命名的增量批次遇同名会追加时间；显式 -o 优先，可能覆盖已有文件 |

`total` 必须是接口过滤后、去重前的总行数。已知总数时短页继续，达到总数立即结束。总数不可靠时将 `list.total_key` 设为 JSON null；普通模式以短页或空页结束，--full 需要取到空页，预留最后一次请求。整页重复、总数变化、提前空页或达到上限但无法确认结束时，程序报错并放弃本次写出。HTTP 401/403 先核对权限。不要自动扩大授权或关闭上限。

全量核对只比较本次接口可见的 ID 和现有状态。服务端时间过滤、权限、排序不稳定及并发更新都会影响覆盖范围。核对前移除不适用的服务端时间条件，优先使用稳定排序和一致快照。已导 ID 的字段更新、源端删除和历史文件丢失需另行处理。

## 五通道决策总纲（成本递增，能用低的绝不用高的）

获准实际取数后先运行 `python3 scripts/probe_site.py "$URL"`（加 `--with-browser`
可录 HAR 嗅探接口），它会直接给出通道推荐 + 选择器 + 分页方案 + 脚手架命令。

| 通道 | 路径 | 判据 | 对应脚本/骨架 |
|---|---|---|---|
| **C1** HTTP 直调 | requests 调 JSON 接口 | HAR 嗅到可重放接口，或 URL 直出 JSON | `web_client.py` + `--mode api` |
| **C2** HTML 解析 | requests 拉 HTML + lxml | 数据表已在原始 HTML（SSR），或存在数据岛 | `html_extract.py` + `--mode html` |
| **C3** 渲染 | headless 浏览器取 DOM | SPA 空壳 / 懒加载，无需交互 | `browser_fetch.py` + `--mode browser` |
| **C4** 交互 | 点击/输入/翻页/登录 | 数据要点几下才出来 | `scrape_browser.py` 改造 |
| **C5** CDP 接管 | `connect_over_cdp` 已登录浏览器 | SSO/二次验证/Cookie 短命 | `--channel cdp` |

## 附件与异步任务

先确认是否有用户获准的文件接口。下载前核对来源、保存位置和类型，较大的文件使用 web_client.stream_download。检查 HTTP 状态、响应头和实际内容，防止把登录页当成文件。若同一名称对应多份附件，使用稳定 ID 区分，核对成功后再更新状态。

同一站点也可能按任务异步生成报表。先核实提交参数与授权，再根据接口定义提交、轮询和下载。核实任务归属与文件来源，必要时记录已成功下载的条目以支持重试。下载地址切换到另一来源时需要独立授权，避免沿用原始会话的凭据。

## HTML 与动态网页

原始 HTML 已有表格时，使用 html 模式，配置 source.url、table_selector 和 id_column。出现跨行合并或多级表头时先检查样本。页面仅有脚本容器时确认是否需要渲染或交互。先等待明确的表格选择器，再核对 DOM 中的行数和分页状态。

## 登录和网络记录

遇到登录墙时让用户处理身份验证。新增访问来源需要用户批准。只有确需分析接口且得到授权时才录制 HAR。录制文件及导出数据应保留在受控的本地目录。离线报告中的 curl 仅作结构参考，核实方法、目标、参数及写入影响后才可使用。
