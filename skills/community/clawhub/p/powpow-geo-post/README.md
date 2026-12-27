# 地理贴 · powpow-geo-post

把选题做成长文帖：真实地点胶囊 + 设计级信息图卡片 + 发布回读。

## 安装

```bash
clawhub install powpow-geo-post
clawhub install powpow-cli   # 发布执行层
```

## 用法

1. 写稿件（`templates/manuscript.md` 起步）。
2. 核坐标：`BAIDU_MAP_AK=xxx python scripts/geocode_capsules.py points.json`。
3. 出卡片：HTML/SVG → Chrome 截图（真实底图）。
4. 组 HTML：`node scripts/build_html.js spec.json`。
5. 发布：dry-run → 用户确认 → `--confirm`。
6. 回读：`verify.js <post-id>`。

## 硬规则

- 一帖一颗气泡（主地点＝第一个胶囊）。
- 编辑接口关闭，改稿＝删旧重发，链接会变。
- 密码只走环境变量，不落盘。
- 不做评论/点赞/关注。

平台：https://global.powpow.online