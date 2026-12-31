> 何时读我:第一次用本 skill,或想快速确认「某场景归不归它管、怎么走」时。
> 最短路径:按问题找答案→细节沿引用去对应 reference。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

# 常见问题 FAQ

> 三条前提:① 主决定是颜色,不是整站设计;② 已有品牌色是硬约束,不改;③ 六步法与五镜审核不可跳过。

## 边界与适用

**Q1 已有品牌色/品牌规范,要不要「改板」?**
不改。`brief is law`:品牌色是硬约束。把既定色值喂给 `roles` / `contrast` / `score` 做校验,只修可读性与层级(调墨色明度、换配角、限面积),不动品牌主色。

**Q2 排版、字体、布局归本 skill 管吗?**
主决定是颜色。`typescale`、版式配方、`typography-system.md` / `layout-2026.md` 是有界助手;整页版式架构与字体选型仍由调用方决定。

**Q3 纯文字排版、翻译润色、文案写作要用它吗?**
不用——frontmatter 已写 `Skip when`。它是配色与前端美学闸门,不做这些。

**Q4 为什么不能直接写几个 hex?**
铁律 1「No bare palette writing」:每一步颜色决策都走六步法,产出必须过四道机械闸(对比度、三色盲模拟、AI-slop 检测、五维评分)。

## 选板与主题

**Q5 `--palette auto` / 自动选板怎么定?**
`palette.resolve`:显式 `--palette`/`--theme` 优先;否则自动选板(在役主题池 `theme:<id>` + 逐世界推荐名单 + brief 色调/关键词 + 明净度评分)。`--theme auto` / 情绪路由优先常用主题,弃用主题出局。

**Q6 被标「弃用」的主题还能用吗?**
能。`--theme <id>` 点名仍可解析;弃用只让它退出自动选板。

**Q7 想加主题 / 加色板?**
主题见 `theme-forge.md`(锻造 + `themes --check` 多样性闸);色板见 `curation.md`(三层过滤 + 客观门)。

## 验证与裁决

**Q8 对比度不过怎么办?**
`contrast fg bg` 定位 → `roles` 看角色是否有可调空间 → 调墨色明度或降强调彩度;仍不过就换板,不要靠加粗或加大字号硬凑。

**Q9 五镜审核能跳过吗?**
不能(铁律 1 / 铁律 4「有界验证」):完整实现 → 一次批量审核 → 一轮批量修复 → 至多一轮确认 → 停。

**Q10 裁决写回是什么?**
每次 accept/reject 进 `profile.json`(偏好)与 `critique.md`(尸检),下次自动避坑,跨会话不丢。

## 安装与运行

**Q11 国内怎么安装?**
SkillHub 站(主发布通道):https://skillhub.cn/skills/aesthete-agent —— `skillhub install aesthete-agent`,或在页面点「安装到本地 Agent」。引擎纯标准库,离线可跑,零密钥零遥测。

**Q12 MCP 怎么接?**
`uvx aesthete-agent-mcp`(PyPI,自包含 wheel)或 `python mcp/server.py`(stdio);完整工具表见 `mcp/README.md`(21 个工具)。

**Q13 支持哪些输出?**
`export --fmt css|tailwind|json|svg|w3c|context`;`tokens` 输出全量语义令牌;主题包用 `--theme`。
