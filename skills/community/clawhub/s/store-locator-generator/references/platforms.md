# 平台接入与失败恢复

- 普通 HTML 页面直接使用 iframe，单图不加 loading=lazy。
- React、Vue、Astro 等组件保留完整 URL，不要重新拼接查询参数。
- Notion、公众号、小红书等净化 HTML 的平台使用静态截图与高德跳转链接。
- 地图空白时先检查本地 HTTP/HTTPS 托管、iframe 净化与网络，再查看终端 URL 校验结果。
- 坐标拾取失败时换更精确的地点名；不要编造坐标或绕过 --check。
