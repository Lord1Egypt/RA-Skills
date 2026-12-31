# 如何使用 官网联系我们组件生成器

## 直接说人话

安装技能后，把任务直接说给 Agent，不必先准备 JSON。

1. 用户说「给我官网做个联系我们区块，地址是杭州黄龙国际中心，只要 React 和 Tailwind」→ 产出 preview.html + ContactMap.tsx + 集成说明，不要求 HTML 片段

Agent 会提取必填参数；只有缺项或地点有歧义时才追问。你也可以明确说「保持这个顺序」「不要通勤时长，只看路线」「只要 React」。

## 命令行运行

将 ZIP 解压为任意目录（例如 `contact-page-builder/`），进入该目录后使用重复参数传入多个地点：

```bash
cd contact-page-builder
node scripts/render.mjs --city 杭州 --company 纸间工作室 --address 黄龙国际中心 --stacks html,tailwind,react --out out/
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

- `preview.html`：联系我们区块的真实预览（左侧联系信息 + 右侧高德地图 iframe）
- `snippets/contact.html`：语义化 HTML + 内联 CSS 片段
- `snippets/contact.tailwind.html`：Tailwind 类名版本片段
- `snippets/ContactMap.tsx`：React/TSX 组件（依赖 Tailwind CSS，props 可改）
- `<slug>.md`：集成说明与替换清单
