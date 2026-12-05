# 趣猿 GEO 商品诊断

用具体商品和经用户确认的问题集创建采样诊断，区分商品卡、回答正文、品牌提及和同类商品。支持多个商品独立任务及历史查看；不等于用商品名直接做一次实时搜索。

## 使用资料

- 执行前读取 @references/product/protocol.md，遵循 会话内 confirm_operation 确认、幂等、轮询与对象权限规则。
- 参数速查 @references/product/tools.md；targets、questions、recordRef/filter 细节查 @references/product/runtime-schema.md。
- 典型分支见 @references/product/examples.md；全量报告排版见 @templates/product/result.md。

## 新建诊断

1. 新商品可直接发起首次诊断。将用户输入的商品名或型号作为 productName，无需商品档案、商品 ID 或历史诊断。不要为核验商品是否存在而查历史，也不要要求用户先创建商品或同名业务品牌。多个商品分别管理任务。仅在型号、品牌、系列或规格有歧义时请用户确认，不强行补不存在的 SKU 信息。商品名对应具体目标，不能把品牌自动等同于某款商品。
2. 先确定诊断归属，再准备问题或查询选项。productName 填用户指定的商品或型号，例如“宝马 M4”。brandId 标识本次任务归属的工作区；商品名称与工作区名称可以不同。
   - 先选定已授权企业。使用已选业务品牌时取该企业 list_brands 返回的 id；选择企业工作区时只用服务端明确提供给该诊断工具的工作区标识，或当前工具明确定义的企业级入参。
   - 对 get_product_diagnosis_options、suggest_product_diagnosis、quote_product_diagnosis 分别核对当前工具所接受的归属参数。每次传 brandId 前核对其来源：本企业已选业务品牌记录，或服务端明确标为该工具可用的工作区标识。只有企业 ID 时，仅在工具明确定义企业级参数时按原字段传入。取得工具接受的归属即可诊断新商品。缺少必填归属时先保留商品、问题和平台偏好，暂停依赖该值的调用。
   - 用户指定了归属品牌时，在本企业核对名称、别名及关联记录。同名时让用户按官网或业务线选择。找不到目标时，询问是否使用其他已授权工作区，或为该企业创建用户指定的业务品牌。只有用户明确同意创建，才按 @references/product/tools.md 的品牌流程执行并回查。新建分支须核对对应版本的品牌审核结果，待审保留草案，驳回展示原因让用户决定是否修订；审核状态无法取得时说明缺口。不因首次诊断就创建“宝马”等同名品牌。
   - 仅有企业 ID、连接未提供诊断归属入口时，说明“当前连接还缺少可用于本次诊断的工作区，已保留商品和问题，尚未报价或提交。”已经核实无可用入口时，等归属、授权或工具定义变化后再从此步续办。
   - 工具只返回“当前权限或套餐不支持此操作”时，说明失败的步骤及服务端原话。仅当响应明确指出具体权益时才解释原因；分别看商品诊断次数与品牌诊断额度，不用它们推断商品归属、充值要求或车型限制。
3. 用 get_product_diagnosis_options 读取当前归属的资格、可用平台/终端/模式、采样限制和价格。先了解可选范围，问题审阅后再确定最终采样组合。默认建议快速模式，但把当前可用组合展示给用户选择或调整，不固定套用网页旧名单。使用 options 返回的完整 targets 条目及当前 Schema，不照搬搜索目标字段，不重建或丢失服务端引用。实际账户组合以 options 为准。
4. 用 suggest_product_diagnosis(brandId, productName) 准备问题，完整保留 quoteArguments 中的原始商品输入、工作区和用量会话；按返回 nextCall 查询目标。已有明确问题可直接使用，无需为了推荐而重生问题。此建议工具可更新用量会话，不能保证免费；若运行时显示会产生费用或需确认，先按返回说明确认，不承诺无成本。识别品牌/品类仅有歧义或冲突时确认。
5. 展示推荐或用户提供的问题，询问是否需要修改。AI 只标记重复、无关、诱导或未经核实前提并建议，用户决定修改。问题是最终 questions 数组，无需臆造编辑工具；用户同意后调整待报价表单。重新推荐需要真实工具及对应费用确认。不含商品名的自然推荐问法和直接点名的问法分组解释，不能混为自然推荐覆盖。
6. 商品名长度、问题条数/长度、targets 与 repetitions 上限按运行时 Schema 和 options 核对。超限告知用户调整，不静默截断或拆成额外付费任务。问题/组合/采样数分别报告，以接口报价采样数为准，不直接用问题数乘平台数冒充样本量。
7. 每个商品以准备结果 quoteArguments 为基础，放入用户确认的问题及选中的 targets，按需调整 repetitions，再调用 quote_product_diagnosis。自备问题且未调用准备工具时按运行时定义构造参数，不伪造 usageSessionId。展示问题集、范围、权益、预计实际积分/金额和报价单位，余额不足、超出用户预算或费用不明确时暂停本项，说明差额或缺失信息，用户调整采样范围后重新报价。逐任务确认，零消耗也确认。收到 confirmation_required 时按 @references/product/protocol.md 逐笔展示并等待用户决定，含免费或套餐抵扣。用户回复“同意”后调用 confirm_operation，取得 confirmed 才按该响应的 nextCall 调用 submit_task。
8. 保存每项 recordRef、请求键及状态，read_task 默认 90 秒查询，服务端间隔优先。采样 N/M 完成后可能仍生成报告，终态完成且报告可读才说完成。分别记录服务端返回的预占、实际消耗和释放额度。失败采样不记为未推荐。

