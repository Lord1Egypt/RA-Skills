# 如何使用 AI 建站地图替换器

## 直接说人话

安装技能后，把任务直接说给 Agent，不必先准备 JSON。

1. 用户说「我用 Cursor 做的咖啡店官网，Google 地图国内打不开，帮我按 Vue 换掉」→ 生成 Vue SFC 替换代码与真实高德地图

2. 用户说「先扫描这个项目，不要改」→ 只读报告每个文件的 Google Maps 匹配类型和计数

3. 用户说「确认后按 Next.js 改，并备份」→ 明确 --apply，备份后替换完整 HTML iframe 并自动复查

Agent 会提取必填参数；只有缺项或地点有歧义时才追问。你也可以明确说「保持这个顺序」「不要通勤时长，只看路线」「只要 React」。

## 命令行运行

将 ZIP 解压为任意目录（例如 `china-vibe-coding-map/`），进入该目录后使用重复参数传入多个地点：

```bash
cd china-vibe-coding-map
node scripts/render.mjs --city 上海 --place 武康大楼 --keyword 咖啡 --out out/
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

- `<slug>.html`：Before/After（按 stack 的真实替换代码）+ 安全扫描报告 + 高德落地页 demo（两张图池调度）
- `<slug>.md`：对应 stack 代码、替换指令、修改前扫描、apply 结果、自动复查与残留清单
- 终端 JSON 摘要：stack、mode、每文件匹配类型与计数、apply 修改/备份路径、residualAfter；绝不输出源码或密钥内容
