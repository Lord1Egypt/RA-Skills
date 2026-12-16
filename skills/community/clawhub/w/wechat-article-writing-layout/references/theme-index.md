# 主题索引与选择决策表

本表是主题信息的**单一来源**。工作流第 1 步据此向用户展示选项，第 2 步据"组件库文件"列读取对应库，下划线标记时据"正文下划线 CSS"列取值。

每个主题的**英文标识**（用于产物命名 `{中文名}({标识}).html`、Agent 引用）= "组件库文件"列去掉 `theme-` 前缀与 `.md` 后缀。展示给用户仍用中文名。

## 已注册主题

| 主题 | 主色 | 适用场景 | 组件库文件 | 正文下划线 CSS |
|------|------|---------|-----------|---------------|
| 摸鱼绿 | `#059669` emerald | 教程、测评、清单、工具盘点（卡片丰富、信息密度高，默认推荐） | `references/theme-moyu-green.md` | `border-bottom:2px solid #A7F3D0;font-weight:600;` |
| 红白色系 | `#DC2626` 正红 | 深度分析、观点、力量感话题（经典编辑风，编号章节+引言卡+签名区，红色克制点睛） | `references/theme-red-white.md` | `border-bottom:2px solid #FECACA;font-weight:600;` |
| 石墨极简风 | `#52525B` 石墨灰 | 设计、科技评论、专业观点、高端品牌（极简克制、留白理性、全灰阶） | `references/theme-graphite-minimal.md` | `border-bottom:2px solid #52525B;font-weight:600;` |
| 留白禅意风 | `#4A5D52` 墨绿 | 禅意冥想、极简生活、深度随笔、艺术留白（呼吸感最强） | `references/theme-zen-whitespace.md` | `border-bottom:1.5px solid #B5C8BC;font-weight:500;` |
| 摸鱼票据风 | `#059669` emerald | 测评、工具对比、创意评测（票据/门票视觉隐喻，星级评分+编号+硬阴影卡片） | `references/theme-moyu-ticket.md` | `border-bottom:2px solid #A7F3D0;font-weight:600;` |
| 橄榄手记 | `#1e1f23` 墨黑（配橙 `#ed7b2f`） | 内刊手记、深度评测、案例复盘、系统性说明文档（编辑部内刊质感，分节形式多样，信息密度偏高） | `references/theme-olive-journal.md` | `border-bottom:2px solid #ed7b2f;font-weight:600;` |
| 科技蓝白风 | `#2563EB` 科技蓝 | AI 科技、SaaS 产品、工具教程、数据报告、专业方法论（蓝白清爽、模块化信息卡、理性可信） | `references/theme-tech-blue-white.md` | `border-bottom:2px solid #BFDBFE;font-weight:600;` |
| 小红书种草风 | `#FF2442` 小红书红 | 好物推荐、消费种草、生活方式、品牌新品、探店合集（轻快醒目、标签感强、行动引导明确） | `references/theme-xhs-seeding.md` | `border-bottom:2px solid #FFD1DC;font-weight:600;` |
| 餐饮线描促销风 | `#FFD84D` 鹅黄（配红 `#F45B69`） | 餐饮开业、美食上新、门店活动、会员充值、节日促销（手绘线框、贴纸标签、价格锚点、长图海报感） | `references/theme-food-line-promo.md` | `border-bottom:3px solid #FFD84D;font-weight:700;` |
| 电子简报新闻风 | `#6D4DFF` 紫色 | 新闻简报、早报日报、行业资讯、财经头条、趋势报告（紫色城市封面、编号新闻流、财经资讯卡、订阅二维码） | `references/theme-digital-briefing.md` | `border-bottom:2px solid #12C7C0;font-weight:700;` |
| 校园安全蓝风 | `#4AAFE8` 安全蓝 | 校园安全、安全宣传、教育科普、家校通知、防溺水提醒（浅蓝清爽、丝带标题、规则清单、家校提示） | `references/theme-campus-safety-blue.md` | `border-bottom:2px solid #84D7FF;font-weight:700;` |
| 蓝色科技专题风 | `#1F7CCF` 科技蓝 | 科技专题、产业观察、智能制造、创新报道、企业科技宣传（几何弧形、蓝色栏目条、模块化图文卡） | `references/theme-blue-tech-feature.md` | `border-bottom:2px solid #F4C542;font-weight:700;` |
| 田园活动手账风 | `#E8B08E` 暖橙 | 田园活动、亲子采摘、文旅推广、节日活动、生活方式记录（米色田园、花草线条、暖色标签、照片拼贴） | `references/theme-pastoral-event-journal.md` | `border-bottom:2px solid #F4D3B5;font-weight:700;` |
| 企业年度总结风 | `#6BA8B9` 青蓝 | 年度总结、会议复盘、企业报告、工作汇报、项目总结（青蓝企业总结、编号章节、报告卡片、模板说明） | `references/theme-corporate-summary-meeting.md` | `border-bottom:2px solid #F2C94C;font-weight:700;` |
| 女性成长杂志风 | `#C08497` 玫瑰豆沙 | 女性成长、职业规划、情绪复盘、读书笔记、生活方式专栏（杂志感、温柔有力量、叙事与清单兼容） | `references/theme-female-growth-magazine.md` | `border-bottom:2px solid #F3C6D3;font-weight:600;` |

## 选择建议

- 用户已指定主题就直接使用；未指定时推荐一套，分步创作与草稿确认合并，不重复询问；用户要看全部时再展示完整列表。
- 全自动请求直接选择最契合主题，简要说明理由。
- 同一篇文章只用一套主题，不混搭。

## 下划线色值的权威性

正文关键词下划线一律用上表"正文下划线 CSS"列的值。组件库里可能有浅色下划线变体，那是可选样式；**正文关键词标记以本表为单一权威来源**，避免双轨。

## 新主题登记流程

默认在当前任务的主题库副本中操作，不修改已安装Skill。

1. 把主题组件库写入 `references/theme-{英文标识}.md`（格式要求见 references/theme-generator.md）。
2. 在上表登记一行；首个/最常用主题放第一行作为默认推荐。
3. 跑 `python3 scripts/component_lint.py .` 确认 0 ERROR。

> 用户想要全新风格时，可走 `references/theme-generator.md` 的自定义主题生成流程：按偏好/参考图生成区块库（预览存 `assets/theme-previews/`），确认后转标准主题库并按上面流程登记。
