# 公众号排版组件库 —— 电子简报新闻风

> **使用说明**：本组件库为「电子简报新闻风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：紫色城市封面、晨报简报、编号新闻流、财经资讯卡和底部二维码订阅区。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：电子简报新闻风
主题 ID：theme-digital-briefing
主色：#6D4DFF
浅底色：#F7F5FF
强调色：#12C7C0
装饰色：#F44960
标题色：#2B3040
正文色：#2B3040
次要文字：#8B8FA3
边框色：#E6E1FF
背景色：#F7F5FF
正文下划线：border-bottom:2px solid #12C7C0;font-weight:700;
字体偏好：pingfang
设计技巧：城市封面, 编号新闻流, 双栏资讯卡, 订阅二维码
风格特征：电子简报, 信息密集, 紫色科技, 报告感
适用场景：新闻简报、早报日报、行业资讯、财经头条、趋势报告
圆角偏好：中圆角
阴影偏好：轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#F7F5FF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#2B3040;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```


## 组件 2 城市晨报封面 city-briefing-cover

```html
<section style="margin:0 0 34px;background:#6D4DFF;background-image:linear-gradient(135deg,#6D4DFF,#4535A7);padding:34px 22px 42px;color:#FFFFFF;">
  <p style="font-size:12px;color:rgba(255,255,255,0.72);letter-spacing:3px;margin:0 0 18px;font-weight:800;"><span leaf="">MORNING BRIEFING</span></p>
  <p style="font-size:24px;line-height:1.18;font-weight:900;margin:0;"><span leaf="">电子简报头条</span></p>
  <p style="font-size:15px;color:#E9E4FF;line-height:1.8;margin:12px 0 0;"><span leaf="">用于晨报、日报、行业资讯和趋势报告的开场封面。</span></p>
  <section style="margin-top:22px;background:rgba(255,255,255,0.18);border:1px solid rgba(255,255,255,0.36);border-radius:999px;padding:8px 14px;text-align:center;">
    <span style="font-size:12px;color:#FFFFFF;font-weight:900;"><span leaf="">今日重点 · 结构摘要 · 快速阅读</span></span>
  </section>
</section>
```


## 组件 3 编号头条 news-item

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border-radius:18px;padding:20px 20px 22px;box-shadow:0 10px 22px rgba(69,53,167,0.08);">
  <section style="display:flex;align-items:center;margin-bottom:12px;">
    <span style="font-size:18px;color:#6D4DFF;font-weight:900;margin-right:12px;"><span leaf="">01</span></span>
    <section style="flex:1;height:1px;background:#E6E1FF;"><span leaf=""><br></span></section>
    <span style="width:7px;height:7px;border-radius:50%;background:#6D4DFF;margin-left:10px;"><span leaf=""><br></span></span>
  </section>
  <p style="font-size:18px;color:#2B3040;font-weight:900;line-height:1.55;margin:0 0 10px;"><span leaf="">头条标题占位，适合放一条重要资讯</span></p>
  <p style="font-size:14px;color:#8B8FA3;line-height:1.9;margin:0;text-align:justify;"><span leaf="">资讯摘要占位，用两到三句话交代背景、变化和影响。</span></p>
</section>
```


## 组件 4 图文头条 image-news

```html
<section style="margin:0 0 30px;background:#FFFFFF;">
  <span leaf=""><img src="图片URL" alt="新闻图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <section style="margin:0 22px;padding:16px 0;border-bottom:1px solid #E6E1FF;">
    <p style="font-size:16px;color:#2B3040;font-weight:900;margin:0 0 8px;line-height:1.6;"><span leaf="">配图新闻标题占位</span></p>
    <p style="font-size:13px;color:#8B8FA3;line-height:1.8;margin:0;"><span leaf="">图片下方摘要说明，适合新闻现场、报告配图或数据图。</span></p>
  </section>
</section>
```


## 组件 5 迷你资讯列表 mini-news-list

```html
<section style="margin:0 22px 26px;">
  <section style="display:flex;align-items:flex-start;margin-bottom:16px;">
    <span style="width:8px;height:42px;background:#12C7C0;margin-right:12px;"><span leaf=""><br></span></span>
    <section style="flex:1;">
      <p style="font-size:15px;color:#2B3040;font-weight:900;margin:0 0 5px;line-height:1.6;"><span leaf="">短资讯标题占位</span></p>
      <p style="font-size:13px;color:#8B8FA3;line-height:1.75;margin:0;"><span leaf="">短资讯摘要占位，适合连续排列。</span></p>
    </section>
  </section>
  <section style="display:flex;align-items:flex-start;">
    <span style="width:8px;height:42px;background:#12C7C0;margin-right:12px;"><span leaf=""><br></span></span>
    <section style="flex:1;">
      <p style="font-size:15px;color:#2B3040;font-weight:900;margin:0 0 5px;line-height:1.6;"><span leaf="">第二条短资讯标题</span></p>
      <p style="font-size:13px;color:#8B8FA3;line-height:1.75;margin:0;"><span leaf="">保持高信息密度，但视觉不要过重。</span></p>
    </section>
  </section>
