# 元素与补丁

作品内容来自 `GET /api/v1/vectors/{id}/parser` 的 `data.elements`。提交时只送改过的元素，其它属性保持原样。布局、尺寸、位置和动效不在补丁里。

写入格式见 [task-contract.md](task-contract.md)。

## 定位

用用户说的名称、原文或「第 N 张图」对上 `id`。名称相同、原文相同或序号对上多条时，列出候选再问。不要改用户没点到的元素。

## 允许的字段

| 类型 | 可提交 | 约束 |
| --- | --- | --- |
| `text` | `text`、`fill` | 只改颜色时不要带 `text`。`fill` 是 `#RGB` 或 `#RRGGBB`。文本用用户给出的原文 |
| `rect` | `fill` | 只改填充色 |
| `image` | `image.src` | `https://svg-cdn.creatby.com` 的永久链接，可以带 OSS 参数 |
| `slideshow` | `assets` | 每项只有 `id` 和 `src`。只列要换的 asset，`id` 必须来自 `elements.json` |
| `richText` | `richTextCode` | 见下文 |

其它类型不要提交。脚本会丢掉类型不允许的键；丢完没有内容就拒绝发送。

## 富文本

`type` 是 `richText`。正文只在 `richTextCode`，是一段 HTML。读取时原样进入清单。补丁只提交这个已有键，不新增键，也不改字号、行高、字距、对齐、宽高、内边距、背景和导出图。

- 用户给了 HTML，就用这份 HTML，但必须先满足下面的规则。
- 用户给的是纯文本：沿用原来的标签和内联样式，只换可见文字。`<`、`>`、`&` 要转义。看不清外层标签时，整段写成 `<p>转义后的文字</p>`，确认表里展示这份 HTML。
- 清单里没有 `richText` 时直接说明。不要把普通 `text` 改成富文本。

规则与编辑器保存前的清理一致。脚本会拒绝不合规的补丁。服务端入库前还会再清一次，确认表里的 HTML 就要合规。

- 块级容器用 `section`，不要用 `div`。
- 不要用这些标签：`script`、`iframe`、`object`、`embed`、`form`、`input`、`button`、`style`、`link`、`video`、`audio`、`canvas`、`math`、`foreignObject`，以及 `head`、`body`、`meta`、`title`。`svg` 只保留静态图形，不要 `animate`。
- 样式只写在标签的 `style` 上。不要 `position`、`float`，不要 `expression()`、`behavior`、`@import`。
- 不要 `id`，不要 `on` 开头的事件属性。
- `href`、`src` 只用 `http` 或 `https`。不要 `javascript:`、`data:`、`vbscript:`、`file:`。
- 去掉标签后要有可见文字，或保留 `img` / `svg`。最长 200000 个字符。

## 确认表

提交前用表格给出旧值和新值：元素名称、类型、旧值、新值。换图再加 tag 和素材标题。用户确认后才写 `changes.json` 并运行 `apply_changes.py`。
