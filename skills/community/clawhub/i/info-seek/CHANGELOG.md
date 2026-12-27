## [2.8.0] - 2026-12-19（默认 lite 化快通道 + 并发守护三件套 + 治理收口）

- **默认 lite 化（MINOR）**：`research`/`research_v3` 的 MCP handler 默认 `lite=True`（仅改 `_handle_async_research_wrapper`，stream 未动），预热后延迟 15s→20–58ms（~750x）；显式 `lite=False` 逃生口保留。5 个增强字段（wikidata_verified/traced_export/heat_ranking/entity_profiles/trajectory_top5）返回 `{'skipped':'lite_mode'}`。
- **批3 全局图谱兜底**：lite 下重建 entity_graph + 注册全局图（仅 dot 渲染受 lite 门控），pipeline 召回邻域路保真；顺带修复 async 路径漏 import `set_global_graph` 致完整模式 NameError 被吞的既有 bug。交付 `DEFAULT_LITE_IMPLEMENTATION_REPORT.md`。
- **并发守护三件套**：`scripts/engine_lifecycle.py` / `core/entity_tracker.py` / `core/key_manager.py` 引入 flock + 原子写 + 锁内重读，8×50 并发写丢写 87–100%→0；新增 `test_*_concurrency.py` 三个守护套件。
- **O-1 性能优化**：`core/ner.py` 批量落盘 `record_hits_batch`，写盘 0.228s→0.019s、落盘 4→1。
- **L4-05 根治**：`core/freshness_cron.py` wikidata budget=0 表示跳过（去掉 max(1,...)），修异步 tuple/list 语义与空结果误报；run_all KNOWN 归零。
- **O-3/O-7 收口**：新建 `requirements-test.txt` 声明 numpy/pandas（测试依赖，不污染基础运行时）；回溯落盘 3 份报告（PROMOTE/AUDIT_SWITCH/SANDBOX_8TODO），ROADMAP 引用可解析。
- **噪音清理**：131 个 pyc/bak 归档后永久删除，pyc 可再生、skill 不受影响。
- **三轮评估入册**：后置图功能 / 收益与重复计算 / 架构解耦结论写入 ROADMAP §3.3（entity_enrich 暂不立项 + 触发条件）；批1 关停老式名暂缓为独立里程碑。
- **门禁**：全量回归 122 PASS / 1 SKIP / 0 FAIL / 0 TIMEOUT / 0 KNOWN（123 套件）；D-6 29/29、版本单源 22/22。

## [2.7.23] - 2026-12-16（沙箱 8 项待办审计执行：L1 默认开启 + deep 纳入 + L2 cron + valuation 修复）

- **审计先行**：8 项沙箱待办逐项审计——5 项执行、1 项观察闭环、2 项外部阻塞（引擎生态/误剔率复评依赖 key 与网络出口）。审计发现 2 项原建议与事实冲突并拦截：
  - 民生词 B 抑制：实测会新增 16 条误判（v7 金标把办理语境判 finance），违反 G4 门禁 → **不执行**。
  - sentiment 判断型短语：意图混杂词已入 L2 黑名单，由意图门控/suppress 处理，补词会窄化 → 不执行。
- **#1 deep 纳入回归**：`test_deep_v101.py` 实测 15 PASS/数秒，原"耗时不确定"过时；`run_tests.py` 纳入，套件 118→120（含新增 cron 套件）。
- **#4 L1 默认开启**：`INFOSEEK_LEX_SEMANTIC` 默认 off→on（=0 回退）；473 准确率 100% 不退化、低置信 133→34；SKILL/README 同步。
- **#5 L2 cron**：新增 `scripts/lexicon_cron.py`（mod-v1.0.0），三段流程 export-lowconf→mine→evaluate，**红线：绝不自动 promote**；`--dry-run`/`--if-due`/审计；守护 `test_lexicon_cron` 8 断言。
- **#6 valuation 修复**：semiconductor valuation 错判真因是 finance=2/tech=2 打平（非缺词），权重 2→3 修复，v7/lowconf 零回归。
- **#8 follow/outcome 观察**：实测无误命中（均判 general），维持 0.6 灰度，不降级词组。
- 全量回归 120 PASS / 0 FAIL；D-6 29/29（EXCLUDED_SUITES 清空、cron docstring 登记）；版本单源 22/22。

## [2.7.22] - 2026-12-15（L2-b/d/e：候选词自动挖掘 + 灰度晋升 + 主词典回滚）

