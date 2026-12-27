---
name: "psd-ui-annot"
description: "从 PSD 源文件生成 UI 标注图：解析图层坐标/字号/色值/透明度，合成截图并叠加红色标注与引出线。"
---

# PSD → UI 标注图

## 何时触发

- 用户给出 `.psd`，要求「标注图 / UI 标注 / 设计标注 / spec / 尺寸颜色标注」。
- 用户给一张已有标注图当样式参考，要求「按这个风格重新做一版」。

核心分工：**脚本负责解析+排版+渲染，模型只负责挑哪些图层值得标**。不要用肉眼估坐标。

## 一次性依赖

```bash
npm i ag-psd @napi-rs/canvas noto-sans-sc
```

`noto-sans-sc` 是兜底中文字体（很多容器环境 `/usr/share/fonts` 根本不存在，直接画中文会出豆腐块）。

## 三步流程

### 1. 解析 PSD

```bash
node scripts/psd-dump.js  <file.psd>  <outDir>
```

产出两份东西：

- `<outDir>/composite.png` —— PSD 自带合成图，直接当标注图底图，不要自己逐层合成。
- `<outDir>/tree.txt` —— 全图层清单，每行含 `图层路径 | [left,top,right,bottom] | 宽x高 | 不透明度 | 是否隐藏 | 文本/字体/字号/填充色 | 描边色与大小/阴影`。

### 2. 挑标注项，写成 labels JSON

对着 `tree.txt` 挑，不要全标——同类重复图层（`对话 拷贝 4/5/7/8` 这类）只标代表一个，用图层名写清是哪一个。

挑的口径（游戏 UI 通用）：

| 类型 | 要标的字段 |
|---|---|
| 底板/标题栏/输入框 | 图层名 + 填充色 + 描边色与宽度 + 不透明度 |
| 头像/图标 | 图层名 + 宽×高 |
| 文本 | 内容/字体（如 `FZY4JW--GB1-0`）/字号/填充色 + 描边 |
| 蒙版/遮罩 | 颜色 + 不透明度（如 `#000000 10%`） |
| tab/按钮 | 选中态与未选中态两套颜色 |
| 品质/等级色 | 逐档列全（R/SR/SSR/UR/SP） |

配色值一律从 `tree.txt` 抄原值，不四舍五入、不改写。

### 3. 渲染

```bash
node scripts/annot-render.js  <labels.json>  <out.png>
```

详见 `templates/labels.schema.json`。渲染器会自己排版：按目标 y 排序、同侧冲突时顺次下推、越界夹回画布内，并在 stdout 打印 `overflow=N` —— **必须看到 0**。

## labels.json 要点

```json
{
  "composite": "psd-out/composite.png",
  "size": [1440, 1624],
  "offsetX": 340,
  "background": "#212226",
  "color": "#ff0000",
  "fontSize": 18,
  "lineHeight": 27,
  "swatchSize": 11,
  "labels": [
    { "side": "L", "target": [60, 700], "lines": [
      { "t": "气泡底图 三角形 558" },
      { "t": "#ffffff", "swatch": "#ffffff", "note": "60%" },
      { "t": "#000000", "swatch": "#000000", "note": "描边 1px 50%" }
    ]}
  ]
}
```

- `target` 用 **PSD 原始坐标**，`offsetX` 由渲染器加。
- `side: "L"` 右对齐贴左侧空白，`"R"` 左对齐贴右侧空白；一般是「左边标结构/颜色，右边标文字/交互」。
- 带 `swatch` 的行会画色块 + 色值 + 可选 `note` 补充说明。

## 坑（都踩过）

1. **必须 `agpsd.initializeCanvas((w,h)=>createCanvas(w,h), (w,h)=>new ImageData(w,h))`**，否则 `readPsd` 直接抛 `Canvas not initialized`，或 `psd.imageData` 恒为 undefined。
2. 合成图在 `psd.canvas` 上，不是 `psd.imageData`。`readPsd(..., {skipThumbnail:false})` 才带。
3. 大量图层 `hidden` 是 `undefined` —— 没显式 `true` 就是可见，不要当隐藏处理。
4. 字体：内网/容器常无中文字体，`@fontsource/noto-sans-sc` 那种分片 woff `.woff2` 注册后字体族名是 `Noto Sans SC Thin`（哪怕注册的是 regular 分片）。注册前先跑一次 `GlobalFonts.families` 自检，别写完一版才发现全是方块。
5. 排版必须做碰撞检测：标注块纵向重叠、左侧文字左溢出是最常见的返工点，渲染器已内置，看 `overflow=0`。
6. **出图后必须 `read` 回图片自己看一眼**，不要盲发。多轮迭代很正常（该任务迭代了 5 版才排版干净）。
7. PSD 里那些 `hidden:true` 的分组（如「表情、」「本服」整组）是备选状态图层，不要标进主图，除非用户特别要求。

## 交付

出图放到工作区 `output/` 下，文件名沿用源 PSD 名（如 `标注_L-聊天.png`）。回复里给「标注项清单表格 + 一句底图说明」，并主动说明还能补哪些项（隐藏图层、其它状态页）。
