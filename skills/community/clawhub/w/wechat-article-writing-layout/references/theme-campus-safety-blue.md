# 公众号排版组件库 —— 校园安全蓝风

> **使用说明**：本组件库为「校园安全蓝风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：浅蓝安全宣传、便签照片、丝带标题、原则清单和家校提示框。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：校园安全蓝风
主题 ID：theme-campus-safety-blue
主色：#4AAFE8
浅底色：#F5FCFF
强调色：#84D7FF
装饰色：#2F8CCB
标题色：#2B3B4A
正文色：#2B3B4A
次要文字：#6B8CA3
边框色：#BFE8FA
背景色：#F5FCFF
正文下划线：border-bottom:2px solid #84D7FF;font-weight:700;
字体偏好：pingfang
设计技巧：安全丝带, 便签照片, 原则清单, 家校提示框
风格特征：清爽可信, 学校宣传, 温和提醒, 家校共读
适用场景：校园安全、安全宣传、教育科普、家校通知、防溺水提醒
圆角偏好：中圆角
阴影偏好：轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#F5FCFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#2B3B4A;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```


## 组件 2 安全宣传封面 safety-cover

```html
<section style="margin:0 0 34px;background:#F5FCFF;padding:28px 22px;text-align:center;">
  <p style="font-size:12px;color:#6B8CA3;font-weight:800;letter-spacing:2px;margin:0 0 10px;"><span leaf="">CAMPUS SAFETY</span></p>
  <p style="font-size:24px;color:#2B3B4A;font-weight:900;line-height:1.25;margin:0;"><span leaf="">别让清凉变危险</span></p>
  <section style="margin:18px auto 0;background:#FFFFFF;border:1px solid #BFE8FA;box-shadow:0 8px 22px rgba(74,175,232,0.14);padding:10px;max-width:520px;">
    <span leaf=""><img src="图片URL" alt="安全宣传图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  </section>
</section>
```


## 组件 3 丝带标题 ribbon-heading

```html
<section style="margin:40px 22px 20px;text-align:center;">
  <section style="display:inline-block;background:#4AAFE8;color:#FFFFFF;padding:7px 22px;font-size:15px;font-weight:900;line-height:1.5;border-radius:2px;">
    <span leaf="">安全主题标题</span>
  </section>
</section>
```


## 组件 4 安全说明板 safety-board

```html
<section style="margin:0 22px 26px;background:#FFFFFF;border:1px solid #BFE8FA;padding:20px 18px;box-shadow:0 8px 18px rgba(74,175,232,0.10);">
  <p style="font-size:14px;color:#2B3B4A;line-height:1.95;margin:0 0 12px;text-align:justify;"><span leaf="">安全说明文字占位，适合放背景、风险解释和家校提醒。</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.95;margin:0;text-align:justify;"><span style="border-bottom:2px solid #84D7FF;font-weight:700;"><span leaf="">重点提示</span></span><span leaf="">要清晰、温和，也要让读者知道下一步该怎么做。</span></p>
</section>
```


## 组件 5 六不原则 rule-list

```html
<section style="margin:0 22px 26px;background:#FFFFFF;border:1px solid #BFE8FA;padding:18px;">
  <p style="font-size:12px;color:#4AAFE8;font-weight:900;letter-spacing:2px;margin:0 0 12px;text-align:center;"><span leaf="">RULES</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.9;margin:0 0 8px;"><span leaf="">1、不私自下水游泳。</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.9;margin:0 0 8px;"><span leaf="">2、不擅自与他人结伴。</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.9;margin:0;"><span leaf="">3、遇到危险及时求助。</span></p>
</section>
```


## 组件 6 照片便签 photo-note

```html
<section style="margin:0 42px 28px;background:#FFFFFF;padding:10px;border:1px solid #BFE8FA;box-shadow:0 10px 20px rgba(74,175,232,0.16);">
  <span leaf=""><img src="图片URL" alt="校园照片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <p style="font-size:12px;color:#6B8CA3;letter-spacing:2px;text-align:center;margin:12px 0 0;"><span leaf=""># SAFETY MOMENT</span></p>
</section>
```


## 组件 7 家校提示 family-tip

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:3px solid #4AAFE8;padding:18px;">
  <p style="font-size:16px;color:#2B3B4A;font-weight:900;margin:0 0 12px;line-height:1.6;"><span leaf="">家校必读：如何守护孩子安全？</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.9;margin:0;text-align:justify;"><span leaf="">把家庭提醒、学校要求和行动建议放在这里，适合做文末重点。</span></p>