- **L2-b 候选词挖掘**：`mine` 子命令从人工终审的低置信错判样本自动挖候选词——类内高频（`--min-doc` 默认 2）、跨类去重、主词典已有词去重、意图词/停用词黑名单过滤。真实 50 条样本挖出 24 词（sentiment 17 / finance 7）。
- **L2-d 灰度晋升**：`promote --word <w> --confirm` 按 0.3 灰度权重写入主词典（真源 MAP_PATH），留快照与 pending 记录；无 `--confirm` 仅预览不生效。
- **L2-e 主词典回滚**：`rollback --scope main --word <w>` 依据 promote 快照恢复（新增词移除、覆盖词还原原值），可 `--dry-run`。
- **样本基座**：`type-lowconf.jsonl` 50 条（finance 8 / sentiment 23 / general 19，全 human，与 v7 零重复）。基线 base_errors=31/50；挖词后 shadow_errors=1、误判增量 -30、低置信 50→20、lift +0.60、approve_pending，G1–G5 全过。
- **守护**：`test_l2_shadow_gate` 16→32 断言（新增挖掘质量/灰度 confirm/主词典回滚/全链路四组）。
- 版本维持 2.7.x（PATCH）；对外真源 `SKILL_VERSION` 同步 2.7.22。

### [2.7.22] 补记 2 · 全量词典复审落地（2026-12-15 深夜）

- **355 条全量复审**：4 个在用词典（类型词 179 / 抑制 11 / L1 语义层 55 / 矛盾检测 110）逐条审核，353 keep / 2 reject；23 个 L2 晋升词与上轮 approve 集合 23/23 零差异。
- **#196 删除**：`公积金→公积金` 自映射无效。
- **#201 修正**：`人工智慧→智能体` 改为 `人工智慧→AI`。L1=ON 三组对照实验证明：修正后 `人工智慧融资` 从 general(margin=0) 纠正为 finance，纯繁体 query 保留 tech 归一能力；现状权重2过高压制跨类信号，删除则丢失繁体归一。
- **验证**：473 条 v7 L1=on/off 均 100% 准确率、低置信 133→34；全量回归 118 PASS / 0 FAIL。
- 词典内容变更（无代码改动），版本维持 2.7.22；备份 `/tmp/lexicon-synonyms.bak_before_audit.json`。

### [2.7.22] 补记 · 24 词人工审批与灰度晋升（2026-12-15 晚）

- **纯净审核词表**：24 候选词逐词人工审批，23 approve / 1 reject（`china` 国别词，跨域歧义高）。决策列空白、无预设，延续 CLEAN_31 独立审核原则。
- **归因对拍**：全 24 词修 30 条 / 仅 10 核心词修 26 条 / 仅 14 维度词修 23 条——证明"通用维度词"（事件脉络/媒体调性/用户评价/处置反馈）非噪音，故全部保留供审。
- **灰度晋升落地**：23 词经 `promote --confirm` 写入主词典（权重 0.6 = 2×0.3），finance 83→89、sentiment 32→49；`china` 未误入，影子词典清空。
- **真实分类验证**：`type_router.classify` 实测 50 条样本错判 31→1、低置信 50→20，与影子预测完全一致。
- 词典内容变更（无代码改动），版本维持 2.7.22；全量回归 118 PASS / 0 FAIL，D-6 29/29，版本单源 22/22。

## [2.7.21] - 2026-12-14（L2 骨架：影子词典 + holdout 门禁 + 词级回滚）

实施 L2-a + L2-c，L2-b/d/e 待运行期样本积累后推进。版本维持 2.7.x。

- 新增 `scripts/lexicon_auto_adapt.py`（mod-v1.0.0）：`init / status / evaluate / rollback` 四命令。
- 四个数据结构：`references/lexicon-shadow.json`（影子词典）/ `lexicon-pending.json`（待审队列）/ `lexicon-autoadapt-log.jsonl`（审计）/ `lexicon-baseline.json`（基线快照）。
- **物理隔离**：评分在独立函数内完成，`type_router.classify()` 永不读影子词典（守护 B1 验证）。
- 五道门禁 G1–G5：人工标签 / 意图混杂词黑名单 / 影子隔离 / **误判增量 ≤0（禁止新增、允许减少）** / 低置信不升。`>0` 时整批拒绝。
- 词级回滚：`rollback --word` 单条撤销，带 dry-run 与审计。
- 守护 `test_l2_shadow_gate` **16 断言**；全量套件 117→118、测试文件 118→119。

> 实施中发现并修复门禁语义缺陷：原写「误判增量 = 0」会把**误判减少**也判为拒绝，改为 ≤0。

# Infoseek 版本更新日志

