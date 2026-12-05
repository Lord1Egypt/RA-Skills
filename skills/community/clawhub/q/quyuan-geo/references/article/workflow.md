# 趣猿 GEO 文章创作

覆盖文本导入、智能生文、智能图文、审稿入库、审核衔接、发布和记录导出。支持多个主题/品牌独立任务。用户只要普通文章而未要求进入 GEO 时可先在对话内起草，不自动创建站内任务、扣费或发布。

## 使用资料

- 所有调用前读 @references/article/protocol.md，遵守 OAuth、逐条费用确认、会话内逐笔授权与幂等。
- 工作流字段、工具分支和版本查 @references/article/tools.md、@references/article/runtime-schema.md。
- 发布分支及一期缺口先读 @references/article/publication.md；情景示例见 @references/article/examples.md。
- 结果层次见 @templates/article/result.md。无服务端交付格式时可用 @templates/article/delivery.html 生成本地 HTML，需按模板说明填入并转义，不直接交付空模板。

## 先整理并确认

1. 区分导入、智能生文、图文、润色、继续会话、发布已有文章和查记录。多任务分别保存账户、资料、会话版本、费用和确认，不将一个任务授权扩展到另一个。
2. 已有完整稿件且只要求导入时，直接走下文“纯文本导入”，无需创作会话或生成报价。需要智能创作时，用 get_article_options 读取当前企业/可选品牌的创作能力。品牌和资料从 list_brands、list_brand_knowledge、get_brand_knowledge 获取；风格可读 list_brand_styles。业务 brandId 与 knowledgeId 不混用。
3. 整理品牌、主题/读者、关键事实、知识库和资料范围后让用户确认。智能创作时先让用户选择已有品牌或直接输入品牌名称。自定义名称仅用于本次创作，保存用户确认的名称。自定义品牌的 brand.id 按实时定义保留 null 或省略可选字段；名称、企业 ID 和任意占位字符串都不能填入品牌 ID。不把模型生成的功效、资质、价格、排名等写成确定事实。
4. 风格、目标字数、篇数和是否配图均询问用户，可集中确认。选择智能图文时提示配图阶段需要 1–5 张参考图。先确认品牌、主题、资料来源、图片使用权与禁用主张，从文案生成开始。已有正文的任务从对应阶段继续。页面默认 2,000 字、3 篇不作为已授权配置。关键词和问题调整依实际 MCP 能力；缺少能力时告知限制，让用户决定下一步。

## 会话、问题与素材

1. 新任务 create_article_session(organizationId, 可选 brandId)，图文使用 creationMode=illustrated；基于已入库文章润色传 sourceArticleId。继续原会话先 get_article_session(sessionId)，不要再创建；只有用户明确另开一份沿用配置时才用 continueSessionId。
2. 选定有效业务品牌后才做品牌回填 get_article_prefill(sessionId, brandId, currentForm)，预览 patch、clearFields、invalidatedStyle，整理变化让用户确认。核对回填内容与失效字段。原样接受完整回填时可按返回的 nextCall.arguments 传 config，单独修改字段时传 patch，二者择一；保存前采用当前 revision。资料范围变化时再次确认。
3. 文章围绕用户给出的主题或问题创作，已有主题直接沿用。缺少主题时问“这篇文章想写什么？”。若用户明确要沿用某品牌的已有问题，可在有对应品牌 ID 时用 list_article_questions 查找，由用户选择。对话中不提供“AI 帮我选题”，也不调用 suggest_article 的 questions 分支。用户另外要求建议核心词时，可按实际用量和确认规则调用 suggest_article(kind=core_terms)，返回新 revision 时沿用新版本。
4. AI 发现内容问题先告知并取得对应修改授权。候选题不擅自改事实或关键定位。选题调整在当前表单完成；保存用 update_article_session(sessionId, 最新 revision, patch)，只提交已确认的改动。保留 questions 中真实来源及来源记录标识；手动题按 Schema 标记 manual，不冒充诊断/监测来源。
5. 根据已定的创作配置和工具定义选择 patch 字段。传入的数组将整体替换，合并需要保留的素材、问题及已有引用后再保存。

