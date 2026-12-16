# 公众号排版组件库 —— 企业年度总结风

> **使用说明**：本组件库为「企业年度总结风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：青蓝企业总结、年度会议、编号章节、报告卡和模板说明区。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：企业年度总结风
主题 ID：theme-corporate-summary-meeting
主色：#6BA8B9
浅底色：#F8FCFB
强调色：#F2C94C
装饰色：#8ECAD8
标题色：#344B4F
正文色：#344B4F
次要文字：#728A8E
边框色：#D7EBED
背景色：#F8FCFB
正文下划线：border-bottom:2px solid #F2C94C;font-weight:700;
字体偏好：pingfang
设计技巧：会议封面, 编号章节, 报告卡片, 模板说明
风格特征：清爽商务, 低饱和, 结构稳定, 复盘感
适用场景：年度总结、会议复盘、企业报告、工作汇报、项目总结
圆角偏好：中圆角
阴影偏好：轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#F8FCFB;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#344B4F;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```


## 组件 2 年度总结封面 summary-cover

```html
<section style="margin:0 0 34px;background:#F8FCFB;padding:30px 22px;text-align:center;">
  <section style="border:2px solid #6BA8B9;padding:22px 18px;background:#FFFFFF;">
    <p style="font-size:12px;color:#728A8E;letter-spacing:3px;font-weight:900;margin:0 0 8px;"><span leaf="">WORK SUMMARY</span></p>
    <p style="font-size:24px;color:#6BA8B9;font-weight:900;line-height:1.35;margin:0;"><span leaf="">年度总结会议</span></p>
    <p style="display:inline-block;background:#6BA8B9;color:#FFFFFF;border-radius:999px;padding:5px 18px;font-size:12px;font-weight:900;margin:12px 0 0;"><span leaf="">企业年度工作汇总</span></p>
  </section>
</section>
```


## 组件 3 摘要导语 summary-intro

```html
<section style="margin:0 22px 28px;">
  <p style="font-size:14px;color:#344B4F;line-height:1.95;margin:0;text-align:justify;"><span leaf="">在复盘的脚步里停下，记录进入实践场景、坚持一线运转、让经验落地生根的过程。</span></p>
</section>
```


## 组件 4 编号章节 summary-heading

```html
<section style="margin:42px 22px 20px;text-align:center;">
  <span style="display:inline-block;border:1px solid #6BA8B9;border-radius:999px;padding:5px 24px;background:#FFFFFF;color:#6BA8B9;font-size:14px;font-weight:900;"><span leaf="">01　企业工作报告总结</span></span>
  <p style="font-size:10px;color:#728A8E;letter-spacing:2px;margin:6px 0 0;"><span leaf="">WORK SUMMARY</span></p>
</section>
```


## 组件 5 报告图文卡 report-card

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:1px solid #D7EBED;padding:14px;">
  <span leaf=""><img src="图片URL" alt="报告图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <p style="font-size:12px;color:#8ECAD8;font-weight:900;margin:12px 0 8px;"><span leaf="">2025 年度记录图片</span></p>
  <p style="font-size:14px;color:#344B4F;line-height:1.9;margin:0;text-align:justify;"><span leaf="">年度总结说明占位，适合放阶段成果、团队行动和后续方向。</span></p>
</section>
```


## 组件 6 蓝底要点 work-point

```html
<section style="margin:0 22px 18px;background:#EEF9FB;border-left:4px solid #6BA8B9;padding:14px 16px;">
  <p style="font-size:13px;color:#6BA8B9;font-weight:900;margin:0 0 6px;"><span leaf="">01　转型方向</span></p>
  <p style="font-size:14px;color:#344B4F;line-height:1.85;margin:0;text-align:justify;"><span leaf="">工作要点说明占位，适合放总结、改进和经验沉淀。</span></p>
</section>
```


## 组件 7 图片组 image-pair-summary

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:1px solid #D7EBED;padding:14px;">
  <span leaf=""><img src="图片URL" alt="总结主图" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <section style="display:flex;margin-top:10px;">
    <section style="flex:1;margin-right:8px;"><span leaf=""><img src="图片URL" alt="总结小图一" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
    <section style="flex:1;"><span leaf=""><img src="图片URL" alt="总结小图二" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
  </section>
</section>
```