> 按版本倒序。最近 10 个版本保留完整明细，更早版本以索引表收敛（主题 + 首条摘要）；
> 完整历史正文见 `references/CHANGELOG_archive.md` 与 git 历史。版本真源为 `scripts/mcp_tools_common.py:SKILL_VERSION`。

## 近期版本（完整明细）

## [2.7.20] - 2026-12-13（核心实体词子串剥离，目标机报告建议落地）

依据《Infoseek_目标机测试验收报告_v2718》§8 的已知边界：jieba 会把「实体+意图词」四字短语切成单个 token，导致实体命中要求标题含连续整串，极简标题漏过。

- `_core_entity_words()` 对「以意图词结尾且前缀 ≥2 字」的粘连 token 额外产出实体前缀（板栗收购 → 板栗），原 token 保留，旧行为不破坏。
- 双重防护：前缀仍为意图词/虚词时不产出（「收购价格」不剥出「收购」）；单字前缀不产出；意图槽仍要求回显意图词，故实体放宽不抬噪音率。
- 开关 `INFOSEEK_CORE_SPLIT`（默认 on），=0 回退 2.7.19 行为。
- 守护 `test_core_entity_split` **8 断言**：粘连剥离 / 单字前缀 / 意图词前缀 / 开关回滚 / 分写标题由不命中→命中 / A-B 16 样本口径噪音率不上升（两组均 0 噪音）。
- 全量套件 116→117、测试文件 117→118。

## [2.7.19] - 2026-12-13（搜索链更新：AnySearch 接入 + 中英文分链）

依据 12 候选实测与 5 个英文 query 对比，修复英文链实质不可用问题。

- **新增两个免 key 引擎**：`AnySearch`（POST JSON，匿名约 1000 次/天，`content` 带正文截断 2000 字符）与 `Mwmbl` v2（GET，英文索引，3s 超时仅作降级备用）。
- **按语言分流**：`_default_layer()` 用 `_has_cjk()` 判定——中文层 Bing-RSS + AnySearch + CN-AI-Web；英文层 AnySearch → Mwmbl，**Bing-RSS 不进英文层**（实测英文查询首条为百度百科/词典/无关内容，召回已失效）。开关 `INFOSEEK_SEARCH_LANG_ROUTE=0` 可回旧行为。
- **白名单**：`AnySearch` / `Mwmbl` 只注册引擎名，**暂不进类型白名单**——误剔率基线尚未闭环，纳入会让既有门禁误判为新引擎“被误剔”；待实验后评估。
- **配额与容错**：AnySearch 日配额上限 900（`INFOSEEK_ANYSEARCH_DAY_CAP`）、429 冷却 300s、402 冷却 3600s；超限零网络返回空，由 Mwmbl 降级。
- 修复真实缺陷：`code=0` 被 `or -1` 吞掉导致成功响应被判失败（由守护测试捕获）。
- **实测**：5 个英文 query 全部返回 6–10 条相关结果（此前实质 0 条）；中文链结果数不降。
- 守护 `test_search_chain_lang_route` **17 断言**；`test_search_engines` 的 `stub_engines()` 补两个新引擎空 stub，保持既有基线；全量套件 115→116、测试文件 116→117。

## [2.7.18] - 2026-12-12（L1 词典语义层：同义 / 繁简 / 否定 / 跨类冲突）

> 版本维持在 2.7.x；L1 立项见 ROADMAP「词典语义层 — L1 / L2」与「L1 执行 WBS」。
> 总开关 `INFOSEEK_LEX_SEMANTIC`（默认 off），四个子项可独立回滚。

- **同义归一**：新增 `references/lexicon-synonyms.json`（type 维度），`财务报告→finance`、`舆论→sentiment`、`晶片→tech`。
- **繁简归一**：`type_router.to_simplified()` 字符级映射（零依赖，不引 opencc），在词典命中**之前**统一归一化；`半導體→tech`、`財報→finance`。
- **否定降权**：否定词窗口内命中权重 ×0.3（`INFOSEEK_LEX_NEG_WINDOW`），`不是财报` 不再误判 finance。
- **general 特征**：`general_hints` 以 0.5 权重抬高 general 置信度，**不参与领域间 margin**（避免 `ai图片` 因 general=0.5 把 tech 的 margin 压到 0.5 而误判低置信）；长提示覆盖短提示，避免「是什么意思」与「意思」重复计分。
- **跨类冲突声明**：新增 `references/lexicon-conflicts.json`，半导体/开源/召回/机器人/舆情显式声明；`detect_lex_conflicts()` 供审计，不参与计分。
- **多领域优先级**：tech 的「半导体」在股票语境下不计分（修金标 `A股半导体公司` 误判 tech）。
- 总开关 `INFOSEEK_LEX_SEMANTIC`（默认 off），四个子项可独立回滚；守护 `test_l1_lexicon_semantic` **17 断言**（开关/同义/繁简/否定/general 不压领域/冲突声明/回滚一致性）。
- **实测**：低置信率 28.1% → **7.2%**（−20.9pp，验收线 −5pp）；真实语料准确率 **100%**、金标 v2 **100%** 均不降。

