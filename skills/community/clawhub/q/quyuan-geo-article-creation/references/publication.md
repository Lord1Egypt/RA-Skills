# 发布、审核与一期边界

## 一期实际能力

create_manual_article 和 update_article 沿用网页的检查与送审，save_article_drafts 保存后自动送审。按 SKILL.md 审核拟保存版本的内容安全，告知用户保存及可能送审的影响，二次确认后执行并回读真实状态。送审与发布审核的状态另行记录。

list_content_reviews(kind=brand)、get_content_review 的说明是品牌资料审核，不能据此声称查询或提交了文章审核。文章审核从 list_articles 的 reviewStatus、get_article 返回和 publication_records 的状态，以及 quote_article_publication 的审核要求获取；缺少独立动作时请用户去 GEO 实际文章页面处理，不伪造 URL 或工具。

一期目录未提供“站外发布记录补录”工具。create_manual_article 是将正文导入文章库，不是保存一条站外发布 URL。用户要补录时可整理待录信息，提示在 GEO 网页完成；不能用导入工具代替，不能宣称已补录。导出可以使用 export_publication_records。

查历史记录且接口不可用时，先按[人工核对](manual-check.md)读取已有的导出、截图或回执，逐篇标注证据日期；仅凭历史材料不触发发布。

## 当前稿件的发布条件

拟发布的内容先按 SKILL.md 核查内容安全，再用 list_articles 核对文章 ID、当前版本、reviewStatus 和 canPublish。review.resourceVersion 如有返回，应与当前稿件版本一致。仅在平台审核通过且可发布时进入选媒、报价。get_article 只返回 draft 或 AI 检查通过时，用 list_articles 补查平台审核。批量任务逐篇核对，混合状态分别报告，用户决定是否继续发布符合条件的稿件。

## 选渠道与账号

1. 用户询问有哪些发布渠道时先 get_publication_options(organizationId, channel=overview)，按返回 label 展示可见渠道、可用状态和授权要求。若第三方渠道只有编号，分别用各自返回的 catalogFilters 查询 channel=media 的目录首页，按“渠道名 · 媒体名（目录积分）”展示实际选项（items[].media.name、items[].price.points）。目录较长时列举代表项并提示可翻页。空目录或查询失败按该渠道单独说明。供应商名称沿用实际返回值。用户单独咨询渠道时答完即止。用户选定后用 get_article 核对最新版本，完成内容安全审核后展示待发布稿及图片。
2. 选择第三方媒体后用 channel=media，沿用总览所选渠道的 catalogFilters，可追加搜索和分页条件；逐页选择实际可用媒体并展示目录积分。channelCode 使用所选目录返回值，不硬编码渠道名称映射。目录价不能代替正式报价。不要把生文风格 platform 当媒体渠道。案例、媒体要求只展示实际返回信息；目录不返回相关字段时不能承诺合规或高收录。
3. 选择自有媒体时先说明账号授权要求；channel=wechat/douyin 查询时必须带真实 articleId，取得本人已授权账号与可用素材。无账号时引导用户在 GEO 账号授权流程完成，不索取凭证，不代选他人账号。选择用户授权的具体账号，批量账号按该渠道实际 Schema 分别构造任务。
4. 用户已选立即发布时沿用该选择；用户要求定时时才核对日期、时刻和时区。定时字段、类型、秒/毫秒单位及各渠道定时窗口均需核对当前 Schema；以实时说明/返回为准。未能核实单位和可执行窗口时不得猜测提交。公众号/抖音仅在当前工具明确支持时使用定时字段，不默认承诺定时。

## 报价参数

quote_article_publication 的 channel 与 payload 必须匹配：

- media：将 get_article 返回的 publicationArticle 放入 payload.articles，保留其完整字段，不用候选稿或自行构造的版本替代。mediaIds 填所选媒体真实 ID，channelCode 沿用所选目录返回值；其他字段及数量上限按当前 Schema 校验。用户要求超限时展示拆批方案取得确认，不暗拆下单。
- wechat：payload 包含 articleId、version、accountId、coverAssetId、title；可选 author、digest、contentSourceUrl、republishOf。封面来自真实可用素材。标题等字段受 Schema 限制，用户同意后再调整，不静默截断。
- douyin：payload 包含 articleId、version、accountId、text、imageAssetIds。按可用能力和图片权限核对，不自动生成或上传未经用户确认素材。

发布报价超预算、余额不足或费用未明时暂停下单，列明差额或原因。用户调整媒体、批次或排期后重新报价。展示逐订单或逐账号配置、实际报价、预占/扣减与预计时间，每次只展示一笔订单的授权范围和费用。按[会话确认规则](protocol.md)收取同意，调用 confirm_operation 后从 confirmed 响应取得 publish_article 的实参。已有订单先查原记录，避免重复发布。

## 审核与续发

报价可能返回审核要求、限制或先进入审核的发布申请。按服务端允许的分支执行，按真实状态报告。对外发布必须经过服务端发布审核。原记录审核通过、当前内容完成安全审核且用户要求续发时，用 resume_publication(phase=preview, recordId) 读取本笔摘要，展示原记录、渠道及费用。取得可见二次确认后按[会话确认规则](protocol.md)完成实际确认分支，并执行返回的 nextCall。

用 publication_records 查询真实订单和状态，优先采用服务端指定的轮询间隔，无指示时相隔 90 秒。用户要主动同步某笔进行中记录且工具可用时，先展示订单及同步会更新其状态的影响，取得可见二次确认后调用 refresh_publication_status(recordId)，再回读原订单。定时到点时查询实际状态。部分成功逐项报告，预占、最终结算和上线链接以真实记录为准。

发布采用提交时稿件快照，后改草稿不代表旧订单内容改变；读历史时区分当前稿和已提交版本。渠道仅受理时报告“已受理”。渠道返回成功但缺少链接时报告“渠道返回成功，尚未返回可核对的上线链接”。服务端确认成功且返回实际发布链接时，逐项附上该链接。
