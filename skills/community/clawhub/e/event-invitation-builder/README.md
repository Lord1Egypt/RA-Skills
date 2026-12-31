# 电子邀请函生成器（event-invitation-builder）

> 婚礼 / 沙龙 / 展会电子邀请函：单页网页自带会场高德定位与步行/公交/驾车导航。

- 分类：本地生活 · 活动
- 版本：2.1.0
- 地图能力：内置高德嵌入地图工具集（`scripts/mapkit/`，自包含，免 Key 免 SDK）
- 安装后可直接用自然语言触发，无需预装其他地图技能

## 安装

```bash
# ClawHub / OpenClaw（安装到当前目录的 ./skills）
openclaw skills install @publisher/event-invitation-builder
# 或使用 clawhub install @publisher/event-invitation-builder

# Claude Code
mkdir -p ~/.claude/skills/event-invitation-builder
cp -R . ~/.claude/skills/event-invitation-builder/

# Qoder
mkdir -p ~/.qoder/skills/event-invitation-builder
cp -R . ~/.qoder/skills/event-invitation-builder/

# ZIP 根目录直接是技能文件；解压后整个目录就是可安装的技能目录
```

## 依赖

- Node.js 22+（内置 WebSocket 用于真实坐标拾取）
- 本机 Chrome / Chromium：自动探测 macOS、Windows、Linux；也可用 `AMAP_BROWSER` 指定路径
- 地图能力：已内置在 `scripts/mapkit/`（MIT），无需安装其他技能或外部依赖
- 无需高德 API Key、无需引入 SDK

## 文件

```
event-invitation-builder/
├── SKILL.md               # 技能主文件（frontmatter + 工作流 + 内置地图能力规则）
├── README.md              # 本文件
├── HOW_TO_USE.md          # 自然语言示例与命令行用法
├── references/
│   ├── map-rules.md       # 地图端点与池调度规则
│   ├── platforms.md       # 各平台接入与失败恢复
│   └── troubleshooting.md # 常见故障排查
├── evals/
│   └── evals.json         # 自然语言提示词与自动断言
├── sample_input.json      # 可运行的示例输入
├── expected_output.json   # 预期产物与校验项（测试用）
├── assets/
│   └── icon.jpg           # 1024×1024 图标（仅上架展示，不参与运行）
└── scripts/
    ├── render.mjs         # 渲染脚本（取坐标 → 生成 URL → 实测 → 写 HTML 等产物）
    ├── mapkit.mjs         # 内置地图工具层（调 scripts/mapkit/ 下的脚本）
    ├── page-kit.mjs       # 页面公共套件（设计基底、地图容器、视口池调度、页脚）
    ├── input-kit.mjs      # 命令行参数入口
    ├── route-kit.mjs     # 排序、距离与分段路线
    └── mapkit/            # 内置高德嵌入地图工具集（get-poi.js / build-embed.js / build-pool.js / check-embed.js + LICENSE + NOTICE.md）
```

## 快速开始

安装后直接说：

> 帮我做个婚礼邀请函，12 月 27 日上海和平饭店

也可以进入技能目录运行示例或自然参数：

```bash
cd event-invitation-builder
node scripts/render.mjs --city 上海 --title "林知夏 & 周予安" --date "2026-12-27" --venue 和平饭店 --time "18:30 仪式" --out out/
```

终端 JSON 摘要包含真实落点、地图校验结果与输出文件。字段契约见 `SKILL.md`，排错见 `references/map-rules.md`。
