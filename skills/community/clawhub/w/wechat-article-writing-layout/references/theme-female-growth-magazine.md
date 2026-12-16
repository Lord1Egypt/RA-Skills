# 公众号排版组件库 —— 女性成长杂志风

> **使用说明**：本组件库为「女性成长杂志风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：杂志专栏、温柔留白、拉页语录、书信式结尾。适合女性成长、职业规划、情绪复盘、读书笔记和生活方式长文。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：女性成长杂志风
主题 ID：theme-female-growth-magazine
主色：#C08497（玫瑰豆沙）
深色：#2F2026
浅底色：#FFFCFD
浅强调色：#F3C6D3
强调色：#B4536F
标题色：#2F2026
正文色：#4B3B40
次要文字：#9A7883
边框色：#F2DDE4
背景色：#FFFCFD
正文下划线：border-bottom:2px solid #F3C6D3;font-weight:600;
字体偏好：system + Georgia
设计技巧：杂志刊头, 专栏索引, 拉页语录, 书信卡片, 温柔清单
风格特征：温柔有力量, 叙事感, 细腻留白, 成长陪伴
适用场景：女性成长, 职业规划, 情绪复盘, 读书笔记, 生活方式专栏
圆角偏好：柔和圆角
阴影偏好：低饱和轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#FFFCFD;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#4B3B40;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```

## 组件 2 杂志刊头 magazine-cover

```html
<section style="margin:0 0 42px;background:#FFFCFD;padding:30px 22px 28px;border-bottom:1px solid #F2DDE4;">
  <section style="border-top:2px solid #2F2026;border-bottom:1px solid #F2DDE4;padding:12px 0;margin-bottom:28px;display:flex;align-items:center;justify-content:space-between;">
    <span style="font-size:11px;color:#2F2026;font-weight:900;letter-spacing:3px;"><span leaf="">GROWTH JOURNAL</span></span>
    <span style="font-size:11px;color:#9A7883;font-weight:700;"><span leaf="">VOL. 03</span></span>
  </section>
  <p style="font-size:13px;color:#9A7883;margin:0 0 14px;letter-spacing:1px;"><span leaf="">别把成长写成鸡血</span></p>
  <p style="font-family:Georgia,'Times New Roman',serif;font-size:34px;line-height:1.12;color:#2F2026;font-weight:700;margin:0;"><span leaf="">把经历整理成</span></p>
  <p style="font-family:Georgia,'Times New Roman',serif;font-size:38px;line-height:1.08;color:#C08497;font-weight:700;margin:0 0 18px;"><span leaf="">温柔答案</span></p>
  <section style="display:flex;gap:14px;align-items:flex-start;">
    <section style="width:44px;border-top:3px solid #B4536F;margin-top:10px;"><span leaf=""><br></span></section>
    <p style="flex:1;font-size:14px;color:#4B3B40;line-height:1.9;margin:0;text-align:justify;">
      <span leaf="">不是把自己逼得更紧，而是更诚实地理解自己，然后做出更清醒的选择。</span>
    </p>
  </section>
</section>
```

## 组件 3 专栏索引 column-index

```html
<section style="margin:0 24px 42px;">
  <p style="font-size:11px;color:#C08497;letter-spacing:3px;font-weight:900;margin:0 0 14px;"><span leaf="">IN THIS ISSUE</span></p>
  <section style="border-top:1px solid #F2DDE4;">
    <section style="display:flex;align-items:baseline;padding:14px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:24px;color:#C08497;font-weight:700;margin-right:16px;"><span leaf="">01</span></span>
      <section style="flex:1;">
        <p style="font-size:15px;color:#2F2026;font-weight:900;margin:0 0 3px;"><span leaf="">看见情绪</span></p>
        <p style="font-size:12px;color:#9A7883;margin:0;"><span leaf="">先承认真实感受</span></p>
      </section>
    </section>
    <section style="display:flex;align-items:baseline;padding:14px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:24px;color:#C08497;font-weight:700;margin-right:16px;"><span leaf="">02</span></span>
      <section style="flex:1;">
        <p style="font-size:15px;color:#2F2026;font-weight:900;margin:0 0 3px;"><span leaf="">重新选择</span></p>
        <p style="font-size:12px;color:#9A7883;margin:0;"><span leaf="">把注意力拿回来</span></p>
      </section>
    </section>
    <section style="display:flex;align-items:baseline;padding:14px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:24px;color:#C08497;font-weight:700;margin-right:16px;"><span leaf="">03</span></span>
      <section style="flex:1;">
        <p style="font-size:15px;color:#2F2026;font-weight:900;margin:0 0 3px;"><span leaf="">温柔行动</span></p>
        <p style="font-size:12px;color:#9A7883;margin:0;"><span leaf="">从一件小事开始</span></p>
      </section>
    </section>
  </section>
</section>
```

## 组件 4 杂志章节标题 editorial-heading