## 报告与证据

1. 对选定 product_report 引用，read_task 显式读 summary、platforms、questions、sources、insights、products 中实际支持的相关章节；filters 支持 currentProductOnly、query、source、platform、terminal。分别记录各章节/筛选范围，不能用全量卡片率代表目标商品。
2. 若返回要求准备商品明细，按指引用 prepare_result_data(kind=product_report, recordId=真实报告ID, operation=report)，跟踪准备引用后重新读原报告。不是每次读报告都强制重新准备。
3. 用 read_evidence(view=runs) 取采样索引，再用索引 ID 和原 recordRef 读 answer/sample/archive；sources 可读取引用。archive 仅用于服务端实际支持的设备样本。对返回的所有相关业务信息分层完整呈现，成功回答需核对正文时读取相应证据，不用抽查推断全量。
4. 商品卡为零、正文有商品时分别说明；“当前商品”筛选可能包含同品牌其他型号，按品牌、型号、规格及链接区分精确目标、同系列、同品牌和竞品。汇总、卡片品牌和正文品牌提及是不同口径。
5. 指标只采用后端明确口径的值，不自行用卡片次数除以对话数重算比例，不用卡片率代替正文覆盖率。不将原文中的功效、价格或产品属性当作已核实事实。
6. 报告锁定时展示可见范围和服务端实际处理入口，隐藏内容标注不可见；字段缺失、采样失败和明确未提及分别说明。商品对象或准备/报告识别冲突时并列列出并请用户核对。

用户要求所有相关信息时遍历实际提供的分页/索引。静态 read_task Schema 没有通用 page/cursor 字段，不自行添加；若服务端限制返回量且无分页入口，说明未取得部分，不宣称全量。

## 历史、重做和恢复

- 新建意图持续到用户明确改为查历史或复用报告。即使商品同名，也不要为了新建而读取旧报告、准备旧报告明细、查询实时搜索或品牌诊断配置来猜工作区。用户只补充新商品名时，沿用已核实的企业上下文，单独保存该商品草案。
- list_product_diagnoses(organizationId, 可选 brandId, offset) 列出商品、时间、配置、状态供用户选择，再 read_task，不自动选最新报告。
- 用户比较历史报告时，列出采样时间、目标 SKU、问题、平台、终端、模式和有效样本分母。仅对口径一致的结果作直接比较，其余差异单列说明。
- 用户重做时重新询问问题和平台，原报告可作为可审阅的配置参考，不虚构不存在的商品诊断 prefill 工具；重新读取 options，逐任务报价确认，不覆盖旧报告。
- 用户明确恢复失败诊断时 get_diagnosis_recovery(recordRef)，按允许动作使用 quote_diagnosis_recovery；准备资料未齐按返回指引准备，再报价确认。重做新任务和恢复旧任务不可混淆。
- 要文件时 export_result(recordRef, format=csv)，遵守通用限时下载规则。

结果按商品分别展示：已确认对象、问题集、平台终端模式、采样成功/失败/处理中、时间与费用、汇总与章节、目标卡片和正文证据、同类商品、建议及限制。建议注明是报告建议，不承诺提升推荐率。本 Skill 不删除报告、修改商品档案或发布内容。

## 调用链速览

确定商品和归属（按需走品牌创建与审核） → get_product_diagnosis_options → 按需 suggest_product_diagnosis → 按 nextCall 查询 get_product_diagnosis_options → 用户确认问题与平台 → 合并 quoteArguments 和所选 targets → quote_product_diagnosis → 逐任务费用确认及 会话内 confirm_operation 确认 → confirmed 响应的 nextCall 所指定的 submit_task → read_task 各报告章节 → read_evidence。每个商品独立执行，不将多款商品拼为一个商品名。