</section>
```


## 组件 8 校园二维码 school-qr

```html
<section style="margin:34px 22px 30px;text-align:center;">
  <section style="width:86px;height:86px;background:#FFFFFF;border:1px solid #BFE8FA;margin:0 auto 12px;padding:6px;"><span leaf=""><img src="二维码图片URL" alt="二维码" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span></section>
  <p style="font-size:12px;color:#6B8CA3;line-height:1.8;margin:0;"><span leaf="">地址：学校信息占位</span></p>
  <p style="font-size:12px;color:#6B8CA3;line-height:1.8;margin:0;"><span leaf="">电话：联系电话占位</span></p>
</section>
```


## 组件 9 正文段落 paragraph

```html
<p style="margin:0 22px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#2B3B4A;">
  <span leaf="">这是一段用于展示正文节奏的说明文字，适合承载</span><span style="border-bottom:2px solid #84D7FF;font-weight:700;color:#2B3B4A;"><span leaf="">正文关键词</span></span><span leaf="">、补充解释和自然过渡。</span>
</p>
```


## 组件 10 提示卡 note-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #BFE8FA;border-left:4px solid #4AAFE8;border-radius:0 12px 12px 0;padding:15px 18px;">
  <p style="font-size:12px;color:#4AAFE8;font-weight:900;letter-spacing:2px;margin:0 0 7px;"><span leaf="">NOTE</span></p>
  <p style="font-size:14px;color:#2B3B4A;line-height:1.85;margin:0;text-align:justify;"><span leaf="">提示内容占位，用来放注意事项、行动建议或编辑说明。</span></p>
</section>
```


## 组件 11 图片卡 image-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #BFE8FA;border-radius:14px;padding:8px;text-align:center;box-shadow:0 6px 16px rgba(15,23,42,0.06);">
  <span leaf=""><img src="图片URL" alt="图片占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#6B8CA3;text-align:center;margin:0 22px 24px;"><span leaf="">图片说明文字</span></p>
```


## 组件 12 数据表格 data-table

```html
<section style="margin:0 22px 26px;overflow-x:auto;border:1px solid #BFE8FA;border-radius:12px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#4AAFE8;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">维度</span></th>
        <th style="background:#4AAFE8;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">说明</span></th>
        <th style="background:#4AAFE8;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">状态</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #BFE8FA;color:#2B3B4A;"><span leaf="">要点</span></td>
        <td style="padding:10px;border-bottom:1px solid #BFE8FA;color:#2B3B4A;"><span leaf="">结构说明占位</span></td>
        <td style="padding:10px;border-bottom:1px solid #BFE8FA;color:#4AAFE8;font-weight:800;"><span leaf="">完成</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#2B3B4A;"><span leaf="">补充</span></td>
        <td style="padding:10px;color:#2B3B4A;"><span leaf="">补充说明占位</span></td>
        <td style="padding:10px;color:#4AAFE8;font-weight:800;"><span leaf="">跟进</span></td>
      </tr>
    </tbody>
  </table>
</section>
```


## 组件 13 结尾互动 footer-cta

```html
<section style="margin:34px 22px 30px;background:#FFFFFF;border:1px solid #BFE8FA;border-radius:16px;padding:20px 18px;text-align:center;">
  <p style="font-size:14px;color:#2B3B4A;line-height:1.9;margin:0 0 8px;"><span leaf="">我是 {{作者名}}，{{简介}}。</span></p>
  <p style="font-size:14px;color:#2B3B4A;font-weight:800;line-height:1.8;margin:0;"><span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span></p>
</section>
```


## 组件 14 行内样式 / 主色加粗

```html
<strong style="color:#4AAFE8;"><span leaf="">核心概念</span></strong>
```


## 组件 15 行内样式 / 正文下划线

```html
<span style="border-bottom:2px solid #84D7FF;font-weight:700;color:#2B3B4A;"><span leaf="">正文关键词</span></span>
```


## 组件 16 行内样式 / 标签高亮

```html
<span style="background:#84D7FF;color:#2B3B4A;padding:2px 8px;border-radius:999px;font-weight:800;"><span leaf="">标签占位</span></span>
```


## 组件 17 行内样式 / 行内代码

```html
<span style="background:#FFFFFF;color:#4AAFE8;border:1px solid #BFE8FA;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```


---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#F5FCFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#2B3B4A;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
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
