# 公众号排版组件库 —— 田园活动手账风

> **使用说明**：本组件库为「田园活动手账风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：米色田园、花草线条、暖橙标签、照片拼贴和活动手账式长文。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：田园活动手账风
主题 ID：theme-pastoral-event-journal
主色：#E8B08E
浅底色：#FFF9EF
强调色：#F4D3B5
装饰色：#D99B53
标题色：#6B554B
正文色：#6B554B
次要文字：#A58C7E
边框色：#EED7C4
背景色：#FFF9EF
正文下划线：border-bottom:2px solid #F4D3B5;font-weight:700;
字体偏好：pingfang
设计技巧：花草线条, 暖色标签, 照片拼贴, 手账清单
风格特征：温柔自然, 轻复古, 活动记录, 亲近生活
适用场景：田园活动、亲子采摘、文旅推广、节日活动、生活方式记录
圆角偏好：中圆角
阴影偏好：轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#FFF9EF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#6B554B;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```


## 组件 2 田园活动封面 pastoral-cover

```html
<section style="margin:0 0 36px;background:#FFF9EF;padding:34px 22px 26px;text-align:center;">
  <p style="font-size:13px;color:#D99B53;letter-spacing:3px;font-weight:900;margin:0 0 10px;"><span leaf="">HAPPY DAY</span></p>
  <p style="font-size:22px;color:#D99B53;font-weight:900;line-height:1.4;margin:0;"><span leaf="">拥抱元气之夜</span></p>
  <p style="font-size:18px;color:#D99B53;font-weight:800;line-height:1.4;margin:4px 0 18px;"><span leaf="">共绘美好长篇</span></p>
  <section style="background:#FFFFFF;border:1px solid #EED7C4;padding:10px;box-shadow:0 8px 18px rgba(232,176,142,0.14);">
    <span leaf=""><img src="图片URL" alt="田园图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  </section>
</section>
```


## 组件 3 暖色标签标题 soft-label-heading

```html
<section style="margin:38px 22px 20px;text-align:center;">
  <p style="display:inline-block;background:#F4D3B5;color:#D99B53;padding:5px 20px;font-size:15px;font-weight:900;letter-spacing:1px;margin:0;"><span leaf="">活动小标题</span></p>
  <p style="font-size:10px;color:#A58C7E;letter-spacing:2px;margin:6px 0 0;"><span leaf="">HAPPY DAY</span></p>
</section>
```


## 组件 4 花草正文卡 floral-card

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:1px solid #EED7C4;padding:20px 18px;">
  <p style="font-size:14px;color:#6B554B;line-height:2;margin:0 0 14px;text-align:justify;"><span leaf="">田园活动说明占位，适合放活动背景、旅程感受和温柔提示。</span></p>
  <section style="display:flex;align-items:center;">
    <span style="width:32px;height:1px;background:#EED7C4;margin-right:10px;"><span leaf=""><br></span></span>
    <span style="font-size:12px;color:#D99B53;font-weight:900;"><span leaf="">活动记录</span></span>
  </section>
</section>
```


## 组件 5 照片拼贴 collage

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:1px solid #EED7C4;padding:12px;">
  <span leaf=""><img src="图片URL" alt="主图占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <section style="display:flex;margin-top:10px;">
    <section style="flex:1;margin-right:8px;"><span leaf=""><img src="图片URL" alt="拼贴图一" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
    <section style="flex:1;"><span leaf=""><img src="图片URL" alt="拼贴图二" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
  </section>
</section>
```


## 组件 6 编号花签 floral-number

```html
<section style="margin:0 22px 26px;background:#FFFFFF;border:1px solid #EED7C4;padding:16px;">
  <p style="font-size:12px;color:#D99B53;font-weight:900;margin:0 0 8px;"><span leaf="">01 ｜ 活动记忆</span></p>
  <p style="font-size:14px;color:#6B554B;line-height:1.95;margin:0;text-align:justify;"><span leaf="">阶段说明占位，适合记录活动流程、体验亮点或感受总结。</span></p>
</section>
```


## 组件 7 温柔引言 gentle-quote

```html
<section style="margin:0 32px 30px;text-align:center;border-top:1px solid #EED7C4;border-bottom:1px solid #EED7C4;padding:22px 10px;">
  <p style="font-size:16px;color:#D99B53;font-weight:900;line-height:1.9;margin:0;"><span leaf="">把普通的一天，过成值得收藏的片段。</span></p>
</section>
```


## 组件 8 活动尾注 pastoral-credit

```html
<section style="margin:34px 22px 30px;color:#A58C7E;">
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">编辑｜作者名占位</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">图片来源｜素材来源占位</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">说明｜活动信息占位</span></p>
</section>
```


## 组件 9 正文段落 paragraph

```html
<p style="margin:0 22px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#6B554B;">
  <span leaf="">这是一段用于展示正文节奏的说明文字，适合承载</span><span style="border-bottom:2px solid #F4D3B5;font-weight:700;color:#6B554B;"><span leaf="">正文关键词</span></span><span leaf="">、补充解释和自然过渡。</span>
</p>
```


