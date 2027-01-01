---
version: 0.77.0
name: aesthete-agent
description: 配色生成、调色板方案、前端美学:为 UI/HTML、SVG 幻灯片、视频封面、图表、海报输出机械验证过的颜色方案。119 板实证库按语域自动匹配,OKLCH 谐和生成、明度阶梯、图像取色;60-30-10 角色化含语义色;五维评分卡、WCAG 对比度、色盲模拟、AI-slop 检测四重机械验证;card 上下文预览+六场景 visualizer+五镜自审;偏好学习档案随你的每次裁决进化。内置命名主题包、全对对比度矩阵、色盲安全数据色、五镜报告生成器与 APCA(WCAG 3 草案)感知对比度。纯标准库离线可用。Skip when:纯文字排版、翻译润色、文案写作、与配色和前端美学无关的任务。Aesthete Agent。触发词:配色、调色板、配色方案、颜色搭配、前端美学、UI配色、设计美学、color palette、color scheme、WCAG、色盲、视觉审美、visualizer、aesthete-agent。
---

# aesthete-agent — 前端美学引擎

大模型配色差的根因:模型把 hex 当文本操作、输出训练数据中位数(前端教程的中位数是紫/靛蓝)、无法真正"看见"颜色。修法不是换模型,而是**把品味外包给流程**:哲学先行、角色化、机械验证、上下文自审。

⛔ 铁律:
1. **禁止裸写配色**。任何设计任务的配色必须走六步法,第 6 步(五镜自审)不可跳过。
2. **禁止运行时访问 the source site**——无公开 API,直连被 Cloudflare 403;数据已离线内置。
3. **Brief 即法律**:用户/上游指定的颜色与美学方向是绑定约束,本 skill 围绕它服务。已有品牌色系的既有交付不属本 skill 改配对象。
4. **有界验证**:完整做完→一轮批量自审→一轮批量修复→最多再确认一次→**停止打磨**。
5. **候选纪律**:送用户裁决必须 ≥2 个整页候选(`make_variants.py` 合成对比页);单方案不得送审。
6. **裁决回写**:用户每次接受/否决,落 `profile.json`(机读)与 `critique.md` 尸检(失败模式)——不回写 = skill 不长。

### 任务 → 命令(30 秒)

| 任务 | 用 |
|---|---|
| 按 brief 出新配色 | `match --brief` |
| 给已有页面做体检 | `evidence page.html --palette` |
| 修已有页面 | `patch page.html --palette --apply` |
| 图表/数据用色 | `chartpal --kind`(已取代 semantic) |
| 整页起点 | `scaffold --theme/--palette`(AUTO 按色板气质路由明暗) |
| 单场景样机 | `scene --kind` |
| 跨语域探索 | `directions` |
| 送审对比 | `make_variants` |
| 令牌表 | `tokens --palette/--theme` |
| 渲染评审闭环 | `loop page.html --palette` |

### 黄金默认值(3 秒版——默认即最佳,不要手调)

| 维度 | 引擎默认 | 依据 |
|---|---|---|
| 流式字阶 | display 级 `clamp()`,端点 rem,**max≤2.5×min**(WCAG 1.4.4 恒过) | web.dev |
| 行高 | 展示 1.15 / 标题 1.3 / **正文 1.7**(CJK 区间 1.5-2.0) / 辅助 1.5 | clreq+双源 |
| 中西文 | `text-autospace`+`text-spacing-trim` 渐进;间距引擎处理,**禁手写空格** | W3C clreq |
| 字族 | 双层 `--sans`(正文)/`--sans-display`(展示);展示级 `--track-display:-0.011em`,**正文零字距** | Linear+clreq |
| 12 步色阶 | Radix 角色绑定:1/2 底·3/4/5 态·6/7/8 线·9/10 实心·**11/12 文字(APCA Lc 60/90 保证)** | Radix 官方 |
| 令牌 | 全 CSS 变量;透明变体 `color-mix(in oklab,C 12%,transparent)`;OKLCH 注释=感知坐标 | Tailwind v4 |
| 对比旋钮 | `tokens --contrast high` = WCAG 7.0 + Lc 75/90+(AAA 向) | Linear 三输入 |
| 动效 | 150/300/600ms;进入编排错峰 60-120ms,终态=无动效版 | _motionlab |

