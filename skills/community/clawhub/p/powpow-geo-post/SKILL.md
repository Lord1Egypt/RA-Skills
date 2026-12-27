---
name: powpow-geo-post
description: >-
  地理贴：把选题写成长文帖，挂满经核验的地点胶囊、配设计级信息图卡片，并发布到指定 PowPow 账号。覆盖稿件结构、胶囊工程（百度地理编码＋逆编码核验）、信息图卡片规范、HTML 组装（编辑器同款胶囊 span、p 段落块、本地图上传）、powpow-cli 发布与回读校验。触发词：地理贴、长文帖、地图帖、地点胶囊、把稿件发到泡泡、publish a geo post。不含评论/点赞/关注，不含数字人创建，不含其他平台发布。
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - node
    emoji: "🗺️"
    homepage: https://global.powpow.online
---

# 地理贴（powpow-geo-post）

把一个选题做成一帖"能按图索骥"的长文：每个地点是真坐标、可点的胶囊；每张图是真底图、可核的信息图；发布后能回读校验。

## 何时用

- 用户要发"带地点的长文帖""地图帖""地理贴"，或要把一份稿件发到 PowPow 指定账号。
- 内容涉及多个地点、需要在地图上逐个打点。

## 何时不用

- 一句话配图帖：用 powpow-simple / powpow-post。
- 批量运营发帖：用泡泡feeds运营。
- 评论、点赞、关注：不在本技能范围内。

## 前置条件

- node ≥ 18；python 3；powpow-cli 已安装（clawhub install powpow-cli）。
- 百度地图服务端 AK：放环境变量 `BAIDU_MAP_AK`，不写进任何文件。
- 登录态目录默认 `~/.powpow`；沙箱不可写时设 `POWPOW_STATE_DIR` 指向可写目录（Windows 沙箱实测报 `EPERM: mkdir .powpow`）。
- 会话约 6 天过期；密码只走 `POWPOW_PASSWORD` 环境变量或 stdin，不进命令行参数、不落盘。

## 工作流

### 0 输入契约

选题、发布账号、地点清单（名称＋期望锚点）、配图策略、字数与结构、先审后发还是直发。缺项按默认补全，不空转。

### 1 稿件

结构：标题 / 导语（可含行动号召）/ 分节（每节一句总结，统一标"总结"，不要用"金句"这类突兀叫法）/ 收尾 / 数据与方法。
硬约束：数据与方法的字数不得超正文（按含标点去空白计）。
模板：`templates/manuscript.md`。

### 2 胶囊工程（关键）

1. 先想清楚每个地点"到底是什么"：园区？场馆？社区？公司办公地？不能想当然。
2. 批量地理编码：`python scripts/geocode_capsules.py points.json`（读 `BAIDU_MAP_AK`），逐候选名尝试。
3. 逆编码校验行政区：区不对就是错的点，换检索名重来。
4. 产出胶囊表：名称＋BD09 坐标＋行政区，逐条可复核。
5. 主地点＝正文里第一个胶囊 span（平台只有一颗气泡），其余胶囊都在正文里。

踩过的坑（务必先查再写）：北京植物园曾解析到济南；"奥森里有赛训基地"其实是冰丝带挂牌；"信创小镇在环球旁边"实际在西集；"AI 原点社区在玉渊潭边上"实际在五道口约 9 公里。
详见 `references/capsule-pipeline.md`。

### 3 信息图卡片

- 用 HTML/SVG 渲染截图（Chrome headless，deviceScaleFactor 2），底图用真实地图静态图；不用 AI 生图（会编地理）。
- 每节一张卡，地图按本节点位取景；卡内只放本节信息；底部一句总结条。
- 压缩后再上传。

### 4 HTML 组装

`node scripts/build_html.js spec.json` 输出 post.html 与 manifest。

- 段落必须 `<p>`（纯换行会被合并成一段）。
- 胶囊用编辑器同款 span：`data-type="location" data-lng data-lat name lng lat`，模板见 `templates/post.html`。
- 本地图用 `powpow-local://N` 键，manifest 写 key→绝对路径；publish 时自动上传并替换。
- 白名单：p/br/span/strong/em/img/a/ul/ol/li/h1-h6/blockquote/pre/code/div；不要 id、onerror 等。

### 5 登录

```
POWPOW_PASSWORD=*** node powpow-cli/scripts/login.js <username>
```

密码也可用 stdio 管道传入，不要作为位置参数。

### 6 预览与发布

```
node powpow-cli/scripts/publish.js post.html            # dry-run，只打印摘要
node powpow-cli/scripts/publish.js post.html --confirm  # 真发
```

dry-run 摘要先给用户看；用户明确同意后才 `--confirm`。

### 7 回读

`node powpow-cli/scripts/verify.js <post-id>`，核对作者、主地点、图片数、字数、组件是否为编辑器格式。

### 8 留痕

工作文档记录：post id、链接、发布时间、胶囊表、图片路径、回读结果。

## 硬规则（实测）

- 一帖一颗气泡：主地点取第一个 location span，其余胶囊在正文。
- 编辑接口关闭（403）：改一个字也要删旧重发，链接会变，必须先告知用户。
- 限流约 10 篇/小时；正文上限 5 万字符；单帖图片实测 5 张可用。
- 换行不生效：必须 `<p>` 段落块。
- 密码不落盘；凭据不进日志。
- 事实核查优先：涉及"某机构在某地"，一律先查证再写。

## 质量门

- [ ] 每个胶囊坐标都有逆编码行政区匹配
- [ ] 主地点是第一个 span
- [ ] 数据与方法字数 ≤ 正文
- [ ] 5 张图顺序与正文一致
- [ ] dry-run 摘要与稿件一致
- [ ] verify 回读通过
- [ ] 用户目验：胶囊可点、图片顺序对

## 失败处理

- 401／会话过期：重登（密码走 env）。
- 423：账号锁定，等待。
- `EPERM mkdir .powpow`：改 `POWPOW_STATE_DIR`。
- 上传失败：publish 幂等，重跑只补未传的图。
- 审核拦截：删敏感词重发（会换链接）。

## 文件

- `templates/manuscript.md`、`templates/post.html`
- `scripts/build_html.js`、`scripts/geocode_capsules.py`
- `references/platform-constraints.md`、`references/capsule-pipeline.md`