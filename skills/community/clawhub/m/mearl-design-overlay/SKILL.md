---
name: design-overlay
description: 在 Mearl Popup 中把 SVG、PNG、JPG 设计稿叠加到指定网页，调整锚点、位置、缩放、裁切与混合模式，并进行截图像素差异对比。适用于设计还原检查；不用于修改网页业务内容。
install:
  description: 安装并注册设计稿对比工具箱插件
  command: npx @mearl/setup plugin "$SKILL_DIR"
version: "3.14.1"
---

# 设计稿对比

在网页上叠加 SVG、PNG、JPG 设计稿，调整位置与裁切，再对比当前视口的像素差异。命令必须显式传入当前浏览器的 `tabId`；先用 `tabs` 确认目标。

```bash
mearl overlay tabs
mearl overlay --payload '{"command":"import","input":{"tabId":123,"filePath":"/tmp/design.png"}}'
mearl overlay --payload '{"command":"state","input":{"tabId":123}}'
mearl overlay --payload '{"command":"update","input":{"tabId":123,"settings":{"selector":"#content","opacity":0.5,"blendMode":"difference"}}}'
mearl overlay --payload '{"command":"compare","input":{"tabId":123,"diffPath":"/tmp/design-diff.png"}}'
mearl overlay --payload '{"command":"clear","input":{"tabId":123}}'
```

- `import` 读取执行宿主上的设计稿并应用到网页，单份最多 16 MiB，保留已有显示设置。`apply` 可复用当前标签页会话内的 `assetId`；接收 `tabId`、`assetId` 和可选 `pixelRatio`。
- `update` 的 `settings` 可设置元素锚点 `selector`、位移 `offsetX/offsetY`、透明度 `opacity`（0–1）、缩放 `scale`（0.1–3）、像素密度 `pixelRatio`（1–4）、裁切 `cropTop/cropRight/cropBottom/cropLeft`、`visible`、`locked`、`followScroll` 和 `blendMode`。截图设计稿应按设备像素密度设置 `pixelRatio`。
- `compare` 返回差异像素数、总像素数、比例、尺寸及差异图资源。需要查看或交付差异图时传 `diffPath`，在执行宿主保存 PNG。只比较设计稿与当前可见视口的交集；截图要求目标仍是其窗口的活动标签页。
- 素材和设置按浏览器会话、标签页与网页 `origin + pathname` 缓存在执行宿主内存中，刷新后可用 `state` 恢复；关闭浏览器、重载扩展或重启宿主后会丢失，需重新 `import`（通过 `diffPath` 导出的文件会保留）。扩展连接依赖「允许用户脚本」和站点权限，缺失时按宿主指引授权后重试。
- 交互式拖拽、裁切与鼠标选点仅在 Popup 工具箱「设计稿对比」提供。未注册时，从本 Skill 实际目录执行 `npx @mearl/setup plugin "$SKILL_DIR"` 后重试。