原则:**默认即最佳**——以上是引擎默认产出,不要手调;确需偏离,改输入(`--palette/--contrast/--ratio`),不是改产物。

## 能力×边界速查

| 能力 | 做到 | 不做到 | 深入 |
|---|---|---|---|
| 选库 match/search | 按语域+点赞分层+客观门从 119 板实证库排序 | 不判"主观好看"——最终裁决在上下文自审 | curation.md |
| 生成 harmony / ramp / mutate | OKLCH 谐和/明度阶梯/感知等量变换,自动 gamut 收缩 | 不做插图/渐变图导出 | color-theory.md |
| 取色 extract | 从参考图提取主色+占比+文字色建议 | 不做图像重绘/抠图 | — |
| 角色 roles | bg/text/accent/primary/surface+语义色,附对比度检查 | 不替代排版系统与字体选型 | craft-rules.md |
| 验证 score/contrast/blind | 五维评分卡、WCAG 边界值、色盲三模拟,失败给修复建议 | 不判审美;对比度是必要非充分条件 | color-theory.md |
| 主题 themes/theme | 8 个命名主题包(配色+字体+语气+适用域),一键输出 CSS token 集 | 不生成图像资产 | palettes/themes.json |
| 矩阵 matrix | 全对对比度矩阵 + 最优配对推荐,支持 APCA(WCAG 3 草案感知算法) | APCA 指南仍为草案 | — |
| 数据色 semantic | 色盲安全分类色(明度阶梯+色相均布,内置去盲验证) | 不做热图连续渐变(用 ramp) | — |
| 报告 critique | 五镜报告生成器:机械发现预填,guided 表单+finding ledger | taste 裁决仍需 agent/人 | critique.md |
| 体检 doctor | 部署健康一键诊断(库/主题/档案/工具/引擎) | — | — |
| 反模式 slop + lint_page | 中位数陷阱/紫渐变/平坦明度检出;HTML 交付审计——**任何渐变(线性/径向/锥形)即 P0 不合格: 一律纯色分层** | 不覆盖所有审美失败模式——五镜截图补位 | anti-slop.md |
| 验收 report | 一键 `report` 把对比度/色盲/AI-slop/评分四闸聚合成单一 PASS/FAIL JSON(退出码=裁决),直通裁决回写 | 不替代审美判断——五镜截图仍必做 | critique.md |
| 预览 card / showcase / make_variants | 色板卡+mockup;样张点名;≥2 候选对比页 | 不替代真实环境冒烟测试 | critique.md |
| directions 跨语域方向对比 | 不同语域族整页候选并排,差异铁律(色板不同+标签差≥2),每方向带元数据与选择回传句 | 不替用户裁决——点名权在用户 | curation.md |
| scene showcase 级场景 | `scene --kind wallet/landing/dashboard… --theme` 产出 showcase 手艺的单场景(设备框+证据徽章)作页面起点;内置 AI 默认紫守门 | 场景是起点不是终点——扩展后过闸 | design-techniques.md |
| design-techniques 表现力技法库 | 10 条可组合惊艳技法(颗粒 hero/幽灵序号/跑马灯/粘性堆叠/双色调/非对称网格/悬停揭示…),每条带完整代码;每页挑 3-5 条自由构图 | 构图仍受全机械闸验收 | design-techniques.md |
| scaffold 页面骨架 | `scaffold --theme` 一键产出四幕表现力整页骨架(自动调墨/颗粒/揭示),替换标记内容后过闸即可交付 | 骨架是工艺,内容是你的 | expressive-design.md |
| expressive 表现力语法(惊艳) | 明暗旅程/巨字对微字/颗粒质感/滚动揭示/唯一签名——把过闸变成被记住;仍受全机械闸约束 | expressive-design.md |
| check-image 一键图片验收 | 封面/截图一条命令出色板+四道检查裁决(指纹绑定 JSON) | 只判颜色不判构图 | curation.md |
| evidence 证据卷宗 | 四道机械闸+静态审计(+可选渲染探针)合成一份 PASS/FAIL JSON 与人读验收记录,退出码=裁决 | 是证据不是审美——五镜截图仍要跑 | critique.md |
| tokens 设计令牌表 | `tokens --palette/--theme` 产出全套语义令牌(CSS+JSON):墨色自动调墨,accent 拆图形/文字双档,间距/圆角/动效一并发出,注释即实测对比度 | 令牌是派生的不是钦定的——接线后仍要 report 验收 | curation.md |
| audit 外部页面审计 | `audit page.html --palette` 给已有页面做机械体检:漂移带最近板色替换/禁渐变/紫域大底/对比对带达标修复值/字号下限/AI 默认签名 | 静态范围——外链 CSS 与浏览器实测用渲染探针/evidence 补 | critique.md |
| chartpal 图表色板 | `chartpal --kind categorical/sequential/diverging` 派生图表用色:三色盲模拟区分度下界/单调明度坡/近中性中点,产出标注色样 HTML+JSON | 有序数据用坡不用分类色;超 6 系列先分组 | data-viz.md |
| typescale 字阶 | `typescale --base 16 --ratio 1.25` 产出 CJK 友好模块字阶(12px 硬下限/行高配对/tabular-nums 令牌)=CSS+中英混排样张 | 被钳制的级别如实报告;字阶为层级服务 | cjk-typography.md |
| qc 渲染对账 | `qc shot.png --tokens tokens.json` 把渲染像素对声明令牌机械对账:大底真伪/板外入侵(带面积份额)/指纹绑定裁决;`direct --render evidence.json` 把渲染分区色(probe v2)直接交色彩导演审计 | 静态检查看不见渲染;声明≠实况直到被证明 | render-loop.md |
| typography 排印体系 | `references/typography-system.md` — 中西文 display 级排印法则:排印底座一行生效/字距字号律/行高对比律/眉题·巨标·导语配方/可变字体加载纪律/数字排印;`typescale --fluid` 出流体字阶+排印底座 CSS | 规则即代码不是散文;渐进项自动降级 | cjk-typography.md |
| layout 布局组合 | `references/layout-composition.md` — 12 列底座/跨度词汇表(连续禁重复·4+4+4 每页一次)/不对称三比 7:5·8:4·5:8/间距三级 96-64-40/明暗逐幕翻转/装饰剂量上限;`scaffold --recipe` 一键产出五套参数化整页(EDIT-SPLIT/BLUEPRINT/SWISS-POSTER/EDITORIAL-MAG/DARK-FOUR-ACT) | 配方是起点——替换内容后过闸 | layout-composition.md |
| 动效语法 | `references/motion.md` —— 进入编排(错峰 60-120ms,终态=无动效版像素级实证)/悬停反馈(translateY ≤4px+阴影,150-220ms,禁 scale/rotate)/滚动驱动(仅 @supports 内,基础态=完整功能)/剂量学;audit 有 motion_scale_hover/motion_lag 检查 | 静态截图只验证终态;时序参数来自渲染实验 | motion.md |
| 平台 2026 / 渐进增强 | `references/platform-2026.md` —— Baseline 分级:widely 进默认,newly/limited 必须 `@supports`+回退。anchor positioning 仍被 Firefox 阻断(2026-11)、类型化 attr() 被 Safari 阻断、calc-size() FF/Safari 不支持、masonry 已更名 Grid Lanes、滚动驱动需 @supports、跨文档 VT 渐进;`lint_page` 平台闸执法 | 静态代理;最终以目标浏览器矩阵为准 | platform-2026.md |
| 无障碍 2.2 硬闸 | `references/a11y-2026.md` —— WCAG 2.2 AA 是合规硬基线(WCAG 3 仍草案;APCA 只做建议)。静态判:img alt/:focus-visible/autocomplete/禁粘贴/OTP one-time-code/24px 目标/粘性头 scroll-padding;渲染级(焦点遮挡/对比实测/拖拽替代)出报告 | 硬基线=2.2;APCA 是建议,不能单独作为合规证明 | a11y-2026.md |
| 令牌 / DTCG 2025.10 | `references/tokens-2026.md` —— `tokens` 一次产出 CSS+JSON+`.dtcg.json`(color/dimension/duration/cubicBezier 组、语义别名、`$extensions` 证据);`tokencheck` 校验结构/类型/别名/循环;组件层必须别名引用语义令牌,禁裸 hex | DTCG 2025.10 是稳定契约;Style Dictionary v5 兼容性=待探测 GAP | tokens-2026.md |
| 排印 2026 | `references/typography-2026.md` —— clreq 2026-11 断行/标点规则(草案)、text-autospace/hanging-punctuation、字体度量覆盖防 CLS、CJK 子集化、禁合成 800/900;`lint_page` 排印闸:break-all P2、缺 CJK 回退 P2、正文负字距 P1、@font-face 缺度量 P2 | clreq 是草案,引用标非规范;闸门是静态代理 | typography-2026.md |
| 色彩 2026 | `references/color-2026.md` —— CSS Color 4/5:OKLCH/Oklab、color-mix、relative color;light-dark 需 color-scheme;contrast-color() 仍是 tbd(只增强);display-p3 需 @supports+sRGB 回退;WCAG 2.2 是硬对比基线,APCA 建议(Lc 90/75/15);tokens 输出 color-scheme+OKLCH 伴生 | P3/contrast-color 是渐进;不能作为唯一对比证明 | color-2026.md |
| 布局 2026 | `references/layout-2026.md` —— Grid Lanes(masonry 更名;fit-tolerance)、subgrid 需 @supports 回退、scroll-state/style queries 作增强、块级 align-content(widely 2026-10)、100dvh/100svh 替代 100vh、绝对定位预算;`lint_page` 布局闸执法 | 静态代理;增强缺席时基础布局必须成立 | layout-2026.md |
| 性能 2026 | `references/performance-2026.md` —— CWV 阈值(LCP 2.5s/INP 200ms/CLS 0.1,p75);font-display+度量覆盖+CJK 子集;img width/height+lazy;禁 @import;头部脚本 defer/async;content-visibility 配 contain-intrinsic-size;48KB/400 规则预算 | Lab 是代理;最终看 CrUX field | performance-2026.md |
| MCP server 2025-11-25 | `references/mcp-2026.md` —— `scripts/mcp_server.py`,纯 stdlib stdio server:工具 audit_page/lint_html/tokens/tokencheck/platform_tiers,资源 rubric/platform/tokens;JSON-RPC 2.0,零遥测;全部工具 shell 回同一引擎 | 工具描述不可信;宿主须显式同意;不驻留状态 | mcp-2026.md |
| i18n / CJK 2026 | `references/i18n-2026.md` —— lang 必填;RTL 需 dir=rtl+逻辑属性;中文全角标点(半角只用于代码/数据);clreq 2026-11 断行规则;按 script 配字体栈;竖排;`lint_page` i18n 闸执法 | 静态检查是代理;locale 语感需母语复核 | i18n-2026.md |
| Aesthetic OS(一条命令裁决) | `references/aesthetic-os.md` —— `scripts/aesthetic_os.py page.html [--json]` 跑完整闸链,把发现映射到 8 个加权维度(a11y/color/type/layout/motion/perf/platform/i18n),返回 0-100 + PASS/WARN/FAIL + 修复计划;MCP 工具 `aesthetic_verdict` | 只做机械裁决;审美参考仍是 `docs/demo/showcase.html` 与五镜自审 | aesthetic-os.md |
| 字体美学 | `references/typography-aesthetics.md` —— 字体气质光谱、中西文配对表(每对渲染实证)、假粗禁令(无 @font-face 用 800/900 即 FAIL,宁细勿假粗降级链)、排印戏剧(1.414 甜点比率/巨标三位一体)与 --fonts 资产管线规范 | 卫生学在 cjk-typography.md;这里决定页面的讲究程度 | cjk-typography.md |
| narrate 量化叙事 | `narrate --palette/--theme` 把 report 实测闸门(对比对/色盲模拟/slop 扫描/评分/指纹)转成双语纯数字说明,可直接转发 | 每个数字都可溯源到 report;模板不加形容词 | critique.md |
| 审美参考(从这里开始) | `docs/demo/showcase.html` —— 十幕 showcase 级场景(设备框/证据徽章/真实内容密度/设计过的构图)。**这是设计标尺**:从这一档手艺或 `scene` 起步再设计;新验收的优秀方案持续并入 showcase | 无样张库:照抄任何闸门样张都会产出平庸页面;审美参考是 showcase | critique.md |
| Paper & Ink 三方向 | `references/editorial-direction.md` —— `direction --palette ... --direction editorial|gallery|product` 产出 showcase 级页面:纸 90%/墨/强调 ≤5%,serif display+sans text+mono meta,34em 行长,非对称 12 列,hairline,无卡片/阴影,一处深色幕;editorial=品牌/编辑,gallery=事务所专著,product=产品账本 | 默认即产品:调内容,不调色板角色 | editorial-direction.md |
| 味觉闸 | `references/taste-gate.md` —— `scripts/taste_audit.py page.html [--json] [--strict]` 抓纯白/纯黑、radius>8、box-shadow、居中>3、三等分卡片签名 | 启发式气味测试,不是审美判决;showcase+五镜仍是最终 | taste-gate.md |
| 排印工艺 | `references/typography-craft.md` —— 三方向默认注入 micro-typography:正文 oldstyle 数字 vs 数据列 tabular lining、text-wrap balance(巨标)/pretty(正文)、font-optical-sizing、hanging-punctuation 与 text-spacing-trim 走 @supports | 渐进增强:@supports 项静默降级,基础版式必须独立成立 | typography-craft.md |
| 材质细节 | `references/material-details.md` —— hairline 四档(strong16/line14/soft12/faint10)、纸/面 tint、folio/caption 家具;方向页与 showcase 共用一套线系统 | 线表达结构,阴影永远不 | material-details.md |
| 报告方向 | `references/report-direction.md` —— `direction --direction report` 产出数据/报告页:密集表格+tabular lining、findings 行、平铺条形图、脚注/caption/folio、一处深色结论幕;无卡片/阴影 | 数据页仍守纸/墨/强调≤5%;图表只用 ink/accent 平铺,禁渐变 | report-direction.md |
| 数据可视化 | `references/dataviz-grammar.md` —— `scripts/dataviz.py` 产出确定性 SVG:折线/面积/迷你线/小倍数;末端直标、≤4 条横刻度、一种强调、role=img + title/desc + 数据表回退 | 图形是语法不是装饰:禁双轴/3D/渐变;能直标就不做图例 | dataviz-grammar.md |
| 夜读模式 | `references/night-mode.md` —— `direction --mode dark` 从同一色板派生夜读角色:深暖纸、亮纸墨、强调对深底 ≥4.5:1、结论幕反转为浅纸 | 显式页面,不自动反色:浅色输出字节不变;禁纯黑/纯白 | night-mode.md |
| 打印/PDF | `references/print-ready.md` —— A4 @page、深幕转白+墨线、图/表/finding 不跨页、表头每页重复、隐藏站内 folio、外链附 URL | 打印永远用明色角色(夜读页也是白纸深字);屏幕版式不动 | print-ready.md |
| 移动端节奏 | `references/mobile-rhythm.md` —— 390×844 质量关:44px 触控目标、finding/work 改「编号/标题/值+说明」行式、规格表 fixed 换行、桌面/手机双 SVG、页面无横滚 | 不把 980 宽图缩进 342(字会小到 4px),要按 342 重画 | mobile-rhythm.md |
| 视觉世界引擎 | `references/engine-architecture.md` —— 世界注册表(12 已建,页页可复现)、brief 排序、多样性闸、manifest 复现闸;新增世界必须在 palette/layout/type 三者上不同 | 手写单页只是过渡;成品页必须能由源复现 | engine-architecture.md |
| 素材管线 | `references/asset-pipeline.md` —— `engine/assets.py`:PD/CC0 版权门、焦点裁切、主色/强调取色、统一署名、素材校验;Met Open Access 检索 | 只收公有领域/CC0;每张图必须能答出作者/来源/许可 | asset-pipeline.md |
| 渲染器 0.65 | `references/renderer.md` —— `engine/render.py` 吃 `aesthete.doc/1` JSON,输出完整页面:竖排/横排 hero、图版墙、表格、长文、表单、KPI、色样;世界 token 派生 muted/line,禁渐变/阴影/圆角 | 渲染器只吃内容模型;manifest 是清单,不替代内容 | renderer.md |
| 内容模型草稿 + 微文案 0.75 | `references/scaffold-copy.md` —— `engine/scaffold.py` 把 brief 变成可渲染的 `aesthete.doc/1` 草稿(12 世界结构自动装配,确定性);`engine/microcopy.py` 四条微文案规则(无占位/动词式 CTA/不道歉/可审) | 草稿不替你编事实;图像世界须在 brief 带 ≥3 素材 | scaffold-copy.md |
| 端到端编排 0.76 | `references/build-pipeline.md` —— `engine/cli.py build` 一条命令:brief→选世界(概念卡首名)→scaffold→render→wow/微文案/L1 闸门→`aesthete.build/1` 清单(带 sha 与理由) | 失败即停不产半成品;wow/文案/L1 不过 manifest ok=false 退出码 1 | build-pipeline.md |
| 动效系统 2.0 0.77 | `references/motion-2026.md` —— `engine/motion.py`:时钟 token(180/320/640ms)、reveal(默认可见+IO+滚动兜底)、滚动驱动(`@supports animation-timeline:view()`)、元素级 View Transition(能力检测)、reduced-motion 一等公民;`audit_motion` 六条机械检查 | 动效默认可见是内容不是效果;新 API 必守卫,禁 infinite,>800ms 报 P2 | motion-2026.md |
| 概念卡 + 惊艳闸 0.66 | `references/concept-cards.md` —— `engine/concept.py` 从 brief 出 ≥3 个不同架构的世界卡(色/字/骨架/主视觉/理由);`engine/wow.py` 四条下限:主视觉/签名交互/密度/模块数 | 卡只给方向,选谁由用户;闸是下限不是品味分 | concept-cards.md |
| 语义视觉 diff L2 0.67 | `references/visual-diff.md` —— `scripts/visual_diff.py` 切块算色差+边缘能量,聚区域并分类(整页/配色/字形密度/版式),尺寸变化单列;verdict identical/minor/review/major | 只描述变化不判好坏;截图必须同视口同目录且禁懒加载 | visual-diff.md |
| 成对竞技场 L3 0.68 | `references/arena.md` —— `engine/arena.py`:盲序 A/B、Elo(1200/K32)、多评委投票、一致率;0.74 加静态投票板(手机可投/导出 JSON)+ import 回灌 + calibration 评委一致率 | 审美 ground truth 是用户选择,不是模型自评;票少不看排序 | arena.md |

