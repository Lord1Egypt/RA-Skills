# 趣猿 GEO 实时搜索

对一个或多个原问题执行单次搜索，读取各平台回答和引用；可选观察目标品牌，也可选择历史结果。不要将单次快照当作长期品牌/商品诊断或持续监测。

## 使用资料

- 调用前读取 @references/search/protocol.md，处理 OAuth、GEO 确认、幂等、90 秒默认轮询和错误。
- 参数查 @references/search/tools.md；嵌套 scope、targets、focusBrand 及分支校验查 @references/search/runtime-schema.md。
- 分支示例见 @references/search/examples.md；结果组织见 @templates/search/result.md。

## 新搜索

1. 整理一个或多个原问题，保留时间、地域、品类和人群限定，只清理明显空白。明确要搜品牌名时可以品牌名作为问题；意图不明才追问。每个问题一个独立报价/提交任务，不拼接多个问题。
2. 确定授权企业与可选品牌工作区。通用搜索可在 scope 中省略 brandId。
3. 调用 get_search_capabilities(scope)。用户未指定时默认采用豆包、元宝、千问、DeepSeek 的网页快速模式；“所有平台”只展开当前支持的全部平台的网页快速模式。用户明确指定终端/深度思考时保留；未指定终端用网页，未指定模式用快速。
4. 展示 capabilities 中 options[].label，选中的 option.target 原样放入 quote_search.targets，保留 targetRef；普通选项只有平台和终端也可报价，不强加旧版字段。默认四平台为 doubao、yuanbao、qwen、deepseek，网页快速模式从真实选项匹配；按运行时定义调整 repetitions 和思考模式，保留用户指定及历史回填次数，不擅自增加终端或模式。目标引用过期时刷新能力并重新选择。
5. 确认至少一项可执行组合。不支持的默认项、指定项或模式逐项说明，让用户选择，不静默降级。问题长度、目标数量和 repetitions 上限核对运行时 Schema 与能力返回；不得静默截断、少跑或自动拆付费批次。不额外设置用户问题数量上限；每条请求仍须满足真实接口限制。
6. 确定搜索组合后，核对可选的关注品牌和输出要求。关注品牌为自由文本 focusBrand.name，别名仅传用户确认的 aliases；未指定时省略 focusBrand。按问题回读原问法、采样组合、关注品牌及输出方式，已明确的选项直接沿用。对当前问题调用 quote_search(scope, question, targets, 可选 focusBrand/retryOfSearchId)。展示范围、采样数、当次积分与免费抵扣。余额不足、超预算或无法确定支出时暂停当前问题，说明已知差额或缺少的信息。用户选择缩小范围、补充额度或改期后，执行前重新报价。收到 confirmation_required 时按 @references/search/protocol.md 逐笔展示并等待用户决定，含免费或套餐抵扣。用户回复“同意”后调用 confirm_operation，取得 confirmed 才按该响应的 nextCall 调用 submit_task。
7. 只有提交返回接受状态才说“已提交”。保存 recordRef 和幂等参数，按通用规则用 read_task 跟踪。不要因超时重新创建任务。
8. 在结果里分别列出服务端返回的预占、实耗和释放额度，尚未结算时保留该状态。显式读取结果章节或实际返回结果。需要回答全文、引用或核对品牌时，用 read_evidence(recordRef, view=sample, itemId=read_task返回的样本ID)。部分成功分别展示，模型拒答、空回答、平台失败和品牌未提及是不同情况。

## 历史、复查和补失败

- “看上次”：list_searches 按 scope、query、from/to、status/platform 查询，用返回 nextCursor 翻页，列出问题、时间、平台及状态供用户选，再 read_task。不得自动挑最新记录，不创建新搜索。
- “最近问过什么”：list_recent_search_questions，需要已验证品牌/工作区标识，答复候选后结束；不要因此搜索。
- “上次用了什么配置”：get_search_prefill(searchId) 读取 question、focusBrand、targets/repetitions，回答配置后结束。
- “再查一次”：选定历史后 get_search_prefill，沿用返回的 scope、question、focusBrand、targets（包括 targetRef 和 repetitions）与 retryOfSearchId，展示原配置和本次变化，再 quote_search。重做时沿用 get_search_prefill 实际返回的 retryOfSearchId，不直接改写旧记录。
- “只补失败”：get_search_prefill(searchId, failedOnly=true)，targets 为空则说明无待补样本并结束；有目标时保留返回次数和原关联标识，报价确认后新提交。不要把重做和恢复现有同步混用。
- 仅在用户要求恢复已有活跃搜索且服务端允许时 resume_search_sync(searchId)，不把它当作重新搜索或刷新历史的常规步骤。
- prepare_result_data 仅在当前结果/nextCall 要求准备 summary/extract_brands 时执行，不为凑齐指标默认触发分析。

## 结论与导出

按问题分别展示平台×终端×模式、采样/完成情况、时间、回答要点、原文及引用。目标品牌结果仅按已返回口径展示；不自行根据回答顺序生成排名、情感比例或总体提及率。品牌分析和原文冲突并列说明，不改写算法结果。

明确空引用列表才写“无引用”；未返回字段写“接口未返回引用链接”。前后对比列时间及配置差异，仅同问法同平台终端模式可直接逐项比较。

用户要导出时调用 export_result(recordRef, format=json)，异步导出按返回引用续查。就绪后向用户提供服务端返回的限时下载链接和有效期。

本 Skill 不删除搜索、清除近期问题、修改品牌、购买积分或自动设置监测。能力缺失时停在对应步骤，说明原因和用户可选下一步。

## 调用链速览

新搜索：get_search_capabilities → quote_search → 会话内 confirm_operation 确认 → confirmed 响应的 nextCall 所指定的 submit_task → read_task → read_evidence。历史查看：list_searches → 用户选定 → read_task；不因查看结果重新报价。
