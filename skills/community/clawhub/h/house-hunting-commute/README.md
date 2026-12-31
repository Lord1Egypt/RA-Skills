# 租房通勤对比分析（house-hunting-commute）

> 输入 2-4 个意向小区和公司地址，生成多类别周边检索通勤对比页，并保存你自己的评分与备注。

- 分类：本地生活 · 租房
- 版本：2.1.0
- 地图能力：内置高德嵌入地图工具集（`scripts/mapkit/`，自包含，免 Key 免 SDK）
- 安装后可直接用自然语言触发，无需预装其他地图技能

## 安装

```bash
# ClawHub / OpenClaw（安装到当前目录的 ./skills）
openclaw skills install @publisher/house-hunting-commute
# 或使用 clawhub install @publisher/house-hunting-commute

# Claude Code
mkdir -p ~/.claude/skills/house-hunting-commute
cp -R . ~/.claude/skills/house-hunting-commute/

# Qoder
mkdir -p ~/.qoder/skills/house-hunting-commute
cp -R . ~/.qoder/skills/house-hunting-commute/

# ZIP 根目录直接是技能文件；解压后整个目录就是可安装的技能目录
```

## 依赖

- Node.js 22+（内置 WebSocket 用于真实坐标拾取）
- 本机 Chrome / Chromium：自动探测 macOS、Windows、Linux；也可用 `AMAP_BROWSER` 指定路径
- 地图能力：已内置在 `scripts/mapkit/`（MIT），无需安装其他技能或外部依赖
- 无需高德 API Key、无需引入 SDK

## 文件

```
house-hunting-commute/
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

> 北京国贸上班，望京新城和天通苑怎么选，帮我对比通勤，再看看地铁和商超

也可以进入技能目录运行示例或自然参数：

```bash
cd house-hunting-commute
node scripts/render.mjs --city 北京 --workplace 国贸 --community "望京新城|望京商圈、14号线" --community "天通苑|5号线" --mode bus --out out/
```

终端 JSON 摘要包含真实落点、地图校验结果与输出文件。字段契约见 `SKILL.md`，排错见 `references/map-rules.md`。