| 统一 CLI + golden 0.70 | `references/cli.md` —— `engine/cli.py` 七子命令(cards/render/wow/assets/manifest/diff/arena)+退出码约定;`tests/golden/pages.sha` 锁 12 张成品页字节 | golden 锁文件不被意外改,manifest 锁可复现;两道闸缺一不可 | cli.md || 渲染审计 L1 | `references/render-audit.md` —— `scripts/render_audit.py` 用固定 Chromium 渲染,查溢出/字号地板/对比度/渐变/强调面积/圆角阴影/字阶/4px 网格/行长/触控/留白;JSON+基线回退 | L1 是审美地板,不是品味裁决;语义 diff 与校准评委是后续层 | render-audit.md |
| 竞技场校准 0.74 | `references/arena.md` —— `arena.py board/import/calibration`:静态盲选板、导出回灌、评委与多数一致率、争议对排序 | 票只存本机;一致率低是口味信号不是错误 | arena.md |
| L4 修复适配器 0.73 | `references/repair.md` —— `engine/repair.py` 把 L1 发现翻成字面补丁(字号/触控/溢出/渐变/阴影/圆角/懒加载),备份→应用→复检,最多 3 轮 | 只动 CSS 与 img 属性,不删内容;真修复回源,否则下次渲染回退 | repair.md |
| patch 定点修改 | `patch page.html --palette ... [--apply]` 把审计结果变成字面替换对(脏色大底 tint/字号下限/中文负字距/对比对);--apply 字节级备份 .bak 后直修并复检 | 字面补丁只在原文真实存在处生效——其余一律降级 manual 指引 | render-loop.md |
| loop 渲染闭环清单 | `loop page.html --palette ...` 产出可执行评审闭环:渲染前机械预检、整视口逐屏截图三铁律、qc 对账命令、五镜自审、停止条件(最多 5 轮) | 闸门绿≠完成;闭环是工作单元,不是单次渲染 | render-loop.md |
| Visualizer 场景+变体+SVG 重着色 | 10 类真实场景(手机应用/落地页/仪表盘/品牌/字阶/图案/数据图表/商品卡/邮件/编辑页),角色派生+可读性闸门+文字阶梯;--variants N 同场景×N 次色板排列;SVG 槽位清单重着色(按设计自身颜色秩映射,纯黑白保留),--shuffle N 出多排列对比网格 | 场景样张是决策辅助,不是生产 UI | critique.md |
| 学习 house + profile.json | 已验收设计入库;偏好(深浅/黑名单/语域)机读生效 | 学习档案即配置文件,改法见"裁决回写"节 | curation.md |

