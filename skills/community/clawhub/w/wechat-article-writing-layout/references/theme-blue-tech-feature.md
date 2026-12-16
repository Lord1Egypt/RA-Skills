# 公众号排版组件库 —— 蓝色科技专题风

> **使用说明**：本组件库为「蓝色科技专题风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：蓝白科技专题、几何弧形、栏目条、创新标签和模块化图文卡。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：蓝色科技专题风
主题 ID：theme-blue-tech-feature
主色：#1F7CCF
浅底色：#F5F7FA
强调色：#F4C542
装饰色：#0E5EA8
标题色：#3B4A59
正文色：#3B4A59
次要文字：#7A8794
边框色：#D9E7F4
背景色：#F5F7FA
正文下划线：border-bottom:2px solid #F4C542;font-weight:700;
字体偏好：pingfang
设计技巧：几何弧形, 蓝色栏目条, 科技卡片, 创新标签
风格特征：理性科技, 蓝白简洁, 稳定报告, 企业感
适用场景：科技专题、产业观察、智能制造、创新报道、企业科技宣传
圆角偏好：中圆角
阴影偏好：轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#F5F7FA;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#3B4A59;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```


## 组件 2 几何科技封面 tech-cover

```html
<section style="margin:0 0 34px;background:#FFFFFF;padding:30px 22px 22px;">
  <section style="height:58px;text-align:right;"><span style="display:inline-block;width:82px;height:58px;background:#1F7CCF;border-radius:0 0 0 48px;"><span leaf=""><br></span></span></section>
  <p style="font-size:24px;color:#1F7CCF;font-weight:900;line-height:1.35;margin:0 0 8px;text-align:center;"><span leaf="">智能领航未来</span></p>
  <p style="font-size:20px;color:#1F7CCF;font-weight:900;line-height:1.35;margin:0;text-align:center;"><span leaf="">创新驱动前行</span></p>
  <p style="display:block;background:#F4C542;color:#3B4A59;font-size:12px;font-weight:900;margin:12px auto 0;padding:4px 12px;text-align:center;max-width:260px;"><span leaf="">TECH FEATURE PLACEHOLDER</span></p>
</section>
```


## 组件 3 科技导语 intro-box

```html
<section style="margin:0 22px 30px;background:#FFFFFF;border:2px solid #1F7CCF;padding:18px;">
  <p style="font-size:14px;color:#3B4A59;line-height:1.95;margin:0;text-align:justify;"><span leaf="">科技专题导语占位，适合放趋势判断、背景说明和核心观点。</span></p>
</section>
```


## 组件 4 蓝色栏目条 tech-ribbon

```html
<section style="margin:0 22px 24px;text-align:center;">
  <span style="display:inline-block;background:#1F7CCF;color:#FFFFFF;padding:8px 22px;font-size:15px;font-weight:900;border:4px solid #FFFFFF;box-shadow:0 0 0 1px #D9E7F4;"><span leaf="">智能科技栏目标题</span></span>
</section>
```


## 组件 5 科技图文卡 tech-image-card

```html
<section style="margin:0 22px 28px;background:#FFFFFF;border:1px solid #D9E7F4;padding:14px;box-shadow:0 8px 18px rgba(31,124,207,0.08);">
  <span leaf=""><img src="图片URL" alt="科技图片" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  <p style="font-size:14px;color:#3B4A59;line-height:1.9;margin:14px 0 0;text-align:justify;"><span leaf="">图文说明占位，适合展示城市、产业、设备或趋势图片。</span></p>
</section>
```


## 组件 6 创新标签 innovation-tag

```html
<p style="margin:24px 22px 12px;text-align:center;">
  <span style="color:#F4C542;font-weight:900;margin-right:8px;"><span leaf="">▶</span></span>
  <span style="font-size:15px;color:#1F7CCF;font-weight:900;border-bottom:2px solid #F4C542;"><span leaf="">慧融创新</span></span>
  <span style="font-size:10px;color:#7A8794;letter-spacing:1px;margin-left:6px;"><span leaf="">INNOVATION</span></span>
</p>
```


## 组件 7 科技要点列表 tech-list

```html
<section style="margin:0 22px 28px;background:#FFFFFF;padding:16px;border-left:4px solid #1F7CCF;">
  <p style="font-size:14px;color:#3B4A59;line-height:1.9;margin:0 0 10px;"><span leaf="">智能系统从实验室走向真实场景。</span></p>
  <p style="font-size:14px;color:#3B4A59;line-height:1.9;margin:0 0 10px;"><span leaf="">产业协同让技术价值被持续放大。</span></p>
  <p style="font-size:14px;color:#3B4A59;line-height:1.9;margin:0;"><span leaf="">长期竞争力来自稳定迭代。</span></p>
</section>
```


