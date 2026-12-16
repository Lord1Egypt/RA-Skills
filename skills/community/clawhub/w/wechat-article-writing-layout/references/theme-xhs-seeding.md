# 公众号排版组件库 —— 小红书种草风

> **使用说明**：本组件库为「小红书种草风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：种草清单、贴纸标签、真实体验、适合/不适合判断。适合好物推荐、品牌新品、探店合集、生活方式和消费决策类文章。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：小红书种草风
主题 ID：theme-xhs-seeding
主色：#FF2442（小红书红）
深色：#22191A
浅底色：#FFF5F7
浅强调色：#FFD1DC
强调色：#FFB000
标题色：#22191A
正文色：#3F3A3A
次要文字：#9B6B73
边框色：#FFE1E8
背景色：#FFFFFF
正文下划线：border-bottom:2px solid #FFD1DC;font-weight:600;
字体偏好：pingfang
设计技巧：贴纸封面, 打卡清单, 种草标签, 适合不适合卡, 入手建议
风格特征：轻快亲近, 口碑感, 标签感强, 行动引导明确
适用场景：好物推荐, 品牌新品, 探店合集, 生活方式, 消费决策
圆角偏好：大圆角
阴影偏好：柔和阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#FFFFFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#3F3A3A;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```

## 组件 2 贴纸封面 sticker-cover

```html
<section style="margin:0 0 34px;background:#FFF5F7;border:1px solid #FFE1E8;border-radius:24px;padding:18px 18px 20px;box-shadow:0 10px 26px rgba(255,36,66,0.08);">
  <section style="display:flex;align-items:center;justify-content:space-between;margin-bottom:18px;">
    <span style="background:#FF2442;color:#FFFFFF;border-radius:999px;padding:5px 11px;font-size:11px;font-weight:900;letter-spacing:1px;"><span leaf="">种草清单</span></span>
    <span style="background:#FFFFFF;color:#FF2442;border:1px solid #FFD1DC;border-radius:999px;padding:4px 10px;font-size:11px;font-weight:800;"><span leaf="">真实体验</span></span>
  </section>
  <section style="background:#FFFFFF;border:1px solid #FFE1E8;border-radius:20px;padding:24px 20px 20px;">
    <p style="font-size:13px;color:#9B6B73;margin:0 0 10px;text-decoration:line-through;"><span leaf="">别再只堆卖点</span></p>
    <p style="font-size:27px;line-height:1.15;color:#22191A;font-weight:900;margin:0;"><span leaf="">把推荐写成</span></p>
    <p style="font-size:31px;line-height:1.12;color:#FF2442;font-weight:900;margin:0 0 14px;"><span leaf="">想立刻试试</span></p>
    <p style="font-size:14px;color:#3F3A3A;line-height:1.8;margin:0;"><span leaf="">痛点、体验、对比和入手建议放在一张清单里，读者会更容易判断是否适合自己。</span></p>
  </section>
  <section style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;">
    <span style="background:#FF2442;color:#FFFFFF;border-radius:10px;padding:5px 10px;font-size:11px;font-weight:900;"><span leaf="">#适合谁</span></span>
    <span style="background:#FFFFFF;color:#FF2442;border:1px solid #FFD1DC;border-radius:10px;padding:4px 10px;font-size:11px;font-weight:900;"><span leaf="">#真实体验</span></span>
    <span style="background:#FFF0B8;color:#7A4B00;border:1px solid #FFE08A;border-radius:10px;padding:4px 10px;font-size:11px;font-weight:900;"><span leaf="">#入手建议</span></span>
  </section>
</section>
```

## 组件 3 打卡目录 checklist-toc