**非目标**:整页版式架构与字体选型(引擎只提供 `typescale` 字阶、版式配方等有界助手,页面构图与字体选择仍归调用方)、图像资产生成、印刷 CMYK 色域转换——本 skill 主决定的是颜色。

## 六步法

命令变量(先设一次):`SDIR="<本 skill 目录绝对路径>"`,`S="$SDIR/scripts/palette_forge.py"`。

### 第 1 步:命名美学宣言

起一个 **1-2 词的运动名** + 一句话宣言:"药圃手账——陶罐褐、晒干草本绿、桑皮纸米黄,低饱和,像被时间晒过"。宣言包含:
- **语域判定**(镜 0):给谁看/什么场景看/3 秒带走什么;视觉语域与内容领域同域。**用户既有审美档案(如素雅/浅底/留白/大幽灵数字)是最高优先约束,先查再写;隐喻契合救不了语域错配**;
- **参照美学**:"1970s 滑雪小屋:焦橙、牛油果绿、暖棕";
- **明暗架构**:浅底还是深底;文字永远最深/最浅;
- **色彩剂量**:点缀色全页占比 ≤10%,"稀缺即力量";
- **否定清单**:从 `references/anti-slop.md` 挑适用项写进 prompt(推理期否定有效);
- 60-30-10 是**默认脚手架,不是法律**——比例追随 brief。