</section>
```


## 组件 6 财经分栏 finance-card

```html
<section style="margin:0 22px 26px;background:#FFFFFF;border-left:5px solid #F44960;padding:16px 18px;box-shadow:0 8px 18px rgba(15,23,42,0.06);">
  <p style="font-size:12px;color:#F44960;font-weight:900;letter-spacing:2px;margin:0 0 8px;"><span leaf="">财经资讯</span></p>
  <p style="font-size:17px;color:#2B3040;font-weight:900;line-height:1.6;margin:0 0 8px;"><span leaf="">财经标题占位</span></p>
  <p style="font-size:13px;color:#8B8FA3;line-height:1.8;margin:0;text-align:justify;"><span leaf="">适合放企业动态、市场变化、融资并购等新闻摘要。</span></p>
</section>
```


## 组件 7 订阅二维码 briefing-qr

```html
<section style="margin:34px 0 0;background:#6D4DFF;padding:26px 22px;color:#FFFFFF;">
  <p style="font-size:14px;line-height:1.8;margin:0 0 16px;text-align:center;"><span leaf="">人生在世想知道的事，也许就藏在每日简报里。</span></p>
  <section style="display:flex;align-items:center;background:rgba(255,255,255,0.16);border-radius:18px;padding:16px;">
    <section style="flex:1;">
      <p style="font-size:13px;color:#FFFFFF;font-weight:900;margin:0 0 6px;"><span leaf="">订阅简报</span></p>
      <p style="font-size:12px;color:#E9E4FF;line-height:1.7;margin:0;"><span leaf="">更新、要闻、趋势和精选内容。</span></p>
    </section>
    <section style="width:86px;height:86px;background:#FFFFFF;border-radius:8px;text-align:center;margin-left:14px;"><span leaf=""><img src="二维码图片URL" alt="二维码" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
  </section>
</section>
```


## 组件 8 正文段落 paragraph

```html
<p style="margin:0 22px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#2B3040;">
  <span leaf="">这是一段用于展示正文节奏的说明文字，适合承载</span><span style="border-bottom:2px solid #12C7C0;font-weight:700;color:#2B3040;"><span leaf="">正文关键词</span></span><span leaf="">、补充解释和自然过渡。</span>
</p>
```


## 组件 9 提示卡 note-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #E6E1FF;border-left:4px solid #6D4DFF;border-radius:0 12px 12px 0;padding:15px 18px;">
  <p style="font-size:12px;color:#6D4DFF;font-weight:900;letter-spacing:2px;margin:0 0 7px;"><span leaf="">NOTE</span></p>
  <p style="font-size:14px;color:#2B3040;line-height:1.85;margin:0;text-align:justify;"><span leaf="">提示内容占位，用来放注意事项、行动建议或编辑说明。</span></p>
</section>
```


## 组件 10 图片卡 image-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #E6E1FF;border-radius:14px;padding:8px;text-align:center;box-shadow:0 6px 16px rgba(15,23,42,0.06);">
  <span leaf=""><img src="图片URL" alt="图片占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#8B8FA3;text-align:center;margin:0 22px 24px;"><span leaf="">图片说明文字</span></p>
```


## 组件 11 数据表格 data-table

```html
<section style="margin:0 22px 26px;overflow-x:auto;border:1px solid #E6E1FF;border-radius:12px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#6D4DFF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">维度</span></th>
        <th style="background:#6D4DFF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">说明</span></th>
        <th style="background:#6D4DFF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">状态</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #E6E1FF;color:#2B3040;"><span leaf="">要点</span></td>
        <td style="padding:10px;border-bottom:1px solid #E6E1FF;color:#2B3040;"><span leaf="">结构说明占位</span></td>
        <td style="padding:10px;border-bottom:1px solid #E6E1FF;color:#6D4DFF;font-weight:800;"><span leaf="">完成</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#2B3040;"><span leaf="">补充</span></td>
        <td style="padding:10px;color:#2B3040;"><span leaf="">补充说明占位</span></td>
        <td style="padding:10px;color:#6D4DFF;font-weight:800;"><span leaf="">跟进</span></td>
      </tr>
    </tbody>
  </table>
</section>
```


## 组件 12 结尾互动 footer-cta

```html
<section style="margin:34px 22px 30px;background:#FFFFFF;border:1px solid #E6E1FF;border-radius:16px;padding:20px 18px;text-align:center;">
  <p style="font-size:14px;color:#2B3040;line-height:1.9;margin:0 0 8px;"><span leaf="">我是 {{作者名}}，{{简介}}。</span></p>
  <p style="font-size:14px;color:#2B3040;font-weight:800;line-height:1.8;margin:0;"><span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span></p>
</section>
```


## 组件 13 行内样式 / 主色加粗

```html
<strong style="color:#6D4DFF;"><span leaf="">核心概念</span></strong>
```


## 组件 14 行内样式 / 正文下划线

```html
<span style="border-bottom:2px solid #12C7C0;font-weight:700;color:#2B3040;"><span leaf="">正文关键词</span></span>
```


## 组件 15 行内样式 / 标签高亮

```html
<span style="background:#12C7C0;color:#2B3040;padding:2px 8px;border-radius:999px;font-weight:800;"><span leaf="">标签占位</span></span>
```


## 组件 16 行内样式 / 行内代码

```html
<span style="background:#FFFFFF;color:#6D4DFF;border:1px solid #E6E1FF;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```


---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#F7F5FF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#2B3040;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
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
