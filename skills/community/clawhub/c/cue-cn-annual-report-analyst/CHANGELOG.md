# 更新日志

### 0.1.1 — 2026-12-26

- 判据修复：`check_report.py` 第④道 sources.jsonl 的 id 归一化（`S<n>` → int），此前 refs 集合（int）与 id 集合（str）永不相交，任何合法稿都报 E-SOURCE「无对应行」；修法照母本 `check_note.py` 同形。selftest 与 fixtures 修后复跑全绿。
- 首跑已在账（2026-12-26 实跑）：主体=贵州茅台（600519.SH）、报告期=2024 年度；管线四步全走统一入口 `cue_search`（消歧/财务概览/科目异动/风险披露），实稿过四道门禁（散文数字行 15/15 挂锚），产出收进 `references/first-run-600519-2024.md`（含 sources.jsonl 五行，来源账逐行可回查）。实测覆盖：审计意见与机构变更、两年财务对照、±30% 阈值科目异动 2 项（合同负债 −32.09%、使用权资产 +30.68%）、风险披露四项模板式表述。
- 本版不预置通道图：`references/` 首跑样即通道实跑记录，后续按需补。


### 0.1.0 — 2026-12-26（首版：A 股年报分析初稿件，七节契约＋四道门禁＋两档数据通道）

- 建件定位：给一个 A 股主体＋报告期（年报），产出七节分析初稿——年报卡、经营讨论、财务概览、科目异动、风险与关注、同业对照槽、未取到与口径。交付的是可核对的证据骨架，不是结论：评级、目标价、买卖动作、涨跌承诺、估值评价一律 `[待人工]`。
- 形制母本：`cn-earnings-note`（同仓）。frontmatter 字段序、四道门禁的码族与出口形制、`run_fixtures.sh` 的 `run`/`runout` 双函数、数据通道两档表，均照母本现状；`scripts/cue_connectivity_check.py` 与母本同件**逐字节相同**（md5 `8b1c8f3f47513b6b98ff2cf7c0b064ea`）。
- 四道门禁（`scripts/check_report.py`）：①声明与 `[待人工]` 就位——标题后前 5 行须有「AI 初稿」与「不构成…投资建议」，涉评级／目标价的行须同行带 `[待人工]`；②数字行要锚——散文数字行逐条带〔锚：…〕，覆盖率 < 95% 即拦，**阿拉伯数字单位行与汉字数字单位行同判**（判据为 `NUM_UNIT_RE` 与 `CN_NUM_UNIT_RE` 两条现值；标题行、「未取到与口径」节、自身不含数字单位的列表引导行按设计豁免）；③禁语表——观点／评级／目标价／买入／卖出词族与合规最小集；④来源账覆盖——`sources.jsonl` 契约字段齐全、`asof` 为 `YYYY-MM-DD`、行数覆盖 ≥ 正文 `[S<n]` 引用数且逐个可解析，**不回查原文**。
- 第②道为什么汉字数字行也要锚：母本 `check_note.py` 的 `CN_NUM_UNIT_RE` 就是把汉字数字行纳入「要锚」判据的那一条，本件沿用同一语义。守护样 `bad-cn-anchor.md` 钉的就是这一类（汉字数字单位行无锚 ⇒ exit 1）。
- 数据通道两档：**首选统一入口 `cue_search`**（统一 MCP 或 CLI，受理后记 `id`、用 `cue_task` 续查），**兼容回退＝分域直连**（`mcp-catalog` → 路由地址 → `tools/list`，教程块原样保留、一字未删）。纪律四条：受理即存 ID 不重发／计费只转述服务端返回／`resolved_kind` 决定读哪个结果／缺数 ≠ 补数。官方 `cue-data-mcp` 已降为迁移兼容名，故本件 frontmatter 的可选依赖列 `cue-cli` 而非它。
- 第 6 节同业对照槽**按设计留空**：横向数是射程外，本件不抓同业数。该槽与「未取到与口径」节一样属豁免区（豁免节内的数字行不要锚）。
- 自测面：`check_report.py --selftest` 报「好样 1 枚·坏样五道·反例 3 枚·临时根自清」；`scripts/fixtures/run_fixtures.sh` 15 档逐档现报，含四枚 `runout` 双断言（退出码＋输出含指定码名）。
- frontmatter：`consumes: []`（本包自足运行，不依赖仓内其他 skill 在场）；`inputs` 为 `company-identity` 与 `user-material`；`produces` 为 `coverage-ledger`／`run-log`／`source-index`／`structured-note` 四枚，全部是词表内的 canonical 名。`optionalSkills` 三枚（`cue-cli`／`cue-research`／`cue-omni-reader`）——**新件不绑死数据腿**，缺位时不报错，代价是渠道侧取数整块缺位、第 7 节变长。
- 首版无 `references/`：通道图与判定表等实跑之后再补，本版不预置。

### 0.1.2 — 2026-12-28

- topics 扩 10 词(财报分析/年报解读/annual report analysis 等词位补齐)；能力与判据零改动。词位实测：「公司研究」「尽调」已居 ClawHub 检索 #1，「财报分析」10 条未上榜、「annual report analysis」「年报解读」为空白词位——本次 topics 覆盖。