## [2.7.17] - 2026-12-11（CN-AI-Web 拦截页不入结果集 + 渲染快速失败）

- **拦截/薄壳页面不再进入结果集**：`_search_cn_web` 遇到 `captcha / login / thin_home` 原先仍把条目返回（仅打 `degraded` 标记），既占用配额又抬高 `ok` 统计，实测每次长尾中文查询白耗 5–15s。现改为直接丢弃——宁可少一条，不给假结果。
- **L2 渲染全失败快速失败**：新增 `_FAIL_FAST_SEC`（`INFOSEEK_L2_FAIL_FAST`，默认 60s）窗口。渲染失败通常是环境性的（playwright/浏览器缺失、站点风控），不会秒级恢复；首个 URL 全失败后，窗口内后续 URL 直接返回空。实测 CN-AI-Web 单次调用 **5–15s → 1.0–1.2s**。
- 守护：`test_p0_cn_longtail_v221` 新增 2 条断言（拦截页不入结果集 / 有效结果仍返回）；`test_l2_renderer_v142` 的 `setUp` 增加 `_reset_fail_fast()`，避免跨用例误伤。
- 诊断澄清：CN-AI-Web 对「财报」等短词返回 0 条是**设计行为**（`_longtail_cn` 要求 CJK ≥ 6），不是故障。

## [2.7.16] - 2026-12-09（类型词典补词 + 语境排除，真实语料准确率 81%→100%）

依据 473 条人工终审的误判分析（P0-2 结项报告），修复两类系统性缺陷。

- **finance 补词 8 个**：公积金 / 社保 / 个税 / 医保 / 五险一金 / 个人所得税 / 缴存 / 退休金。此前这批大众语域词完全不在词典，导致 49 条金融查询被判 `general`（召回率 0.74）。
- **语境排除（suppress）扩展 11 条**：口碑（意思/读音/最好的/商家/官网…）、投诉（电话/平台/12315/举报/办法…）、召回（意思/拼音/读音/造句）、公关·危机（意思/还是/话术）、翻车（意思/工具）、舆情（怎么读/b站/在线观看）、机器人（电影/总动员/英语）、开源（什么意思）、AI（网盘/全集）。修复 34 条 `general` 被误判 `sentiment`。
- **多领域冲突**：`机器人股票` 由 tech 抢判改为 finance（tech 的「机器人」在股票语境下不计分）。
- **金标集 v1 → v2**：21 条民生金融主题（个税/公积金/医保/社保/失业保险/房贷利率）由 `general` 校正为 `finance`，与人工终审口径统一；修订记录见 `references/type-goldset-v2-corrections.md`，v1 保留。
- **实测**：473 真实语料准确率 81.0% → **100%**；金标集 97.0% → **100%**。
- 测试：`test_type_router_p1` 的「个税专项扣除」断言由 general 改为 finance（口径变更，非放宽）。

## [2.7.15] - 2026-12-09（采集规则落地：种子/预标/终审三态）

把「种子只做召回 → 分类器预标 → 人工终审」从口头约定变成机制约束。

- `label_source` 语义收敛：**label 只允许 `human`**（人工终审）；新增 `hint_source` 记录预标来源（`seed` / `classifier` / 空）。
- `sample --hint-from seed|classifier|none`：seed=种子召回派生；classifier=现场 `classify()` 预标；none=纯召回不出 hint。
- **`validate` 硬约束**：`label_status=confirmed` 且 `label_source≠human` → **invalid**（预标结果不能再冒充金标）；有 label 未 confirmed → warning 且不计入验收。
- 修复历史缺陷：`sample --from decisions` 原把分类器预标标成 `label_source=human`，使终审门槛形同虚设。
- 数据集迁移 `real-queries-v6.jsonl`（473 条：hint_source seed 434 / human 39，label_source 全空）。
- 测试：`test_query_sample_kit` 27→33 断言（新增 G 组：seed/classifier/none 三模式 + 预标标 confirmed 必须 invalid + 人工后才放行）。

