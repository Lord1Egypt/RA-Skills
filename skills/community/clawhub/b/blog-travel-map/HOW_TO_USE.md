# 如何使用 博客游记地图嵌入器

## 直接说人话

安装技能后，把任务直接说给 Agent，不必先准备 JSON。

1. 用户说「我 Hugo 博客要写篇青岛一日游，帮我放张路线地图」→ 产出 preview.html + snippets/amap-embed.html（shortcode）+ 其它平台片段 + 指南

Agent 会提取必填参数；只有缺项或地点有歧义时才追问。你也可以明确说「保持这个顺序」「不要通勤时长，只看路线」「只要 React」。

## 命令行运行

将 ZIP 解压为任意目录（例如 `blog-travel-map/`），进入该目录后使用重复参数传入多个地点：

```bash
cd blog-travel-map
node scripts/render.mjs --city 青岛 --point 栈桥景区 --point 八大关 --point 五四广场 --mode walk --out out/
```

列表参数的格式：

- `--point "断桥残雪|白堤起点" --point "曲院风荷|夏日赏荷"`
- `--stop "洒金桥|肉丸胡辣汤、甑糕" --stop "回民街|腊牛肉夹馍"`
- `--community "望京新城|望京商圈、14 号线" --community "天通苑|5 号线"`

复杂时间线、数组或已有数据使用 `--input input.json`，字段见 `sample_input.json`。

## 交付前检查

1. 核对终端里的「用户写的名字 → 实际 POI 名 + 地址」，落点不对就换更精确的地点名。
2. 打开 HTML，逐张滚动或悬停地图，确认底图真的渲染。
3. 核对站点顺序、日期、联系方式等用户字段；不确定的事实不要补写。
4. 把 HTML / Markdown / 代码片段路径交给用户；公众号、小红书、Notion 等净化 HTML 的平台改用静态图 + 跳转链接。

## 常见问题

- **坐标拾取失败**：安装 Node.js 22+ 与 Chrome/Chromium，或用 `AMAP_BROWSER` 指定浏览器路径。详细规则见 `references/map-rules.md`。
- **地图 URL 校验失败**：按错误信息重跑，不要手改 URL 或绕过 `--check`。
- **多张地图不显示**：脚本已做池调度，同屏最多 2 张带 src；滚动或悬停会激活地图。
- **想改地图**：打开页面里的高德嵌入地图生成工具链接。

## 产物

- `preview.html`：文章预览页（含高德路线地图 + 途经点 + 各平台片段摘要）
- `snippets/AmapEmbed.astro`：Astro 组件
- `snippets/amap-embed.html`：Hugo shortcode（放 layouts/shortcodes/）
- `snippets/hexo-amap.md`：Hexo 写法（原生 iframe 与可选 hexo-tag-iframe 插件）
- `snippets/AmapEmbed.vue`：VitePress 组件（含注册说明）
- `snippets/notion.md`：Notion 静态路线卡片（全部站点列表 + 逐站导航链接）
- `snippets/obsidian.md`：Obsidian 内联 HTML 方案
- `<slug>.md`：接入指南
