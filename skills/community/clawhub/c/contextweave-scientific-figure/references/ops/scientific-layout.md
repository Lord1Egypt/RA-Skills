# 科研构图 v1 与原生导出

新建科研图时传 `--scientific_template SF-xx`。客户端与服务端共用 [14 卡版本化路由表](../routing-v1.json)。卡片的语义选择见[科研图型目录](../templates/catalog.json)。

## 入口与构图

| 请求 | 入口 |
| --- | --- |
| SF-08 实验时间轴、SF-11 多组学、SF-14 计算框架 | `/run`，默认关闭插画。显式锁定物理构图会被拒绝 |
| SF-10 标书技术路线 | `/run`，传 `--enable_illustrations false` |
| SF-10 有物理主体的图文摘要，其余物理图型 | 服务声明 v1 时提交 `POST /scientific/hybrid-plate` |
| 关闭插画或关闭物理构图 | `/run`，传 `--enable_illustrations false` 或 `--physical_composition false` |

`--physical_composition auto` 或省略时使用卡片默认构图。换成 `true` 同样使用该默认位，并要求服务支持专用入口。传明确构图 ID 时，它必须出现在该卡 `allowed_compositions` 中。双翼、镜像和其它实验构图按该卡白名单显式指定。

v1 的 11 张物理卡统一默认 `left_subject_right_flow`。宽中腰、顶部通幅和双试片保留各自卡片的显式入口。

~~~powershell
node scripts/generate_contextweave.cjs --input_file request.md --scientific_template SF-06 --physical_composition open_bands_mid_wide --max_backdrop_generations 1 --skill-version 1.8.1 --output_dir out
~~~

CLI 先读取 `GET /capabilities` 的 `co_design.scientific_hybrid_plate`。旧服务收到自动请求时发出 warning 并走 `/run`，显式构图或 `true` 会返回 `SCIENTIFIC_HYBRID_PLATE_UNSUPPORTED`。结构化 authoring、swimlane、编辑既有会话和带源码的请求沿用各自入口。锁定构图用于新建单图的文字请求。

专用入口接受 50–5000 字的请求、卡号、构图 ID、可选 `--style_ink`、底图生成次数与 split-column 许可。底图预算默认 1，允许 1 或 2。`--allow_split_column_fallback false` 可关闭兜底。`--include_source false` 可以省去 CW 交付。普通 `/run` 的画幅、配色与联合编辑参数沿用现有契约。

## 交付和会话导出

回执的 `scientific_hybrid_plate` 记录请求和实际构图、硬门禁、软惩罚、兜底及底图生成次数。正式图使用 `accepted / final`。带警告图和 split-column 使用 `draft`。专用入口预留 2 次额度，失败和草稿按回执规则退还。

`generate_contextweave.cjs` 自动保存 HTML、SVG 与可选 CW。需要原生文件时，使用同一 `session_id`。

~~~powershell
node scripts/export_session_asset.cjs --session_id <ID> --format pptx-native --skill-version 1.8.1 --output_dir out
node scripts/export_session_asset.cjs --session_id <ID> --format vsdx-native --skill-version 1.8.1 --output_dir out
~~~

科研会话直接返回同一轮通过校验的 SVG、原生 PPTX 和原生 VSDX。普通会话仍按服务能力协商 PPTX 连接器模式。若服务声明 `pptx_native_connector_modes`，可用 `--pptx_connector_mode editable` 或 `fidelity`。