```html
<section style="margin:0 20px 34px;background:#FFFFFF;border:1px solid #FFE1E8;border-radius:18px;padding:16px 16px 6px;">
  <p style="font-size:11px;color:#FF2442;letter-spacing:2px;font-weight:900;margin:0 0 12px;"><span leaf="">TODAY'S LIST</span></p>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="width:24px;height:24px;border-radius:8px;background:#FF2442;color:#FFFFFF;font-size:13px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:10px;"><span leaf="">✓</span></span>
    <section style="flex:1;border-bottom:1px dashed #FFD1DC;padding-bottom:11px;">
      <p style="font-size:14px;color:#22191A;font-weight:900;margin:0;"><span leaf="">它解决什么痛点</span></p>
      <p style="font-size:12px;color:#9B6B73;margin:3px 0 0;"><span leaf="">先让读者对号入座</span></p>
    </section>
  </section>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="width:24px;height:24px;border-radius:8px;background:#FFF1F4;color:#FF2442;font-size:13px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:10px;border:1px solid #FFD1DC;"><span leaf="">✓</span></span>
    <section style="flex:1;border-bottom:1px dashed #FFD1DC;padding-bottom:11px;">
      <p style="font-size:14px;color:#22191A;font-weight:900;margin:0;"><span leaf="">实际用起来怎么样</span></p>
      <p style="font-size:12px;color:#9B6B73;margin:3px 0 0;"><span leaf="">写感受，不只写参数</span></p>
    </section>
  </section>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="width:24px;height:24px;border-radius:8px;background:#FFF1F4;color:#FF2442;font-size:13px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:10px;border:1px solid #FFD1DC;"><span leaf="">✓</span></span>
    <section style="flex:1;">
      <p style="font-size:14px;color:#22191A;font-weight:900;margin:0;"><span leaf="">到底值不值得入手</span></p>
      <p style="font-size:12px;color:#9B6B73;margin:3px 0 0;"><span leaf="">把适合和不适合都说清楚</span></p>
    </section>
  </section>
</section>
```

## 组件 4 贴纸章节标题 sticker-heading

```html
<section style="margin:46px 20px 22px;">
  <section style="display:flex;align-items:center;gap:10px;margin-bottom:10px;">
    <span style="background:#FF2442;color:#FFFFFF;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:900;"><span leaf="">01</span></span>
    <span style="font-size:11px;color:#9B6B73;font-weight:900;letter-spacing:2px;"><span leaf="">WHY IT WORKS</span></span>
  </section>
  <h3 style="font-size:21px;color:#22191A;line-height:1.35;font-weight:900;margin:0;">
    <span leaf="">先写真实场景，再写推荐理由</span>
  </h3>
  <section style="margin-top:10px;width:100%;height:1px;background:#FFE1E8;"><span leaf=""><br></span></section>
</section>
```

结语章节编号可替换为 `END`，英文标签替换为 `FINAL PICK`。

## 组件 5 正文段落 seeding-paragraph

```html
<p style="margin:0 20px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#3F3A3A;">
  <span leaf="">种草内容要先抓住读者的</span><span style="border-bottom:2px solid #FFD1DC;font-weight:600;color:#22191A;"><span leaf="">具体使用场景</span></span><span leaf="">，再把体验、对比和适合人群讲清楚。这样推荐才不像广告，更像一次可信的购买建议。</span>
</p>
```

## 组件 6 行内样式

```html
<strong style="color:#FF2442;"><span leaf="">核心卖点</span></strong>
```

```html
<span style="border-bottom:2px solid #FFD1DC;font-weight:600;color:#22191A;"><span leaf="">正文关键词</span></span>
```

```html
<span style="background:#FFF0B8;color:#7A4B00;padding:1px 6px;border-radius:6px;font-weight:800;"><span leaf="">真实体验</span></span>
```

```html
<span style="background:#FFF1F4;color:#FF2442;border:1px solid #FFD1DC;border-radius:999px;padding:1px 8px;font-size:12px;font-weight:900;"><span leaf="">#标签</span></span>
```

## 组件 7 种草金句口碑卡 word-of-mouth

```html
<section style="margin:0 20px 24px;background:#FFF1F4;border:1px solid #FFE1E8;border-radius:18px;padding:18px;">
  <p style="margin:0 0 8px;">
    <span style="background:#FF2442;color:#FFFFFF;border-radius:999px;padding:3px 9px;font-size:11px;font-weight:900;"><span leaf="">一句话种草</span></span>
  </p>
  <p style="font-size:16px;color:#22191A;font-weight:900;line-height:1.85;margin:0;text-align:justify;">
    <span leaf="">真正有效的种草，不是夸得多，而是让读者看见自己会在什么场景用上它。</span>
  </p>
</section>
```

## 组件 8 入手判断 buy-or-not-card