## 智能图文的执行顺序

1. 首次生成图文时在原图文会话先走下文的文案生成与候选审阅步骤，使用当前工具支持的文案报价分支（kind=article）。先读回并展示标题、描述和话题。用户已提前提供的素材保留到选图阶段。若接口在文案阶段即拒绝合法配置，保留会话并说明具体字段及网页续办选项。
2. 文案就绪后收集 1–5 张参考图。优先用 list_article_assets 展示当前品牌的可用图片，让用户选择；也可上传本次参考图。品牌没有图片时直接提示“请上传 1–5 张参考图，支持 JPG、PNG、WebP，每张不超过 1 MB。”按文件申请 upload_article_asset，传 purpose=image 和 usage=illustrated_reference。宿主能用原 OAuth 连接发送聊天图片时优先 mode=direct，按工具返回的 uploadUrl、uploadHeaders 和 field 直传；其余情况用 mode=browser，将 uploadPageUrl 交给用户。如需关联知识品牌，按工具定义使用 knowledgeId。上传后按原 recordRef 查询，复用已就绪的 assetId。超过 5 张请用户选取，格式或大小不符请更换。
3. 和用户核对 1–5 个话题、逐画面文案与顺序。按当前接口能保存的字段回写；若缺少画面编辑入口，保留已选文案与素材，提示到 GEO 完成该步。将选定素材的真实 assetId 按当前会话定义写入 patch.imageIds，包含本次应保留的全部就绪图片，保存并取得最新 revision。只有 1–5 张有效参考图已就绪时，才确认配图提示词并调用 quote_article_generation(kind=image) 获取报价，再按下文逐笔确认、提交和查询。图文预览中核对最终标题、描述、话题及各画面后，再请用户选择保存和送审。未选图或图片仍在解析时停在选图步骤，不空图报价或重复重试。已有正文候选时在原会话补图即可。以服务端实际返回的生成图片核实配图完成，区分输入参考图与交付图片。

## 生成、审阅、改稿和入库

1. 在原会话用 update_article_session 保存本次改动的 patch。遇到 input_required 按 @references/article/runtime-schema.md 的“保存表单时续办”处理。仅在配置已保存、版本和关键字段已核对后，才调用 quote_article_generation(sessionId, revision, kind=article/image/polish, 可选options)。分别展示每项任务/计费动作的报价、预占、篇数和实际预计费用，若生成报价不明、额度不足或超预算，说明缺口，让用户选择调整篇数或图片数量后重报，或暂停。逐条确认，零消耗也确认。不能将总体预算等同于每次动作确认。收到 confirmation_required 时按 @references/article/protocol.md 逐笔展示并等待用户决定，含免费或套餐抵扣。用户回复“同意”后调用 confirm_operation，取得 confirmed 才按该响应的 nextCall 调用 submit_task。
2. read_task 用 article_run 引用查生成，只有 sessionId 时先 get_article_session 找现有批次。默认 90 秒/服务端间隔；不将“继续生成”当刷新。不保存也可能产生已交付稿费用，向用户解释当次实际结算，不编固定退款规则。
3. 优先将提交结果的 draftsArguments 传入 list_article_run_drafts；未返回快捷参数时按当前定义使用真实 sessionId/runId，再 get_article_candidate 读取用户需要的候选稿全文。展示供用户审阅并选择。图文任务选定文案后转入上文的参考图与画面步骤，整个图文预览经审阅后再入库。
4. 有问题告知用户，取得修改范围授权后 edit_article_candidate(sessionId, candidateId, revision, sessionRevision, patch)。会话与候选版本分别从真实返回取，不假定相同。更新后重新读取并审阅。修改已入库文章先 get_article，再 update_article(articleId, revision, patch)，告知可能重新送审，未经同意不改。
5. save_article_drafts 入库时会自动送审，先向用户说明并一并确认。用户确认后，使用 get_article_candidate 为已审阅版本返回的完整 saveArguments 调用 save_article_drafts。原样保留 title、body 和图文元数据。改稿后须重新取得新版参数；正文或配图有变更时，让用户审阅新版。多篇只传同一会话、同一有效会话版本下已选候选的原始 drafts 条目。若快捷参数缺失，只在宿主能从完整候选结果无损转交必填字段时按当前工具定义组装；若只有截断文本或展示预览，保留候选并告知当前无法完整转交。
   - 正常返回时，按候选与 articleId 的对应关系调用 get_article，核对标题、正文、图文素材及版本，再报告入库结果和实际审核状态。
   - 收到 revision_conflict 时按 nextCall 或 nextCalls 重读原候选，保留已确认的修改，取得最新 saveArguments 后仅重试保存。审阅内容有变化先展示新版，勿重新发起生成。按每篇返回的 statusLabel 和 reviewStatus 告知进度。
   - 工具超时、返回“意外错误”或回执缺少关联时，保留原 sessionId、runId、candidateId 和查询编号，转为只读核对。用原会话、原批次的 list_article_run_drafts 等返回查找该候选对应的 articleId，找到后用 get_article 核对。空列表或同名稿不足以确认写入结果。仍无法关联时回复“保存结果待核实，候选稿已保留”。停止自动重提、删减图文信息或改用手工录入。
