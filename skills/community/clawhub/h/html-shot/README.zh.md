# html-shot

> 把 HTML、SVG 或网页渲染成 PNG，并生成 favicon 与应用图标集。

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/rockbenben/aishort-skills/blob/main/LICENSE) [![365 开源计划 #030](https://img.shields.io/badge/365%20%E5%BC%80%E6%BA%90%E8%AE%A1%E5%88%92-%23030-1f6feb)](https://github.com/rockbenben/365opensource)

[English](README.md)

![html-shot 把 HTML 设计渲染成图片](https://raw.githubusercontent.com/rockbenben/aishort-skills/main/assets/html-shot/hero.zh.png)

用 `clawhub install html-shot` 安装或复制完整技能。支持 Windows、macOS 和 glibc Linux，需 Node ≥20.9。在技能目录运行 `npm ci`，用 HTML_SHOT_EXECUTABLE 指向可信 Chromium，或运行 `node node_modules/playwright/cli.js install chromium`。

在项目中把 SKILL_DIR 设为安装目录。使用独立素材目录，页面脚本可以读取服务目录内的文件并联网。参见[信任边界](references/security.md)。

```sh
node "$SKILL_DIR/render.mjs" card.html preview.png --offline
node "$SKILL_DIR/icons.mjs" mark.svg public --preset web
```

对于逐尺寸设计的 Windows 图标，重复传入 `--ico-frame 尺寸=图稿` 即可生成指定 ICO 帧，无需在每个项目中维护独立生成脚本。

按需求选择[版式模板](references/templates.md)、[截图模式](references/cli.md)或[图标预设](references/icons.md)。先创建输出目录，[检查成品](references/inspect.md)后再替换原件。交互操作和登录页面使用浏览器会话。
