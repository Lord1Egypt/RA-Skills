# HPPT｜把想法变成可离线演示的 HTML 幻灯片

[下载安装包](https://github.com/kevinluosl/HPPT/releases/latest/download/html-ppt.zip) · [创作指南](SKILL.md) · [技术参考](references/toolkit.md) · [MIT 许可证](LICENSE)

HPPT 是一个给 AI 智能体使用的演示文稿创作技能，技能名为 `html-ppt`。给它一个主题、一份提纲，或一份想要改版的 PPTX，告诉它观众是谁、哪些内容必须保留。默认交付一个 `.html` 文件，复制到演讲电脑上，用浏览器打开即可播放，不需要运行服务器。

**先决定观众需要看懂什么，再选择表达方式。** 经营复盘可以用瀑布图解释利润变化，技术分享可以用动态 SVG 展示信息流，课堂可以先提问、再点击揭晓答案。六套范例提供参考，不限制智能体原创布局、图形或动效。

![六套范例的实际页面：产品发布、经营复盘、技术分享、品牌提案、自然课堂与公共服务](docs/motion.gif)

[高清封面总览](docs/gallery.jpg) · [下载六套演示 HTML](https://github.com/kevinluosl/HPPT/releases/download/v1.1.0/HPPT-Motion.zip)

## Motion 展演版

解压技能后直接打开 `examples/` 下的 `audio.html`、`finance.html`、`neural.html`、`tea.html`、`reef.html` 或 `demo.html`。每份可单独离线播放。推荐在支持 WebGL 的浏览器中体验；开启“减少动态效果”时部分动画会静止。音箱为概念示意，调整声场只改变画面，不会播放声音。

## 快速开始

### 方式一：交给 AI 智能体

1. 下载 [html-ppt.zip](https://github.com/kevinluosl/HPPT/releases/latest/download/html-ppt.zip)。支持 ZIP 导入的客户端可直接导入；手动安装时，将解压后的 `html-ppt/` 放入客户端的技能目录，确认路径为 `html-ppt/SKILL.md`。
2. 刷新技能列表，选择 `html-ppt`。如需自动生成和检查本地文件，请使用具备文件读写和命令执行能力的智能体。
3. 描述需求。无需指定模板，也无需编写 JSON。

**从零创作**

> 用 html-ppt 做一份 8 分钟的技术分享，向产品经理解释图片检索。用一张原创 SVG 讲清编码和检索的关系。16:9，深蓝背景，动画只用于解释过程，交付单文件 HTML。

**参考旧稿，但不照搬内容**

> 参考附件 A 的字体层级、图片裁切和留白，用附件 B 的内容制作季度汇报。保留全部数据和来源，优先展示经营结论。不要沿用 A 的品牌和数字。

**忠实转换**

> 把附件 PPTX 转成离线 HTML，保留页序、文字、GIF 和视频。技术图允许点击放大，切页时暂停视频。逐页对照原稿，说明无法还原的部分。

### 方式二：不用 AI，直接跑内置示例

安装 Git 和 Node.js 18+，然后执行：

```bash
git clone https://github.com/kevinluosl/HPPT.git
cd HPPT
node scripts/build.cjs examples/quick.json preview/quick.html
```

双击 `preview/quick.html` 即可查看三页入门示例。构建示例不需要 API Key 或 `npm install`。要修改内容，复制 JSON 和引用的图片到自己的工作目录；图片路径相对于 JSON 文件。请使用新的输出文件名，避免覆盖旧稿。

## 六套设计范例

将上面命令里的 `quick.json` 换为下表中的文件名，即可构建对应演示。六套共 36 页，另有三页入门示例。

| 场景 | 源文件 | 页数 | 重点看什么 |
|---|---|---:|---|
| 产品发布 | [audio.json](examples/audio.json) | 5 | 三维音箱、可调声场、SVG 共振波 |
| 经营复盘 | [finance.json](examples/finance.json) | 5 | 用模拟数据展示利润归因与试点测算 |
| 技术分享 | [neural.json](examples/neural.json) | 5 | 向量星系聚合、逐层点亮神经网络 |
| 品牌提案 | [tea.json](examples/tea.json) | 4 | 水墨远山、河流描线、封签与茶叶纹样 |
| 自然课堂 | [reef.json](examples/reef.json) | 5 | 沉浸海底、气泡上浮、互动问答 |
| 公共服务 | [demo.json](examples/demo.json) | 12 | 立体书城、路线动画、分步讲解与统计图表 |

![声波传播、神经网络、茶叶纹样、珊瑚礁、瀑布图与服务架构](docs/visuals.jpg)

## 哪些可以直接用，哪些需要定制？

| 需求 | 实现方式 |
|---|---|
| 单文件演示 | 内置构建器将必要样式、脚本与图片写入 HTML。方向键或空格翻页，`F` 切换全屏，`Home` / `End` 跳转首尾。 |
| 主题与比例 | 构建器提供 `light`、`night`、`paper`、`minimal`，支持 `16:9`、`4:3`、`21:9`。其他比例由智能体重新构图。 |
| 图片和多媒体 | 构建器图片入口接受 PNG、JPEG、WebP。GIF、视频和音频用原生 HTML 或项目脚本处理，不能只添加 JSON 字段。 |
| 参考 PPTX | 由智能体读取、提取、重排和复核。`build.cjs` 接受 JSON，不是 PPTX 一键转换器。 |
| 原创图解与动画 | 可以直接编写 HTML、SVG、Canvas 和 Three.js，或在项目副本的 [扩展入口](scripts/project-visuals.cjs) 注册新效果。 |

## 检查排版与导出 PDF（可选）

完整检查需要 `agent-browser` 命令和可用浏览器；PDF 导出另需 Python 3、PyMuPDF 和 Pillow。以下命令在仓库根目录执行：

```bash
node scripts/build.cjs examples/demo.json preview/demo.html light 16:9
node scripts/check.cjs preview/demo.html
python3 scripts/export_pdf.py preview/demo.html preview/demo.pdf
```

- `ERROR` 表示需要修复；`WARNING` 提示结合截图复核。自动检查不能替代阅读原稿和实际试播。
- PDF 为逐页高清图片，正文不能直接搜索或复制，动画和视频不能播放。检查与导出脚本依赖内置模板接口，自定义页面需要相应适配。
- 演讲前建议在目标电脑断网打开 HTML，检查字体、翻页、全屏、视频声音和交互。只有点击外部网页链接时才需要联网。

## 贡献与许可

欢迎[提交问题或改进建议](https://github.com/kevinluosl/HPPT/issues)。反馈排版问题时，请附浏览器版本、屏幕比例和脱敏后的最小示例，勿上传客户原稿或私密素材。

项目原创部分采用 [MIT 许可证](LICENSE)。内置 Three.js 保留[原始许可](assets/LICENSE-three.txt)。示例中包含 AI 生成的概念图片和教学模拟数据，请勿当作真实产品实拍或经营记录。使用第三方素材及可选工具时，请遵守其各自的授权条款。