```html
<section style="margin:0 20px 26px;border-radius:18px;overflow:hidden;border:1px solid #FFE1E8;background:#FFFFFF;">
  <section style="display:flex;">
    <section style="flex:1;background:#FF2442;padding:16px 12px;text-align:center;">
      <p style="font-size:13px;color:#FFFFFF;font-weight:900;margin:0 0 6px;"><span leaf="">适合入手</span></p>
      <p style="font-size:11px;color:rgba(255,255,255,0.78);line-height:1.6;margin:0;"><span leaf="">刚好有同类痛点，且愿意立刻使用</span></p>
    </section>
    <section style="flex:1;background:#FFF5F7;padding:16px 12px;text-align:center;border-left:1px solid #FFE1E8;">
      <p style="font-size:13px;color:#22191A;font-weight:900;margin:0 0 6px;"><span leaf="">可以再等等</span></p>
      <p style="font-size:11px;color:#9B6B73;line-height:1.6;margin:0;"><span leaf="">只是好奇，没有明确使用场景</span></p>
    </section>
  </section>
</section>
```

## 组件 9 体验评分 rating-card

```html
<section style="margin:0 20px 26px;background:#22191A;border-radius:20px;padding:18px;color:#FFFFFF;">
  <section style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
    <p style="font-size:11px;color:#FFD1DC;letter-spacing:2px;font-weight:900;margin:0;"><span leaf="">TRY REPORT</span></p>
    <p style="font-size:12px;color:#FFB000;font-weight:900;margin:0;"><span leaf="">4.8 / 5</span></p>
  </section>
  <p style="font-size:20px;color:#FFFFFF;font-weight:900;margin:0 0 8px;letter-spacing:1px;"><span leaf="">★★★★★</span></p>
  <p style="font-size:13px;color:#FCE7EC;line-height:1.8;margin:0;text-align:justify;">
    <span leaf="">最明显的变化是使用门槛低，第一次上手就能看到结果；但如果你更在意深度定制，需要额外评估。</span>
  </p>
</section>
```

## 组件 10 场景清单 scene-list

```html
<section style="margin:0 20px 26px;background:#FFFFFF;border:1px solid #FFE1E8;border-radius:18px;padding:16px;">
  <p style="font-size:11px;color:#FF2442;letter-spacing:2px;font-weight:900;margin:0 0 12px;"><span leaf="">SCENE CHECK</span></p>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="background:#FFF1F4;color:#FF2442;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:900;margin-right:8px;"><span leaf="">01</span></span>
    <p style="font-size:14px;color:#3F3A3A;margin:0;line-height:1.8;"><span leaf="">通勤时想快速整理信息，而不是重新打开一堆工具。</span></p>
  </section>
  <section style="display:flex;align-items:flex-start;margin-bottom:12px;">
    <span style="background:#FFF1F4;color:#FF2442;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:900;margin-right:8px;"><span leaf="">02</span></span>
    <p style="font-size:14px;color:#3F3A3A;margin:0;line-height:1.8;"><span leaf="">希望结果能直接发给朋友或同事，不想再二次加工。</span></p>
  </section>
  <section style="display:flex;align-items:flex-start;">
    <span style="background:#FFF1F4;color:#FF2442;border-radius:999px;padding:2px 8px;font-size:11px;font-weight:900;margin-right:8px;"><span leaf="">03</span></span>
    <p style="font-size:14px;color:#3F3A3A;margin:0;line-height:1.8;"><span leaf="">预算有限，但愿意为省时间的小工具付费。</span></p>
  </section>
</section>
```

## 组件 11 对比表 decision-table

```html
<section style="margin:0 20px 26px;overflow-x:auto;border:1px solid #FFE1E8;border-radius:16px;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;background:#FFFFFF;">
    <thead>
      <tr>
        <th style="background:#FFF1F4;color:#22191A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #FFE1E8;"><span leaf="">维度</span></th>
        <th style="background:#FFF1F4;color:#22191A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #FFE1E8;"><span leaf="">推荐理由</span></th>
        <th style="background:#FFF1F4;color:#22191A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #FFE1E8;"><span leaf="">注意点</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #FFE1E8;color:#3F3A3A;"><span leaf="">上手</span></td>
        <td style="padding:10px;border-bottom:1px solid #FFE1E8;color:#3F3A3A;"><span leaf="">流程很短</span></td>
        <td style="padding:10px;border-bottom:1px solid #FFE1E8;color:#9B6B73;"><span leaf="">高级设置少</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#3F3A3A;"><span leaf="">价格</span></td>
        <td style="padding:10px;color:#3F3A3A;"><span leaf="">日常使用够划算</span></td>
        <td style="padding:10px;color:#9B6B73;"><span leaf="">重度用户先试用</span></td>
      </tr>
    </tbody>
  </table>
</section>
```

