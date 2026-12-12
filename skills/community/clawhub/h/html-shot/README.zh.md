# html-shot

> 把 HTML、SVG 或网页渲染成 PNG，并生成 favicon 与应用图标集。

[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/rockbenben/aishort-skills/blob/main/LICENSE) [![365 开源计划 #030](https://img.shields.io/badge/365%20%E5%BC%80%E6%BA%90%E8%AE%A1%E5%88%92-%23030-1f6feb)](https://github.com/rockbenben/365opensource)

[English](README.md)

![html-shot 把 HTML 设计渲染成图片](https://raw.githubusercontent.com/rockbenben/aishort-skills/main/assets/html-shot/hero.zh.png)

> [!TIP]
> Chromium 在本机渲染本地文件。页面脚本会执行，默认可以向外部发起请求。使用可信输入，素材全部位于本地时可用 `--offline` 渲染。

## 安装

按你使用的 agent / CLI 任选其一：

```bash
# ClawHub / OpenClaw
clawhub install html-shot

# skills.sh（Vercel skills CLI —— 适用于 Claude Code、Cursor 等）
npx skills@1.8.1 add rockbenben/aishort-skills --skill html-shot
```

`--skill html-shot` 只安装这个技能。示例选择安装器版本 1.8.1；更新版本前先核对该安装器的变更。这只选择安装器版本，技能内容仍来自源仓库，不代表技能代码也固定到某个提交。

或手动安装 —— clone 本仓库，把 `skills/html-shot/` 目录拷贝（或软链）进你的 agent 读取的
skills 目录即可，只要是一个名为 `html-shot` 的目录，具体路径按你的 agent 文档来。

## 会碰哪些东西

范围就这么多：它在本地跑 `node`，读取你指定的输入文件，写出你指定的输出图片，不需要任何凭据。

- **读取你指定的输入文件**，**把输出图片写到你指定的位置**。渲染本地文件时还会提供该文件所在
  目录，以及最近一层项目的 `public/` 目录（或你显式指定的 `--base`）—— 你项目里的其他内容一概不碰。
- **对 127.0.0.1 启动 Chromium**：本地文件走一次性的临时服务，远程输入则直接访问你给的 URL。
- **不碰其他技能**，不读别的技能的文件，不装开机自启项，不建定时任务，不起后台服务。工作文件只留在
  你选的目录里，跨会话不会被记住。

## 支持范围

| 维度 | 支持 |
| --- | --- |
| 运行环境 | Node.js ≥ 20.9，Windows / macOS / glibc Linux。不支持 Alpine/musl：Playwright 没有 musl 版 Chromium，`node:*-alpine` 镜像会在启动浏览器时失败。 |
| 浏览器 | Playwright 下载的 Chromium，或用 `--executable` / `--channel chrome` 指定本机已有的浏览器 |
| 输入 | 本地 HTML 与 SVG、`file://` URL、`http(s)` URL |
| 输出 | PNG、JPEG、WebP，以及 `.ico`、`.icns`、apple-touch 与 PWA 图标集 |
| 字体 | 不打包字体 —— 使用系统字体和页面自己加载的 Web 字体；中文与 emoji 需要系统已装好 |
| 依赖 | `sharp` ≥ 0.35.5、`png2icons`、Playwright —— `npm ci` 会装好 |

## 能做什么

- 把 HTML 设计、SVG 或在线页面渲染成 PNG、JPEG、WebP —— GitHub 仓库社交预览图、徽章、单个元素或整页长图。
- `--transparent` 去掉浏览器的白底；`inspect.mjs` 检查的是真实像素是否透明，而不只是有没有 alpha 通道。
- `--dpr` 决定输出密度，`--scale` 决定渲染超采样；输出像素 = CSS 尺寸 × `--dpr`。
- favicon、PWA、Next、Electron、Tauri 图标集，附各自需要的 `.ico`、`.icns`、apple-touch 与 manifest 片段。
- SVG 栅格化时用根元素的 width/height 补全缺失或非法的 `viewBox`，而不是渲染出一张空图。
- 默认情况下，资源缺失或页面报错会标记渲染不完整。使用图片前先核对退出码和诊断图片路径。

## 什么时候不要用这个技能

- 需要操作页面或查看登录态时使用用户的浏览器。从可信页面导出截图文件时，可以直接使用默认 PNG 格式和页面测得的尺寸。
- 制作社交预览图时可渲染现有设计，也可改用[起始模板](references/templates.md)。只有任务依赖某份找不到的设计稿时，才需要用户提供来源。
- 修改已有的位图（裁剪、修图、格式转换）—— 用图像编辑器。
- 从数据生成图表或示意图 —— 用图表工具，需要图片时再把结果渲染出来。

## 快速开始

技能装进任何支持技能的代理 —— ClawHub、OpenClaw、Claude Code、Cursor —— 之后直接说你要什么：

```text
把 card.html 渲染成 1280×640 的 PNG，用作 GitHub 仓库的 Social preview
把这个 logo 设成 favicon 和 PWA 图标集：logo.svg
```

想自己跑 CLI，先在技能目录里装一次依赖：

```bash
npm ci
node node_modules/playwright/cli.js install chromium
node render.mjs template.example.html card.png
```

```
✔ card.png  1280×640  png
```

到仓库的 **Settings → Social preview** 上传 `card.png`，文件需小于 1 MB。[GitHub 文档](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview)

分栏卡、前后对比卡、透明徽章和应用图标见[起始模板](references/templates.md)。

## 常用参数

| 参数 | 作用 |
| --- | --- |
| `--selector CSS` | 截取单个元素，而不是 body |
| `--full` | 截取整页滚动内容 |
| `--dpr N` | 输出密度，默认 1；输出像素 = CSS 尺寸 × dpr |
| `--scale N` | 渲染超采样，默认 2；不改变最终尺寸 |
| `--transparent` | 去掉浏览器的白底 |
| `--palette`、`--colors N` | indexed PNG，最多 256 色；`--colors` 取 2/4/16/256（隐含 `--palette`）—— 有损 |
| `--wait-for CSS` | 等一个就绪标记，而不是固定睡眠 |
| `--offline` | 除发往本次渲染本地服务的请求外，一律拒绝 |
| `--timeout MS`、`--max-pixels N` | 拦住失控的截图；默认 60 秒 / 6400 万像素 |
| `--executable PATH`、`--channel NAME` | 使用已经装好的浏览器 |

完整参数见 [references/cli.md](references/cli.md) · 图标预设见 [references/icons.md](references/icons.md) · 起始模板见 [references/templates.md](references/templates.md) · 信任边界见 [references/security.md](references/security.md)

## 边界与限制

- 渲染器会执行页面里的 JavaScript —— 把输入当成你信任的代码，而不是需要沙箱的数据。
- 字体不打包，系统没有的中文或 emoji 字形会变成空框。
- 主图分辨率低于平台要求时直接失败，不会悄悄写一个按源尺寸的小文件却顶着平台尺寸的文件名；要保留尺寸就传 `--allow-upscale`，细节不会因此回来。
- 不承诺在另一台机器上像素完全一致：字体与光栅器都不同。
- `--offline` 只在浏览器上下文里拦请求，不是防火墙，也不是沙箱。

## 测试

```bash
npm test
npm run test:integration
```

用 `HTML_SHOT_EXECUTABLE` 可以指定本机已有的浏览器。需要创建符号链接的用例，在系统禁止建链接时会跳过，因此测试全绿不代表这些路径已覆盖。

## 关于 365 开源计划

[365 开源计划](https://github.com/rockbenben/365opensource) 的第 **#030** 个项目——一个人 + AI，一年 300+ 个开源项目。

[提交你的需求 →](https://365.aishort.top/) · [Discord](https://discord.gg/PZTQfJ4GjX) · [Telegram](https://t.me/aishort_top)