## 组件 10 提示卡 note-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #EED7C4;border-left:4px solid #E8B08E;border-radius:0 12px 12px 0;padding:15px 18px;">
  <p style="font-size:12px;color:#E8B08E;font-weight:900;letter-spacing:2px;margin:0 0 7px;"><span leaf="">NOTE</span></p>
  <p style="font-size:14px;color:#6B554B;line-height:1.85;margin:0;text-align:justify;"><span leaf="">提示内容占位，用来放注意事项、行动建议或编辑说明。</span></p>
</section>
```


## 组件 11 图片卡 image-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #EED7C4;border-radius:14px;padding:8px;text-align:center;box-shadow:0 6px 16px rgba(15,23,42,0.06);">
  <span leaf=""><img src="图片URL" alt="图片占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#A58C7E;text-align:center;margin:0 22px 24px;"><span leaf="">图片说明文字</span></p>
```


## 组件 12 数据表格 data-table

```html
<section style="margin:0 22px 26px;overflow-x:auto;border:1px solid #EED7C4;border-radius:12px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#E8B08E;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">维度</span></th>
        <th style="background:#E8B08E;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">说明</span></th>
        <th style="background:#E8B08E;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">状态</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #EED7C4;color:#6B554B;"><span leaf="">要点</span></td>
        <td style="padding:10px;border-bottom:1px solid #EED7C4;color:#6B554B;"><span leaf="">结构说明占位</span></td>
        <td style="padding:10px;border-bottom:1px solid #EED7C4;color:#E8B08E;font-weight:800;"><span leaf="">完成</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#6B554B;"><span leaf="">补充</span></td>
        <td style="padding:10px;color:#6B554B;"><span leaf="">补充说明占位</span></td>
        <td style="padding:10px;color:#E8B08E;font-weight:800;"><span leaf="">跟进</span></td>
      </tr>
    </tbody>
  </table>
</section>
```


## 组件 13 结尾互动 footer-cta

```html
<section style="margin:34px 22px 30px;background:#FFFFFF;border:1px solid #EED7C4;border-radius:16px;padding:20px 18px;text-align:center;">
  <p style="font-size:14px;color:#6B554B;line-height:1.9;margin:0 0 8px;"><span leaf="">我是 {{作者名}}，{{简介}}。</span></p>
  <p style="font-size:14px;color:#6B554B;font-weight:800;line-height:1.8;margin:0;"><span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span></p>
</section>
```


## 组件 14 行内样式 / 主色加粗

```html
<strong style="color:#E8B08E;"><span leaf="">核心概念</span></strong>
```


## 组件 15 行内样式 / 正文下划线

```html
<span style="border-bottom:2px solid #F4D3B5;font-weight:700;color:#6B554B;"><span leaf="">正文关键词</span></span>
```


## 组件 16 行内样式 / 标签高亮

```html
<span style="background:#F4D3B5;color:#6B554B;padding:2px 8px;border-radius:999px;font-weight:800;"><span leaf="">标签占位</span></span>
```


## 组件 17 行内样式 / 行内代码

```html
<span style="background:#FFFFFF;color:#E8B08E;border:1px solid #EED7C4;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```


---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#FFF9EF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#6B554B;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 1. 封面组件 -->
  <!-- 2. 目录 / 导语 / 核心提示 -->
  <!-- 3. 章节标题 + 正文段落 -->
  <!-- 4. 图片卡 / 列表 / 表格 / 数据卡 -->
  <!-- 5. 作者签名或二维码结尾 -->
</section>
```

## 文章类型 → 组件组合配方表

| 文章类型 | 核心组件组合 | 点缀组件 |
|---|---|---|
| 教程/操作指南 | 标题组件 + 提示卡 + 列表 | 图片卡、表格 |
| 盘点/工具清单 | 封面 + 列表 + 图片卡 | 标签、表格 |
| 观点/深度分析 | 封面 + 导语 + 正文段落 | 引用卡、提示卡 |
| 数据复盘/报告 | 封面 + 数据表格 + 图文卡 | 提示卡、结尾 CTA |
| 生活/情感随笔 | 封面 + 正文段落 + 图片卡 | 引用卡、结尾 CTA |
| 案例实战 | 封面 + 图文卡 + 列表 | 表格、二维码 |

## Markdown → 组件映射规则表

| Markdown 元素 | 对应组件 | 说明 |
|---|---|---|
| `# 标题` | 封面组件 | 按主题语气改写为视觉主标题 |
| 开头 `> 引言` | 提示卡 / 引用卡 | 作为开头重点 |
| `## 章节标题` | 章节标题组件 | 按顺序编号 |
| `### 子标题` | 标签标题或提示卡 | 按语义选择 |
| 普通段落 | 正文段落 paragraph | 每段主动标 1 到 3 个关键词 |
| `**加粗**` | 主色加粗 | 核心概念或关键结论 |
| `==高亮==` | 标签高亮 | 少量使用 |
| `<u>下划线</u>` / `++文字++` | 正文关键词下划线 | 使用主题索引登记的下划线 CSS |
| 引用段落 | 提示卡 / 引用卡 | 非开头引用也可使用 |
| Markdown 表格 | 数据表格 | 信息密度高时使用 |
| 图片 | 图片卡 | 保留原图 URL |
| 二维码 | 通用二维码组件 | 从 common-components 第四节选择 |
| 文末 | 结尾互动 footer-cta | 作者签名仅保留一处 |