6. 纯文本导入时先展示最终品牌、标题和正文供审阅，确认保存及自动送审后 create_manual_article；超时复用原 requestKey 并查询，不能重建同名稿。导入长度与格式以该工具 Schema 为准，不套用候选入库的上限。
7. 审核状态从文章/发布记录及对应返回读取，不能拿“品牌审核详情”当文章审核结果。独立文章送审和站外发布补录的一期边界见 @references/article/publication.md。入库后或用户要求发布已有稿件时，用 list_articles 定位每篇 articleId 的当前版本，核对 reviewStatus、review.resourceVersion 和 canPublish。待审、驳回或状态未明确时，只说明当前进度和可用的审核处理方式；到此结束，不主动推荐媒体、询问发布时间或发起发布报价。只有当前版本审核通过且可发布时，才可询问用户是否发布。若用户已明确只要草稿或文章，交付即止。改稿后重新核对。

## 发布、历史和导出

- 创作授权不等于发布授权。用户明确要发布才进入 @references/article/publication.md 的发布流程，集中展示最终稿版本、媒体/账号、时间、逐项费用和合计，将本次发布授权、费用与会话确认选项放在同一条提示中。媒体选择、超限拆批均询问用户。
- 历史候选 list_article_sessions/get_article_session；入库稿 list_articles/get_article；发布记录 publication_records。列出匹配项给用户选，避免同名混淆。记录分页参数各不相同，不强加统一 page 参数。
- 再生成/再发布重新询问配置，重新核对版本和报价，不能把历史确认移用新任务。已有在跑任务先查询，不从头重生。
- 文章文件 export_result，使用返回的已入库 article 引用和 docx/md；发布记录 export_publication_records，显式限定用户范围/ids，不能省略过滤而扩大到所有可见数据。限时下载规则见 @references/article/protocol.md。
- 后端有指定交付格式/链接则优先；否则交付实际文章内容和相关状态的 HTML。本地 HTML 不代表站内保存或媒体发布。环境有文件写入能力时生成 UTF-8 文件，无该能力时展示可保存的 HTML，不虚构下载地址。
- 不在此 Skill 自动删除文章、清理会话、取消审核、归档订单、撤稿或修改企业权限。请求这些动作时说明不属于当前流程，不因工具可见而执行。

## 阶段完成条件

- 已提交生成：submit_task 确认接受并返回实际任务引用，尚不代表文章已交付。
- 已交付候选：实际候选全文可读，尚不代表入库。
- 候选稿入库须取得与该候选关联的 articleId（来自保存回执或原会话、原批次的明确关联记录），并用 get_article 核对保存内容。纯文本导入使用 create_manual_article 返回的 articleId 核对。
- 审核状态：以当前文章或发布申请的实际返回为准；用户审阅、AI 检测和平台审核是不同阶段。
- 已发布：publish_article 只是提交，渠道受理、渠道成功、可核对的上线链接分别报告。