## 组件 12 图片与素材 note-image

```html
<section style="margin:0 20px 24px;background:#FFF5F7;border:1px solid #FFE1E8;border-radius:20px;padding:10px;box-shadow:0 8px 20px rgba(255,36,66,0.06);">
  <section style="background:#FFFFFF;border-radius:16px;overflow:hidden;text-align:center;">
    <span leaf=""><img src="图片URL" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  </section>
</section>
<p style="font-size:12px;color:#9B6B73;text-align:center;margin:0 20px 24px;">
  <span leaf="">图片说明文字</span>
</p>
```

## 组件 13 结尾 CTA final-pick

```html
<section style="margin:36px 20px 28px;background:#FF2442;border-radius:22px;padding:22px 18px;text-align:center;box-shadow:0 10px 24px rgba(255,36,66,0.18);">
  <p style="font-size:16px;color:#FFFFFF;font-weight:900;margin:0 0 10px;line-height:1.7;">
    <span leaf="">这篇就先种草到这里。</span>
  </p>
  <p style="font-size:13px;color:#FFE1E8;margin:0;line-height:1.8;">
    <span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span>
  </p>
</section>
```

---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#FFFFFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#3F3A3A;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 1. 贴纸封面 sticker-cover -->
  <!-- 2. 打卡目录 checklist-toc -->
  <!-- 3. word-of-mouth 开头口碑卡 -->
  <!-- 4. sticker-heading + seeding-paragraph -->
  <!-- 5. buy-or-not-card / rating-card / scene-list / decision-table -->
  <!-- 6. 结语章节，编号替换为 END -->
  <!-- 7. 作者签名段落 + final-pick -->
</section>
```

## 文章类型 → 组件组合配方表

| 文章类型 | 核心组件组合 | 点缀组件 |
|---|---|---|
| 教程/操作指南 | 不推荐优先使用本主题 | scene-list、decision-table |
| 盘点/工具清单 | sticker-cover + checklist-toc + scene-list | rating-card、decision-table、final-pick |
| 观点/深度分析 | word-of-mouth + seeding-paragraph | buy-or-not-card、scene-list |
| 数据复盘/报告 | decision-table + rating-card | word-of-mouth |
| 生活/成长随笔 | sticker-cover + word-of-mouth + seeding-paragraph | scene-list、note-image |
| 案例实战 | sticker-heading + seeding-paragraph + buy-or-not-card | rating-card、decision-table |

## Markdown → 组件映射规则表

| Markdown 元素 | 对应组件 | 说明 |
|---|---|---|
| `# 标题` | sticker-cover | 封面要改写成种草标题 |
| 开头 `> 引言` | word-of-mouth | 作为一句话种草 |
| `## 章节标题` | sticker-heading | 章节编号 01/02/03，结语用 `END` |
| `### 子标题` | scene-list 或通用 3b | 小标题尽量贴纸化 |
| 普通段落 | seeding-paragraph | 每段主动标 1 到 3 个关键词 |
| `**加粗**` | 主色加粗 | 核心卖点或结论 |
| `==高亮==` | 黄色真实体验标签 | 每段少量使用 |
| `<u>下划线</u>` / `++文字++` | 正文关键词下划线 | 使用主题索引登记的下划线 CSS |
| 引用段落 | word-of-mouth | 非开头引用也可使用 |
| 并列要点 | scene-list | 适合场景、避坑点、体验点 |
| 适合/不适合 | buy-or-not-card | 消费决策类文章优先使用 |
| 评分/体验 | rating-card | 好物测评、探店、工具体验 |
| Markdown 表格 | decision-table | 对比和购买建议使用 |
| 图片 | note-image | 保留原图 URL |
| 文末 | final-pick | 作者签名段落放在 CTA 前 |