### 第 2 步:选来源(四条路)

```bash
python "$S" match --brief "儿科临床教学页" --limit 6     # A' brief匹配:自动判语域+档案降权(首选)
python "$S" search --style warm,pastel --no-flags --limit 6   # A 手动过滤
python "$S" harmony --base 780000 --mode complementary --theme light  # B OKLCH 谐和
python "$S" extract reference.png --n 6                  # C 图像取色(需 Pillow)
python "$S" ramp --base 2A9D8F --steps 7                 # D 明度阶梯(图表/热图)
```

A'=自然语言 brief → 语域判定+档案降权+分层排序,**新任务首选**。**空格键迭代的等价物**:换 seed/mode/风格词重掷,生成 ≥2 个候选再往下走。候选多时 `showcase` 出样张点名。

### 第 3 步:角色化,不是色块袋

```bash
python "$S" roles --palette 606C38,283618,FEFAE0,DDA15E,BC6C25 --semantic --css
```

输出 bg/text/accent/primary/surface + 派生语义色(success/warning/error/info),附三组对比度检查,不过关非零退出。要点:最强的色**拥有一块完整区域**,不撒成碎点缀。

### 第 4 步:机械验证(可测量与品味分离)

```bash
python "$S" score --palette ...     # 五维评分卡 /20,P0-P3 发现,<10 分非零退出
python "$S" contrast --fg ... --bg ... [--large]   # 单对核查,失败给修复建议
python "$S" blind --palette ...     # 色盲三模拟;图表/状态色必查
python "$S" slop --palette ...      # AI-slop 签名检出,命中即非零退出
python "$S" matrix --palette ... --method apca --recommend   # 全对矩阵(APCA)+最优配对
python "$S" semantic --count 8 --base 2A9D8F        # 色盲安全分类色(图表/数据可视化)
```