## 组件 8 版权说明 credit-block

```html
<section style="margin:34px 22px 30px;text-align:center;color:#7A8794;">
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">文｜作者名占位</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">素材｜来源说明占位</span></p>
  <p style="font-size:12px;line-height:1.9;margin:0;"><span leaf="">转载请注明出处</span></p>
</section>
```


## 组件 9 正文段落 paragraph

```html
<p style="margin:0 22px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#3B4A59;">
  <span leaf="">这是一段用于展示正文节奏的说明文字，适合承载</span><span style="border-bottom:2px solid #F4C542;font-weight:700;color:#3B4A59;"><span leaf="">正文关键词</span></span><span leaf="">、补充解释和自然过渡。</span>
</p>
```


## 组件 10 提示卡 note-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #D9E7F4;border-left:4px solid #1F7CCF;border-radius:0 12px 12px 0;padding:15px 18px;">
  <p style="font-size:12px;color:#1F7CCF;font-weight:900;letter-spacing:2px;margin:0 0 7px;"><span leaf="">NOTE</span></p>
  <p style="font-size:14px;color:#3B4A59;line-height:1.85;margin:0;text-align:justify;"><span leaf="">提示内容占位，用来放注意事项、行动建议或编辑说明。</span></p>
</section>
```


## 组件 11 图片卡 image-card

```html
<section style="margin:0 22px 24px;background:#FFFFFF;border:1px solid #D9E7F4;border-radius:14px;padding:8px;text-align:center;box-shadow:0 6px 16px rgba(15,23,42,0.06);">
  <span leaf=""><img src="图片URL" alt="图片占位" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#7A8794;text-align:center;margin:0 22px 24px;"><span leaf="">图片说明文字</span></p>
```


## 组件 12 数据表格 data-table

```html
<section style="margin:0 22px 26px;overflow-x:auto;border:1px solid #D9E7F4;border-radius:12px;background:#FFFFFF;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#1F7CCF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">维度</span></th>
        <th style="background:#1F7CCF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">说明</span></th>
        <th style="background:#1F7CCF;color:#FFFFFF;font-weight:900;padding:10px;text-align:left;"><span leaf="">状态</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #D9E7F4;color:#3B4A59;"><span leaf="">要点</span></td>
        <td style="padding:10px;border-bottom:1px solid #D9E7F4;color:#3B4A59;"><span leaf="">结构说明占位</span></td>
        <td style="padding:10px;border-bottom:1px solid #D9E7F4;color:#1F7CCF;font-weight:800;"><span leaf="">完成</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#3B4A59;"><span leaf="">补充</span></td>
        <td style="padding:10px;color:#3B4A59;"><span leaf="">补充说明占位</span></td>
        <td style="padding:10px;color:#1F7CCF;font-weight:800;"><span leaf="">跟进</span></td>
      </tr>
    </tbody>
  </table>
</section>
```


## 组件 13 结尾互动 footer-cta

```html
<section style="margin:34px 22px 30px;background:#FFFFFF;border:1px solid #D9E7F4;border-radius:16px;padding:20px 18px;text-align:center;">
  <p style="font-size:14px;color:#3B4A59;line-height:1.9;margin:0 0 8px;"><span leaf="">我是 {{作者名}}，{{简介}}。</span></p>
  <p style="font-size:14px;color:#3B4A59;font-weight:800;line-height:1.8;margin:0;"><span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span></p>
</section>
```


## 组件 14 行内样式 / 主色加粗

```html
<strong style="color:#1F7CCF;"><span leaf="">核心概念</span></strong>
```


## 组件 15 行内样式 / 正文下划线

```html
<span style="border-bottom:2px solid #F4C542;font-weight:700;color:#3B4A59;"><span leaf="">正文关键词</span></span>
```


## 组件 16 行内样式 / 标签高亮

```html
<span style="background:#F4C542;color:#3B4A59;padding:2px 8px;border-radius:999px;font-weight:800;"><span leaf="">标签占位</span></span>
```


## 组件 17 行内样式 / 行内代码

```html
<span style="background:#FFFFFF;color:#1F7CCF;border:1px solid #D9E7F4;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```


---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#F5F7FA;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#3B4A59;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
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
