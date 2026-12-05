# 项目配置和 AppScreen 接入

## 首次设置抓屏

沿用项目已有配置。新接入时可在 App 仓库放一份 `appscreen.json`。以下字段是配置示例，抓屏命令按该仓库实际入口填写。配置示例里的路径和场景名需要换成项目自己的。

```json
{
  "locales": ["en-US", "ja-JP"],
  "devices": {
    "iphone-max": {
      "capture": ["./scripts/capture-store-screens", "{locale}", "{output}"],
      "templateId": "quiet-hours"
    }
  },
  "scenes": [
    {
      "id": "focus",
      "benefit": "Create a distraction-free focus session",
      "sourceFile": "01-focus.png",
      "templateSlide": "quiet-hours-1",
      "imageLayer": "device-1",
      "titleLayer": "text-1",
      "subtitleLayer": "text-2"
    }
  ]
}
```

在 App 仓库执行每个机型的抓屏命令，按组合传入 `{locale}` 和输出目录，确认配置中每个 `sourceFile` 都已生成。没有脚本时，从现有 UI 测试找可复用的导航和截图入口。iOS 可用项目的 XCUITest，Android 可用项目的 UI 测试。设备抓屏命令只记录当前画面，页面导航和语言切换由 App 项目的测试完成。

## 自动推荐与复用

首次选型时，查看代表 App 核心功能的真实源图。用 `list_templates` 的类别匹配 App 类型，再根据画面选择排序重点。`detail` 适合数据、文字、地图等细节密集的界面，优先保留截图内容和可读性。`visual` 适合以图片或大块视觉内容为主的界面，优先看截图占画面的比例。其余用 `balanced`。

为每个目标机型写一份推荐输入。可用英文关键词细化类别，例如在 `Wellness` 中优先考虑习惯追踪。把现有截图清单中的场景数填入 `minSlides`，筛出画面足够的模板。

```json
{
  "category": "Wellness",
  "keywords": ["habit", "routine"],
  "content": "detail",
  "device": "iphone-max",
  "locale": "zh-Hans",
  "source": "raw/zh-Hans/01-habits.png",
  "sourceAspect": 0.460251,
  "title": "习惯进度\n一目了然",
  "minSlides": 3
}
```

`sourceAspect` 是源图宽除以高，`source` 相对于这份 JSON。用 `scripts/recommend.py` 的绝对路径替换示例中的 `$appscreen_recommend`。预览目录应是新目录。

```bash
python3 -B "$appscreen_recommend" recommend recommendation-input.json previews
python3 -B "$appscreen_recommend" select previews/recommendations.json 2 appscreen.json
```

推荐从匹配类别和关键词的模板开始，再考虑通用版式。工具读取目标机型的实际模板图层，筛出有足够可编辑画面的套图，再按设备框可见范围、源图比例、旋转和占画面面积排序。自动替换支持单设备截图图层的画面。每套用第一个符合条件的画面，嵌入同一份源图和标题，生成三张目标尺寸 PNG 及候选清单。对照预览检查中文或最长的本地化标题是否可读。[线上模板库](https://appscreen-studio.liuguolin-20083177.workers.dev/#templates)

展示三张预览后，根据用户选的编号运行 `select`。它只更新 `devices[device].templateId` 和 `devices[device].templateSlots`。后续按目标机型读取已保存的模板和图层。优先用 `templateSlots` 的画面顺序对应场景顺序，旧配置仍可沿用 `scenes` 里的图层映射。把槽位记录中的 `hiddenLayers` 传入对应画面的配方，以沿用预览时隐藏的设备上方图片图层。为每张图填充产品文案，并隐藏未使用的示例文案图层。

## 各语言排版

- **中文首图**使用 AppScreen 线上渲染器的 Noto Sans SC 常规 400 与粗体 700。用换行分开引导语和最后一行卖点。引导语用常规字重，末行放大加粗并使用对比色，副标题使用常规字重。每个推荐候选按独立首图渲染，因此三张预览都应用该规则。将首图的 `coverTypography` 设为 `false` 可复用模板原样式。
- **其他语言**按目标 `locale` 沿用模板设定。分别用对应市场的截图和实际文案验收。英文和其他拉丁字母语言检查长词与断行，日文和韩文检查字形与标点，阿拉伯语和希伯来语单独检查从右到左的字序与对齐。

## 图层映射

用 `get_template` 取得目标机型的完整项目 JSON。手动选型时，检查每张需要替换的图层，尤其是含多个设备图层或把截图存成普通图片图层的页面。记录所选模板及准确的图层 ID。

- **分层模板**直接把本地化文案写入 `layeredArt.layers[].text`，把源图写入目标图片或设备层的 `image`。使用 `project.locale` 标记当前语言。
- **普通布局**使用 `slide.image` 和对应语言的 `slide.translations[locale]`，或者使用现有的 `title`、`subtitle`。

## 文件工具

用 Python 3 和 curl，从技能目录得到 `scripts/appscreen.py` 的绝对路径。下面用 `$appscreen_tool` 表示该路径，示例文件名可按项目调整。

```bash
python3 "$appscreen_tool" list
python3 "$appscreen_tool" template quiet-hours iphone-max template.json
python3 "$appscreen_tool" prepare template.json ja-JP.json ja-JP.project.json
python3 "$appscreen_tool" export ja-JP.project.json preview.png
python3 "$appscreen_tool" export ja-JP.project.json ja-JP.zip
```

`prepare` 接收一份由 Agent 写好的语言配置，按 `slides` 中的顺序选择并填充画面。图像路径相对于该配置文件。以 `quiet-hours` 第一页为例。

```json
{
  "name": "Focus App",
  "locale": "ja-JP",
  "slides": [
    {
      "id": "quiet-hours-1",
      "images": {"device-1": "raw/ja-JP/01-focus.png"},
      "text": {"text-1": "集中できる時間を", "text-2": "大切なことに時間を使おう。"}
    }
  ]
}
```

普通布局的画面可写成 `{"id":"focus","image":"raw/en-US/01-focus.png","title":"Find your focus","subtitle":"Make time for what matters."}`。用 `export ... preview.png --slide quiet-hours-1` 预览指定画面。PNG 由 MCP 返回，ZIP 由 HTTP 渲染接口返回。每个项目对应一个语言和机型。按组合使用独立输出目录。请求过大时，分批准备项目或逐张渲染后本地打包，保持场景顺序和成品命名。

默认连接已部署的 AppScreen。交互式 Codex 接入方式见 [线上 Agent API 指南](https://appscreen-studio.liuguolin-20083177.workers.dev/agent)。