图表另加:只用明度阶梯区分数据(ramp),形状/标注冗余编码,红绿永不作唯一区分。

### 第 5 步:导出 token

```bash
python "$S" export --palette ... --format css|tailwind|json|svg
python "$S" mutate --palette ... --shade -20 --sat +5 --hue 15 --temp +30
```

### 第 6 步:五镜自审(强制闸门)

```bash
python "$S" card --palette ... --name "项目名" --out card.html   # 色板卡+mockup
python "$S" critique --palette ... [--evidence evidence.json] --out report.md   # 五镜报告生成器
python "$S" doctor                                 # 环境体检
python "$SDIR/scripts/lint_page.py" page.html --palette <声明色板> --floor 12   # 交付审计
```

**必须**截图贴进对话,按 `references/critique.md` **五镜头**逐镜裁决(意图语域→构成→信息→色彩→文字):每条 PASS/FAIL 指向具体元素+引用原则+证据;FAIL 未修不交付;修复有界。HTML 交付前必跑 lint_page。

闸门链:

| 步骤 | 工具 | 把什么 |
|---|---|---|
| 1 色板 | `score` | 五维+档案违例 |
| 2 构建 | 任意 | — |
| 3 HTML 纪律 | `lint_page` | 漂移/黑名单/字号/剂量/a11y/性能/动效/平台/a11y2.2 |
| 4 渲染证据 | `render_probe.js` + `lint_page --render` | 主题/剂量/对比/字号实测 |
| 5 候选 | `make_variants` | ≥2 候选对比页 |
| 6 五镜截图 | 人+agent | 视线顺序/密度/构图 |