```html
<section style="margin:54px 24px 26px;">
  <p style="font-family:Georgia,'Times New Roman',serif;font-size:52px;color:#F3C6D3;line-height:0.9;margin:0 0 -4px;font-weight:700;"><span leaf="">01</span></p>
  <p style="font-size:11px;color:#C08497;font-weight:900;letter-spacing:3px;margin:0 0 8px;"><span leaf="">SELF · GROWTH</span></p>
  <h3 style="font-size:22px;color:#2F2026;line-height:1.35;font-weight:900;margin:0;">
    <span leaf="">先看见自己，再决定下一步</span>
  </h3>
  <section style="width:42px;height:2px;background:#C08497;margin-top:14px;"><span leaf=""><br></span></section>
</section>
```

结语章节编号可替换为 `∞`，英文标签替换为 `LETTER`。

## 组件 5 正文段落 magazine-paragraph

```html
<p style="margin:0 24px 22px;font-size:15px;line-height:2;text-align:justify;color:#4B3B40;">
  <span leaf="">女性成长类文章要保留</span><span style="border-bottom:2px solid #F3C6D3;font-weight:600;color:#2F2026;"><span leaf="">真实的情绪纹理</span></span><span leaf="">，也要给出可执行的行动方向。温柔不是模糊，力量也不必总是用强硬表达。</span>
</p>
```

## 组件 6 首字下沉段落 dropcap-paragraph

```html
<p style="margin:0 24px 24px;font-size:15px;line-height:2;text-align:justify;color:#4B3B40;">
  <span style="font-family:Georgia,'Times New Roman',serif;font-size:42px;line-height:1;color:#C08497;font-weight:700;margin-right:6px;"><span leaf="">成</span></span><span leaf="">长不是把自己修理成另一个样子，而是在一次次选择里，慢慢分辨什么才真正适合自己。</span>
</p>
```

## 组件 7 行内样式

```html
<strong style="color:#C08497;"><span leaf="">核心概念</span></strong>
```

```html
<span style="border-bottom:2px solid #F3C6D3;font-weight:600;color:#2F2026;"><span leaf="">正文关键词</span></span>
```

```html
<span style="background:#FFF0F4;color:#2F2026;padding:1px 6px;border-radius:4px;font-weight:700;"><span leaf="">温柔提醒</span></span>
```

```html
<span style="color:#9A7883;text-decoration:line-through;"><span leaf="">旧叙事</span></span>
```

## 组件 8 拉页语录 pull-quote

```html
<section style="margin:8px 24px 30px;padding:28px 18px;border-top:1px solid #F2DDE4;border-bottom:1px solid #F2DDE4;text-align:center;">
  <p style="font-family:Georgia,'Times New Roman',serif;font-size:22px;color:#2F2026;line-height:1.65;font-weight:700;margin:0 0 12px;">
    <span leaf="">成长不是把自己逼得更紧，而是更诚实地理解自己。</span>
  </p>
  <p style="font-size:12px;color:#9A7883;letter-spacing:2px;margin:0;"><span leaf="">A NOTE TO SELF</span></p>
</section>
```

## 组件 9 私人笔记 note-card

```html
<section style="margin:0 24px 28px;background:#FFFFFF;border:1px solid #F2DDE4;border-radius:18px;padding:18px;box-shadow:0 8px 22px rgba(192,132,151,0.08);">
  <p style="font-size:11px;color:#C08497;letter-spacing:2px;font-weight:900;margin:0 0 10px;"><span leaf="">PRIVATE NOTE</span></p>
  <p style="font-size:14px;color:#4B3B40;line-height:1.95;margin:0;text-align:justify;">
    <span leaf="">如果现在的你已经很累，先不要急着证明自己。把注意力放回一件可以完成的小事上，恢复掌控感比立刻变强更重要。</span>
  </p>
</section>
```

## 组件 10 温柔清单 gentle-list

```html
<section style="margin:0 24px 30px;">
  <p style="font-size:11px;color:#C08497;letter-spacing:3px;font-weight:900;margin:0 0 12px;"><span leaf="">GENTLE ACTIONS</span></p>
  <section style="border-top:1px solid #F2DDE4;">
    <section style="display:flex;align-items:flex-start;padding:13px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:18px;color:#C08497;font-weight:700;margin-right:12px;"><span leaf="">01</span></span>
      <p style="font-size:14px;color:#4B3B40;margin:0;line-height:1.85;"><span leaf="">写下此刻最真实的感受，不急着给它一个正确答案。</span></p>
    </section>
    <section style="display:flex;align-items:flex-start;padding:13px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:18px;color:#C08497;font-weight:700;margin-right:12px;"><span leaf="">02</span></span>
      <p style="font-size:14px;color:#4B3B40;margin:0;line-height:1.85;"><span leaf="">删掉一个不必要的待办，把精力留给真正重要的事。</span></p>
    </section>
    <section style="display:flex;align-items:flex-start;padding:13px 0;border-bottom:1px solid #F2DDE4;">
      <span style="font-family:Georgia,'Times New Roman',serif;font-size:18px;color:#C08497;font-weight:700;margin-right:12px;"><span leaf="">03</span></span>
      <p style="font-size:14px;color:#4B3B40;margin:0;line-height:1.85;"><span leaf="">为下一步设一个足够小、今天就能开始的动作。</span></p>
    </section>
  </section>
</section>
```