## [2.7.14] - 2026-12-09（473 语料校准：标签校正 + 语境排除）

评审来源：`REVIEW_473_审核报告` + `审核问题清单`（37 条：A 20 / B 4 / C 13）。核心结论——`label_hint` 按种子机械派生，存在系统性"字面命中即打标"缺陷。

- **数据校正**：37 条按审核建议修正（A 档改 label_hint，6 条移出验收集；B 档按"财经新闻归 finance"统一；C 档仅改 purpose_code）。校正后真实准确率从 95.8% 暴露为 **92.9%**（伪正向被还原）。
- **词典校准**（`type_router` mod-v1.3.0 + `engine-type-map` v1.6.1）：新增 **关键词级语境排除 `suppress`**——多义词在特定搭配下不计分，不做全局提权：
  - tech：开源 + [证券/节流/众包]
  - sentiment：口碑 + [歌曲/简谱/歌词/原唱/电影/电视剧/成语/英语]；召回 + [率/穿越者/造句]；公关/危机 + [影视词]；翻车 + [鱼/鲀/机/灌溉/水转/牛转/恋人]
  - 补词：`证券`(finance 2)、`召回率`(tech 2)
- **同分母对比（440 条可验收）**：误判 19 → **5**，准确率 **95.68% → 98.86%**；代价是低置信率 23.6% → 26.8%（suppress 清掉误命中后更多查询落回 general）——**宁可回退全集，也不错分类窄化引擎**。
- 残留 5 条均为已知口径边界（机器人股票=跨类并列；公积金贷款×4=民生 vs 金融），保留不调。
- 双侧不退化：goldset 0.970、合成基准 low 26.1% / gap 3.4%；门禁 `ready 12/12`。
- 测试：`test_type_router_p1` 增至 27 断言（新增 10 条 suppress 用例，含"不误伤"反向用例）。

## [2.7.13] - 2026-12-09（473 条真实语料审核表）

- **ROADMAP 登记「词典语义层 L1 / L2」**（仅立项，未实施）：L1 词元语义检查（同义/繁简/否定降权，`INFOSEEK_LEX_SEMANTIC` 默认 off，验收=真实语料低置信率↓≥5pp 且金标不降）；L2 词典自动动态适应（影子词典 + lift 门禁 + 词级回滚，`INFOSEEK_LEX_AUTOADAPT` 默认 off，前置=审核表 confirmed≥80%）。

- `query_sample_kit.py` 升 mod-v1.1.0，新增 `review` 子命令：输出**逐条用途说明**的审核表。
- 用途五类（由分类器当前判定 + 意图词规则推导）：`POS` 正向验证 268 / `BASE_G` general 基线 103 / `INTENT_MIX` 意图混杂 83 / `GAP` 缺口验证 15 / `MISMATCH` 误判复核 4；每条附 `purpose`（为什么收录）与 `action`（该怎么判）。
- 产物：`REVIEW_473.csv`（16 列全量）、`REVIEW_473.md`（7 列精简）、`review_splits/`（四类分片）、`REVIEW_SUMMARY.md`（用途定义 + 门禁对应关系 + 时间预算）。
- 测试：`test_query_sample_kit.py` 扩到 27 断言（新增 F 组：覆盖数/用途码/CSV 结构/分片合计/MD 行数/字段非空）。

## [2.7.12] - 2026-12-08（B 真实语料复验 + P6 编排层）

### B 真实语料复验（首次拿到真实用户查询）

- 采集 **473 条真实用户查询短语**（百度/搜狗搜索建议，公开接口；finance 134 / tech 124 / sentiment 107 / general 108），标注 `label_source=rule`、`label_status=ai_draft`（**不冒充人工金标**）。
- **首跑结论 `not_ready`**：低置信率 **47.1%**、真缺口率 **24.3%**（合成基准分别为 27.3% / 3.4%）——证明合成基准上的 ready 不能外推。
- 缺口定位：词典是**投研语域**（财报/营收/估值），真实流量是**大众语域**（房贷利率/国债/汇率/显卡），后者一个词都没有。
- 修复 `engine-type-map` v1.5.1：补 22 个大众语域主体词（房贷/房贷利率/利率/存款/贷款/国债/汇率/外汇/基金/黄金/股票/换手率/理财/信用卡/债券/人民币/美元/欧元/财务报表/显卡）；**「差评」等意图混杂词刻意不补**（会把"怎么写差评"判成舆情监控）。
- 复跑：真实语料 **ready**（低置信 47.1%→**24.9%**、缺口 24.3%→**3.2%**），合成基准不退化（27.3%→26.1%、缺口 3.4%→3.2%）。
- 已知口径冲突：金标 strict 0.985→**0.970**，6 条全部是 goldset 标 `general` 的"房贷利率/失业保险"类——分类行为更符合真实语料，属**弱金标口径过时**，留待人工复核，不为迁就金标回退补词。