渲染探针降级路径:无浏览器工具时跳过步骤 4,以截图五镜为最低门槛,并在交付说明中注明"渲染实测未跑"。

用户否决时先做**尸检**(失败模式写回 critique.md)再重设计。正式交付按用户所在环境的验收流程执行。

## 裁决回写与自定义

- **已验收设计入库**:`python "$S" house --name "项目定稿" --hexes ... --from-proj 项目名` —— 进库并自动加权,match 优先推荐。
- **自定义语域**:编辑 `profile.json` 的 `registers`(键=语域名,值含 theme/style_tags/accent_max_area),`match --register` 即可用;新领域 = 加词条,不是改代码。
- **自检**:`python "$S" selftest` —— WCAG 边界值/OKLCH 往返/slop 签名全量自检,非零退出 = 引擎不可信。

## 参考文档(30 秒路由)

| 任务 | 去哪 |
|---|---|
| 写否定清单/识别 AI 味 | anti-slop.md(黑名单表+模板) |
| 自审一张页面 | critique.md(五镜+裁决输出格式) |
| 查谐和规则/对比度公式/色彩语义 | color-theory.md |
| 快速找某条法则 | craft-rules.md(法则卡) |
| 扩库/理解选板方法论 | curation.md |
| 再收割 the source site 数据 | harvest-playbook.md(含 5 个实测坑) |

| 文件 | 内容 |
|---|---|
| `references/critique.md` | 五镜头审核法+命名失败模式+尸检档案 |
| `references/craft-rules.md` | 配色法则卡(五镜审核的速查面) |
| `references/color-theory.md` | 谐和规则/OKLCH/明度架构/60-30-10/WCAG 公式/色彩语义 |
| `references/anti-slop.md` | AI-slop 黑名单与证据链 |
| `references/curation.md` | 选板方法论细则+扩库流水线 |
| `references/harvest-playbook.md` | 源站数据收割配方(5 个实测坑) |

## 选板方法论

三层过滤:①人群信号(源站官方榜单+点赞分层+跨页重复)②客观质量门(只拦客观坏:平坦明度/无可读对拒;色盲碰撞/slop 打旗)③使用时上下文自审(最终裁决)。**没有人能先验知道"好看"**——库负责起跑线,裁决在上下文。细则见 `references/curation.md`。