## 组件 11 选择对照 choice-compare

```html
<section style="margin:0 24px 30px;border:1px solid #F2DDE4;border-radius:18px;overflow:hidden;background:#FFFFFF;">
  <section style="display:flex;">
    <section style="flex:1;padding:16px 12px;background:#FFF7F9;border-right:1px solid #F2DDE4;">
      <p style="font-size:13px;color:#C08497;font-weight:900;margin:0 0 8px;"><span leaf="">旧叙事</span></p>
      <p style="font-size:13px;color:#9A7883;line-height:1.8;margin:0;text-decoration:line-through;"><span leaf="">我必须立刻变得更好。</span></p>
    </section>
    <section style="flex:1;padding:16px 12px;background:#FFFFFF;">
      <p style="font-size:13px;color:#C08497;font-weight:900;margin:0 0 8px;"><span leaf="">新选择</span></p>
      <p style="font-size:13px;color:#4B3B40;line-height:1.8;margin:0;font-weight:700;"><span leaf="">我可以先照顾好此刻的自己。</span></p>
    </section>
  </section>
</section>
```

## 组件 12 图片与素材 magazine-image

```html
<section style="margin:0 24px 12px;background:#FFFFFF;border:1px solid #F2DDE4;padding:8px;text-align:center;">
  <span leaf=""><img src="图片URL" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
</section>
<p style="font-size:12px;color:#9A7883;text-align:center;margin:0 24px 28px;letter-spacing:0.5px;">
  <span leaf="">图片说明文字</span>
</p>
```

## 组件 13 书信式结尾 letter-footer

```html
<section style="margin:42px 24px 34px;padding:24px 0;border-top:1px solid #F2DDE4;border-bottom:1px solid #F2DDE4;">
  <p style="font-size:14px;color:#4B3B40;line-height:1.95;margin:0 0 14px;text-align:justify;">
    <span leaf="">我是 {{作者名}}，{{简介}}。</span>
  </p>
  <p style="font-size:14px;color:#4B3B40;line-height:1.95;margin:0;text-align:justify;">
    <span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span>
  </p>
  <p style="font-family:Georgia,'Times New Roman',serif;font-size:18px;color:#C08497;font-weight:700;margin:18px 0 0;text-align:right;">
    <span leaf="">With care</span>
  </p>
</section>
```

---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#FFFCFD;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#4B3B40;line-height:1.85;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 1. 杂志刊头 magazine-cover -->
  <!-- 2. 专栏索引 column-index -->
  <!-- 3. pull-quote 开头语录 -->
  <!-- 4. dropcap-paragraph + magazine-paragraph -->
  <!-- 5. editorial-heading + note-card / gentle-list / choice-compare -->
  <!-- 6. 结语章节，编号替换为 ∞ -->
  <!-- 7. 书信式结尾 letter-footer -->
</section>
```

## 文章类型 → 组件组合配方表

| 文章类型 | 核心组件组合 | 点缀组件 |
|---|---|---|
| 教程/操作指南 | 不推荐优先使用本主题 | gentle-list、note-card |
| 盘点/工具清单 | column-index + gentle-list | note-card、choice-compare |
| 观点/深度分析 | magazine-cover + pull-quote + editorial-heading + magazine-paragraph | note-card、choice-compare |
| 数据复盘/报告 | 不推荐优先使用本主题 | gentle-list、choice-compare |
| 生活/情感随笔 | magazine-cover + pull-quote + dropcap-paragraph + magazine-paragraph | note-card、letter-footer |
| 案例实战 | editorial-heading + magazine-paragraph + choice-compare | gentle-list、note-card |

## Markdown → 组件映射规则表

| Markdown 元素 | 对应组件 | 说明 |
|---|---|---|
| `# 标题` | magazine-cover | 封面标题改写成杂志刊头表达 |
| 开头 `> 引言` | pull-quote | 作为拉页语录 |
| `## 章节标题` | editorial-heading | 章节编号 01/02/03，结语用 `∞` |
| `### 子标题` | note-card 或通用 3a | 根据语义做专栏笔记或小标题 |
| 普通段落 | magazine-paragraph | 每段主动标 1 到 3 个关键词 |
| 首段/关键转折段 | dropcap-paragraph | 适合叙事开头，不要滥用 |
| `**加粗**` | 主色加粗 | 核心概念或关键结论 |
| `==高亮==` | 温柔提醒标签 | 少量使用 |
| `<u>下划线</u>` / `++文字++` | 正文关键词下划线 | 使用主题索引登记的下划线 CSS |
| 引用段落 | pull-quote 或 note-card | 金句用 pull-quote，说明用 note-card |
| 并列要点 | gentle-list | 行动清单、复盘步骤 |
| 对照/转变 | choice-compare | 旧叙事到新选择 |
| 图片 | magazine-image | 保留原图 URL |
| 文末 | letter-footer | 作者签名和互动引导合并为唯一尾部 |