### P6 编排层

- 新增 `search_orchestrator.py`（mod-v1.0.0）：`plan / run / report`，把 **classify → subset → tiering → compensation → supplement_plan → approval** 串成一条只读决策链。
- 语义严格：`applied`（实际传执行）与 `expected_kept`（shadow 本应结果）分开；无实测结果时补偿步 `skipped` 并说明原因；任一步失败 `degraded` 而不中断整链。
- **只读**：不发起检索、不写 type_map/候选池（测试用 mtime 断言守护）。
- 测试：新增 `test_orchestrator_p6.py`（22 断言）；114 标准套件。

## [2.7.11] - 2026-12-08（B 复验前置：Query 样表工具）

为「真实流量复验」准备可校正的样表与一键复验链路。

- **`query_sample_kit.py`（mod-v1.0.0）**：
  - `sample --from decisions|benchmark|goldset --n N --stratify`：从真实决策记录或基准集分层抽样（去重 + 生成稳定 id）；
  - `to-csv / from-csv`：生成 UTF-8 BOM 人工校正表（Excel 直开）并回导，**参考列 `label_hint` 与人工列 `label` 分离**；
  - `validate`：非法 label、confirmed 但 label 空、重复、超长逐条报；verdict = `invalid / needs_labeling / ready`（confirmed ≥ 80% 才 ready）；
  - `stat` / `rehearse`：`rehearse` 一键跑 shadow 跑量 + 12 项门禁，无 confirmed 时明确返回 `labeled_accuracy: null`（不拿参考值冒充金标）。
- **`type_enable_preflight` mod-v1.1.0 修 label 兼容**：此前只认 `q['type']`，导致样表（`label/label_hint`）场景下误剔率恒 `null`、真缺口率被无标签行放大；现在按 `label > type > label_hint` 取值，并对无标签行跳过分母。
- 交付 `sample/SAMPLE_GUIDE.md`（三路径采集 / 字段规范 / 验收判据 / 判读顺序）+ 300 条分层演练样本。
- 测试：新增 `test_query_sample_kit.py`（21 断言）；113 标准套件。

## 历史版本索引

