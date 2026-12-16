# typography-2026.md — clreq 2026-11 + 现代字体工程

> 何时读我:做中文排版、字体加载、换行/标点处理,或 `lint_page.py` 报「排印 2026」时。
> 最短路径:3 秒表 → 闸门 → 配方 → 出处。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 3 秒表

- **clreq 2026-11-04 Group Note Draft**(仍在 Note track,引用时必须标注“草案/非规范性”):行首禁闭标点、行尾禁开标点;省略号/双破折号不跨行;连续两个省略号占四字宽且单独成行;竖排西文旋转 90°,与汉字间距 ≤1/4 字宽;大陆/港台标点宽度不同,locale 级 token。
- **CSS 排印**:`text-autospace`(2025-11 新增)、`hanging-punctuation`(2026-05 新增)、`lh`/`cap` 单位;**`text-spacing-trim` 渐进**,不要当唯一实现。
- **字体工程**:`size-adjust` / `ascent-override` / `descent-override` 防 CLS;`unicode-range` 子集化;`font-display:swap`;关键子集 `preload`;可变字体 + `font-optical-sizing:auto`。
- **禁合成粗体**:无 `@font-face` 时不要 800/900(系统字体只有有限字重);宁 700 也不假粗。

## 闸门(lint_page 0.44)

| 规则 | 级别 | 说明 |
|---|---|---|
| `word-break:break-all` | P2 | 破坏 CJK 断行(clreq 6.1.1);改 `normal`/`keep-all` |
| zh 页字面 `font-family` 缺 CJK 回退族 | P2 | PingFang/Noto SC/YaHei/Source Han/Songti/system-ui 至少一个 |
| 正文级(body/p/li/main/article)负字距 | P1 | CJK 负字距破坏字面;只许 display 级 |
| `@font-face` 缺 metric override | P2 | CLS 风险;至少 `size-adjust` 或 `ascent-override` |

## 配方

- 标题:`text-wrap:balance`;正文:`text-wrap:pretty`(渐进,不依赖)。
- 悬挂标点:`@supports (hanging-punctuation:first){p{hanging-punctuation:first last}}`。
- 中西混排:优先 `text-autospace:normal`;不手打空格;间距不超过 1/4 汉字宽。
- 字距:display 用 `--track-display:-0.011em`;正文 0(palt 收标点)。
- 字体加载:CJK 子集按 unicode-range 拆 2-3 包;关键包 preload;`font-display:swap`;度量覆盖对齐系统回退。

## 出处

W3C clreq(2026-11-04 Group Note Draft);Baseline release notes(text-autospace 2025-11、hanging-punctuation 2026-05);web.dev Core Web Vitals(CLS ≤0.1,p75)。