## 组件 8 模板说明 template-note

```html
<section style="margin:36px 22px 30px;text-align:center;color:#6BA8B9;">
  <p style="font-size:16px;font-weight:900;letter-spacing:2px;margin:0 0 12px;"><span leaf="">【模板说明】</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">标题层级 / 内容结构 / 图片说明 / 文字排版</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">可按实际内容替换使用</span></p>
</section>
```


## 组件 9 正文段落 paragraph

```html
<p style="margin:0 22px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#344B4F;">
  <span leaf="">这是一段用于展示正文节奏的说明文字，适合承载</span><span style="border-bottom:2px solid #F2C94C;font-weight:700;color:#344B4F;"><span leaf="">正文关键词</span></span><span leaf="">、补充解释和自然过渡。</span>
</p>
```


## 组件 10 提示卡 note-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #D7EBED;border-left:4px solid #6BA8B9;border-radius:0 12px 12px 0;padding:15px 18px;">
  <p style="font-size:12px;color:#6BA8B9;font-weight:900;letter-spacing:2px;margin:0 0 7px;"><span leaf="">NOTE</span></p>
  <p style="font-size:14px;color:#344B4F;line-height:1.85;margin:0;text-align:justify;"><span leaf="">提示内容占位，用来放注意事项、行动建议或编辑说明。</span></p>
</section>
```


## 组件 11 图片卡 image-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #D7EBED;border-radius:14px;padding:8px;text-align:center;box-shadow:0 6px 16px rgba(15,23,42,0.06);">
  <span leaf=""><img src="图片URL" alt="图片占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#728A8E;text-align:center;margin:0 22px 24px;"><span leaf="">图片说明文字</span></p>
```


## 组件 12 数据表格 data-table

```html
<section style="margin:0 22px 26px;overflow-x:auto;border:1px solid #D7EBED;border-radius:12px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#6BA8B9;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">维度</span></th>
        <th style="background:#6BA8B9;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">说明</span></th>
        <th style="background:#6BA8B9;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">状态</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #D7EBED;color:#344B4F;"><span leaf="">要点</span></td>
        <td style="padding:10px;border-bottom:1px solid #D7EBED;color:#344B4F;"><span leaf="">结构说明占位</span></td>
        <td style="padding:10px;border-bottom:1px solid #D7EBED;color:#6BA8B9;font-weight:800;"><span leaf="">完成</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#344B4F;"><span leaf="">补充</span></td>
        <td style="padding:10px;color:#344B4F;"><span leaf="">补充说明占位</span></td>
        <td style="padding:10px;color:#6BA8B9;font-weight:800;"><span leaf="">跟进</span></td>
      </tr>
    </tbody>
  </table>
</section>
```


## 组件 13 结尾互动 footer-cta

```html
<section style="margin:34px 22px 30px;background:#FFFFFF;border:1px solid #D7EBED;border-radius:16px;padding:20px 18px;text-align:center;">
  <p style="font-size:14px;color:#344B4F;line-height:1.9;margin:0 0 8px;"><span leaf="">我是 {{作者名}}，{{简介}}。</span></p>
  <p style="font-size:14px;color:#344B4F;font-weight:800;line-height:1.8;margin:0;"><span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span></p>
</section>
```


## 组件 14 行内样式 / 主色加粗

```html
<strong style="color:#6BA8B9;"><span leaf="">核心概念</span></strong>
```


## 组件 15 行内样式 / 正文下划线

```html
<span style="border-bottom:2px solid #F2C94C;font-weight:700;color:#344B4F;"><span leaf="">正文关键词</span></span>
```


## 组件 16 行内样式 / 标签高亮

```html
<span style="background:#F2C94C;color:#344B4F;padding:2px 8px;border-radius:999px;font-weight:800;"><span leaf="">标签占位</span></span>
```


## 组件 17 行内样式 / 行内代码

```html
<span style="background:#FFFFFF;color:#6BA8B9;border:1px solid #D7EBED;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```


---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#F8FCFB;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#344B4F;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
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
