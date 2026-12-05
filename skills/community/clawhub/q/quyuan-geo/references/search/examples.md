# 实时搜索分支验收示例

这些是流程示例，不是实际搜索数据。

| 用户/返回 | 正确处理 |
|---|---|
| 两个问题，未指定平台 | 每题一份报价；核对四平台网页快速默认。免费抵扣也逐题确认，用 confirm_operation 办理 |
| “所有平台” | 仅当前支持平台的网页快速模式；不添加手机/深度思考 |
| 目标品牌为自由文本 | scope 表示授权工作区，focusBrand.name 表示观察对象；不能混用 |
| 用户说“我同意”但服务端仍未确认 | 针对当前待确认 operationId 调用 confirm_operation，收到 confirmed 后才按该响应续办 |
| 上次哪个平台几次 | get_search_prefill 后回复，不报价、不提交 |
| 补失败但 targets=[] | 说明无待补样本并结束，不扩大成全量搜索 |
| submit_task 超时 | 原 requestKey/quoteId 核对和幂等续办，不重建任务 |
| 返回 pollAfterSeconds | 遵循服务端，不固定覆盖成 90 秒 |
| 回答失败/引用字段缺失 | 区分失败和未返回，不写成品牌未提及/无引用 |
| 选项含 targetRef | 原样保留 target 放入 targets；引用过期刷新选项，不自行重建目标 |
| 历史平台为 geo | 按当前枚举和回填使用，不套用旧版 aionrouter 枚举 |