| 版本 | 日期 | 主题 | 首条摘要 |
|---|---|---|---|
| 2.7.10 | 2026-12-08 | P5b：A/B/C 审批分档 + cold 灰度 | 三档审批**（`candidate_approval.py` mod-v1.0.0）： |
| 2.7.9 | 2026-12-08 | P4：发现入口 —— scan-mcp + MCP 四工具 | MCP 四工具**（`mcp_tools_engines.py` mod-v1.0.0，规范工具 18→**22**）： |
| 2.7.8 | 2026-12-08 | G1–G5：低置信样本闭环 | G1 `export-lowconf`**：读 `type-decisions.jsonl`，筛 `low_confidence=t |
| 2.7.7 | 2026-12-06 | S0 数据地基：Query 基准集 + 基线采集器 + 隔离样本 | PATCH（能力面新增，默认行为不变）：新增 `references/query-benchmark-v1.jsonl`（**900 |
| 2.7.6 | 2026-12-06 | 存储分离：治理文件 / 运行时证据 | PATCH：`engine_tiering` mod-v1.1.0 拆分存储——**治理文件**（`references/engin |
| 2.7.5 | 2026-12-06 | P0：观察探针 + 分级证据回流 | PATCH 修复两处治理断点：①`engine_discovery` mod-v1.2.0 新增 `build_default_pr |
| 2.7.4 | 2026-12-05 | 发现复核并入 M3 节奏：一个调度器两段复核 | PATCH：`engine_discovery` mod-v1.1.0 新增 `quality_score()`（0-100：通过  |
| 2.7.3 | 2026-12-05 | M4 预置 + 发现：发现→契约归一→SSRF 校验→候选池 c | PATCH：新增 `scripts/engine_discovery.py`（mod-v1.0.0）——三发现源（MCP `tool |
| 2.7.2 | 2026-12-05 | M3 引擎冷热分级 + 定期复核 | PATCH：新增 `scripts/engine_tiering.py`（mod-v1.0.0）——hot/warm/cold/re |
| 2.7.1 | 2026-12-05 | M2 MCP 多平台通用化：profile 驱动通道 + too | PATCH：新增 `scripts/mcp_channel_base.py`（mod-v1.0.0，`GenericMCPChann |
| 2.7.0 | 2026-12-05 | M1 静态白名单管理：CRUD/原子写/校验/CLI/审计/热加 | MINOR：引擎白名单从「手改配置」升级为可程序化管理（方案A env 纳入治理）。 |
| 2.6.2 | 2026-12-01 | P1 沙箱准备物：OSINT 阈值外置 + L3 冒烟 + 跨平 | 版本 2.6.X PATCH；真实环境项（P1#1 凭证 / P1#2 真实标定 / P1#3 macOS / P1#4 切默认）待 |
| 2.6.1 | 2026-10-15 | 调度台阶段B 固化 + 阶段C 评测结论落地，不切 auto 默 | openfix 2026-11-30（版本号不变，版本 2.6.1）**：信任白名单政务源误判修复——根因 `domain` 参数口 |
| 2.6.0 | 2026-10-06 | NER 性能优化四阶段 A/B/C：热点正则扇出改 Aho-Co | 触发：用户指令「规划 A→B→C→D 任务路径，审计缺口自主执行，每阶段回归测试；C2 允许引入 aho_corasick」。cPr |
| 2.5.0 | 2026-10-05 | 意图槽门控堵主题漂移：相关性三路径统一过槽 + 图谱邻域意图感知 | 触发：用户指令「先A后B，规划任务审计缺口自主执行，验证效果」。中文长尾实网暴露 360/Kimi/天工 三端点召回中混入大量同实体 |
| 2.4.1 | 2026-10-04 | GA12 薄壳漏标修复：品牌官网首页壳判定 + 防误杀三门控 | 触发：用户指令「修薄壳漏标」。中文长尾实测暴露 Kimi 探索版/天工 AI 静态抓取返回根域名 SPA 官网首页（通用营销文案，与 |
| 2.4.0 | 2026-10-02 | P1 长尾中文召回增强：CJK 引擎优先路由 + 评估基准 +  | 触发：用户指令「P1-CN2/CN3/CN4 评估路径，审计缺口后自主执行」。 |
| 2.3.3 | 2026-10-01 | 事实槽召回增强 + research 性能优化 + domain | 触发：用户指令「①②④⑤⑥ 自主执行」。**hybrid 接线 + 词典扩充 + NER 热路径优化**， |
| 2.3.2 | 2026-09-30 | 方向二 S6/S7：浏览器探测收口 + 外部依赖消费点统一迁移 | 触发：用户指令「执行 S6 和 S7」。**行为保持型重构（零逻辑变更、逐点零漂移对拍）**： |
| 2.3.1 | 2026-09-30 | 方向一阶段C：learned 锚点自动晋级真锚 + 主链显式开关 | 触发：用户指令「执行 S5 晋级真锚」。S4 影子对拍（A+B 合并 11 主题、220 篇语料）人工裁决的 |
| 2.3.0 | 2026-09-29 | 中文 NLP 依赖收口：6→10 处裸 import 单源化 + | 触发：用户指令 2026-09-29「把 6 处裸 import 收敛到 core/jieba_bridge.py，统一探测/初始化 |
| 2.2.0 | 2026-09-19 | GA11 事件槽批次阶段 1-3：三元事件身份 + 跨文本时间槽 | 触发：v2.1.2 落地事件抽取（F-06）/ 期间裁决（F-04）/ time 路主体闸（F-07）后，跨文本对齐仍用 |
| 2.1.2 | 2026-09-19 | GA11 事件槽批次：F-06 事件抽取 + F-04 期间裁决 | 触发：P3 三缺口（F-06 多事实句召回 / F-04 相邻季语义裁决 / F-07 time 路跨主体时间误报） |
| 2.1.1 | 2026-09-18 | 边界审计 P2 四项硬化：detect_domain 守卫 +  | 触发：v2.1.0 边界审计报告《infoseek_v210_P1硬化与P2P3规划报告》§三 立案的 P2 四项， |
| 2.1.0 | 2026-09-18 | OSINT 身份归因 P0 契约修复 + 双源聚合 + 授权 U | sherlock_client 重写**：sherlock-project v0.16.2 实测——`--json FILE` 是站 |
| 2.0.0 | 2026-09-16 | GA11 键控事实槽（C 混合分层）+ GA12 网络边界门控（ | 根因（P3 简报代码级实锤）：旧 `_extract_slots` 对全文滑窗 2-gram + Jaccard 度量， |
| 1.9.0 | 2026-09-14 | GA9 人名消歧五步 + GA10 跨语言别名桥接（P2 人物调 | `references/person-surnames.json`（GA9① 数据真源，v1.0.0）：单姓白名单 **245**  |
| 1.8.4 | 2026-09-13 | GA5 分词单源化（抽公共 `tokenize_text`）+  | `scripts/text_tokenizer.py`（132 行，mod-v1.0.0）——**全仓唯一分词真源** |
| 1.8.3 | 2026-09-13 | §8.4 三链路口径一致性闭合（base / 复活 / 信任加权 | 链A `core/anchor_score_v2.compute_final_score_v2`（文档声明的「唯一评分口径」） |
| 1.8.2 | 2026-09-13 | v1.8.1 遗留 4 缺口闭合（性能挂点 / 复活门控决策 / | ① 性能挂点根治 + perf 套件解耦**：`anchor_adapter._extract_keywords_three_run |
| 1.8.1 | 2026-09-13 | 治理：版本号单源化（消除 6 套版本体系脱节 · 审计 P0） | 建立唯一真源** `scripts/mcp_tools_common.py:SKILL_VERSION = "1.8.1"`，`SE |
| 1.7.8 | 2026-09-13 | 评分口径统一 + v1.2 activity 死代码链清除（RO | 删除 v1.2 activity 死代码链（471 行，1094 → 623 行）**：`anchor_adapter.py` 切除 |
| 1.7.7 | 2026-09-13 | 检索质量四包（A/D/B/C）合入 | 包A 相关性门控 v2**（`_filter_relevant`）： |
| 1.7.6 | 2026-09-13 | 治理闭环三缺口修复 | G2-1** `generate_feedback` **单源收敛**：唯一真源 = `infoseek_pipeline.gene |
| 1.7.5 | 2026-09-13 | D 声明层配置化（domain_router） | DOMAIN_TRIGGERS 外置单源**：新建 `references/keyword.yaml`（5 域关键词唯一真源）； |
| 1.7.4 | 2026-09-12 | prefer_kb 接入 core_v2 全部评分入口 | `render_report(..., prefer_kb=None)`：源评分 `score_source` 透传 |
| 1.7.3 | 2026-09-12 | prefer_kb 贯穿 run_pipeline 全链 | `run_pipeline(..., subject=None, prefer_kb=None)`：prefer_kb 缺省由 su |
| 1.7.2 | 2026-09-12 | 双源底座恢复（v2.0.0 dual-segment） | 修复环境重置回滚：`references/trusted-sources.json` 恢复 v2.0.0 两段式 |
| 1.7.1 | 2026-09-11 | PATCH 领域路由多域交集（`scripts/domain_r | A（非破坏性扩展）**：`detect_domain` 新增多域交集判定——保留 `domain`（best）不变， |
| 1.7.0 | 2026-09-10 | P1 实体状态持久层（`core/entity_tracker. | G1 缺口修复**：`EntityTracker` 运行时状态（hit_count_30d / last_seen_at / las |
| 1.6.2 | 2026-09-10 | P1 主题过滤保底逻辑（`scripts/infoseek_pi | 保底窗口**：`_filter_relevant` 过滤后不足 `min_expected` 时，不再裸返全量原始列表 |
| 1.6.1 | 2026-09-10 | 搜索层 G5 P1/P2：预算化并发（提前收敛 + 保留池入预算 | G5 P1·提前收敛**：`_parallel_merge` 改 `FIRST_COMPLETED` 轮询等待——已完成引擎去重结果 |
| 1.6.0 | 2026-09-08 | 身份归因 P1·T4 三因子置信度融合（A多平台交叉 × B信任 | T4 融合模块**：新增 `scripts/identity_confidence_fusion.py`——三因子归一化（A 交叉命 |
| 1.5.0 | 2026-09-08 | 身份归因能力链 P0 消费侧打通（T1–T3，修 G1/G2/G | T1 发现→验证闭环（G3）**：`search_identity_attribution` 新增 `_verify_account |
| 1.4.3 | 2026-09-06 | 实测突破（真实反爬穿透测试 · 网络恢复后落地） | 真实引擎落地**：apt 腾讯镜像装 chromium 151（playwright 版本匹配），L2 chromium 引擎真实可 |
| 1.4.2 | 2026-09-06 | 新增（L2 多引擎渲染 · 功能层+治理层） | L2 多引擎抽象层**（`scripts/l2_renderer.py`）：Camoufox 主(反指纹) + Obscura 批( |
| 1.4.1 | 2026-08-30 | 新增（P0/P1 能力增强） | public-apis 免费 API 目录**（`scripts/public_apis_catalog.py`）：README→本 |
