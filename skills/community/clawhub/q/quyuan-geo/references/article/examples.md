# 文章创作分支验收示例

这些是流程示例，不含虚构文章交付或支付回执。

| 用户/返回 | 正确处理 |
|---|---|
| “帮我写文章”未提 GEO | 不自动站内生成或发布，可先普通写作 |
| 宝马 M4 的图文文案已就绪，品牌图库为空 | 提供本次参考图上传入口，提示上传 1–5 张 JPG、PNG 或 WebP，每张不超过 1 MB；取得可用图片并保存选择后才报配图费用 |
| 新图文尚无参考图 | 先在图文会话生成并审阅文案。配图阶段补选参考图，完整预览后再确认保存。 |
| 已选品牌图片，询问是否必须再上传 | 已有 1–5 张可用参考图即可继续；按用户选择使用，无需重复上传 |
| 多品牌多主题 | 整理资料、风格、字数、篇数和配图需求，用户确认；每任务单独报价 |
| get_article_prefill 返回 clearFields | 合并 patch 后清理失效字段，确认后传 patch，原样接受完整回填时可传 config |
| 用户要创作但未提供主题 | 请用户输入想写的主题；已有主题直接沿用，不展示 AI 选题选项 |
| 用户要求建议核心词，suggest_article(kind=core_terms) 返回新 revision | 后续保存/报价用新版本，不用旧 revision |
| 文案有事实问题 | 告知并获得修改范围授权后改稿 |
| 生成批次完成 | 找候选并展示审阅，不说已入库/已发布 |
| 用户选第二篇入库 | 转交第二篇已审阅版本的 saveArguments，保留正文与图文元数据，按返回的 articleId 核对 |
| 要提交文章审核 | 不调用品牌审核工具冒充；以实际保存/发布返回及网页文章流程处理 |
| 要补录站外链接 | 目录无对应工具；整理数据提示网页完成，不调用 create_manual_article 冒充补录 |
| 要发公众号 | 先确认该稿当前版本审核通过且 canPublish=true，再 get_publication_options(channel=wechat)，核对封面/账号/版本，quote_article_publication 后 会话内 confirm_operation 确认，再 publish_article |
| 要定时但单位不明确 | 询问/核实单位与能力，不猜 scheduledTime 秒或毫秒 |
| 需要 HTML 交付 | 只装入实际文章和状态并转义；本地 HTML 不代表 GEO 保存或发布 |
| “有哪些发布渠道？” | overview 取渠道；编号渠道用各自 catalogFilters 查目录并展示真实媒体名称与目录积分，只咨询时到此结束 |
| 选第三方媒体 | 沿用 catalogFilters 查目录；以 publicationArticle、媒体 ID、目录 channelCode 报价 |
| 返回 draftsArguments/saveArguments | 查询候选使用原批次参数。保存时无损转交已审阅候选的原始参数。 |
| 图文保存报意外错误，文章库出现同名稿 | 按原会话和批次核对候选与入库记录的关联；仍不明确时告知结果待核实，保留图文候选。 |
