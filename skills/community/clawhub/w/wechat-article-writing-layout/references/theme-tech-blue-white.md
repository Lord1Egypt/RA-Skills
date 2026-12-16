# 公众号排版组件库 —— 科技蓝白风

> **使用说明**：本组件库为「科技蓝白风」主题，所有组件使用内联样式，可直接复制粘贴到微信公众号编辑器。
>
> **设计风格**：技术报告、仪表盘、系统状态卡、蓝白留白。适合 AI 科技、SaaS 产品、工具教程、数据报告和专业方法论文章。
>
> **平台限制**：禁止 `<style>`、`<script>`、`<div>`、`class`、`id`、`position:fixed/absolute/sticky`、`display:grid`、CSS 变量和外部字体；所有文字节点必须用 `<span leaf="">` 包裹。

---

## 设计变量速查表

```
主题名称：科技蓝白风
主题 ID：theme-tech-blue-white
主色：#2563EB（科技蓝）
深色：#0F172A
浅底色：#F8FBFF
模块底色：#EFF6FF
强调色：#38BDF8
标题色：#0F172A
正文色：#1F2937
次要文字：#64748B
边框色：#D7E3F8
背景色：#FFFFFF
正文下划线：border-bottom:2px solid #BFDBFE;font-weight:600;
字体偏好：system
设计技巧：仪表盘封面, 状态摘要, 模块流程, 数据卡, 技术注释
风格特征：理性可信, 清爽留白, 信息分层, 技术报告感
适用场景：AI 科技, SaaS 产品, 工具教程, 数据报告, 专业方法论
圆角偏好：小到中圆角
阴影偏好：极轻阴影
```

## 组件 1 全局容器

```html
<section style="max-width:677px;margin:0 auto;background:#FFFFFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#1F2937;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 所有组件放在这里 -->
</section>
```

## 组件 2 仪表盘封面 dashboard-cover

```html
<section style="margin:0 0 34px;background:#0F172A;border-radius:0 0 22px 22px;overflow:hidden;">
  <section style="padding:20px 22px 18px;border-bottom:1px solid rgba(255,255,255,0.12);display:flex;align-items:center;justify-content:space-between;">
    <section>
      <p style="font-size:10px;color:#93C5FD;letter-spacing:3px;margin:0 0 5px;font-weight:800;"><span leaf="">SYSTEM BRIEF</span></p>
      <p style="font-size:12px;color:#CBD5E1;margin:0;"><span leaf="">AI PRODUCT · METHOD · DATA</span></p>
    </section>
    <section style="border:1px solid rgba(147,197,253,0.45);border-radius:999px;padding:4px 10px;background:rgba(37,99,235,0.16);">
      <span style="font-size:11px;color:#DBEAFE;font-weight:800;"><span leaf="">ONLINE</span></span>
    </section>
  </section>
  <section style="padding:30px 24px 26px;background:linear-gradient(135deg,#0F172A 0%,#172554 56%,#1E3A8A 100%);">
    <p style="font-size:12px;color:#93C5FD;margin:0 0 12px;letter-spacing:1px;font-weight:700;"><span leaf="">别把复杂工具写成说明书</span></p>
    <p style="font-size:26px;line-height:1.18;font-weight:900;color:#FFFFFF;margin:0;"><span leaf="">把复杂能力讲成</span></p>
    <p style="font-size:30px;line-height:1.12;font-weight:900;color:#7DD3FC;margin:0 0 18px;"><span leaf="">可执行路径</span></p>
    <p style="font-size:14px;color:#DCEBFF;line-height:1.8;margin:0;"><span leaf="">从场景、模块、指标到边界，让读者一眼看懂系统怎样工作。</span></p>
  </section>
  <section style="display:flex;background:#F8FBFF;">
    <section style="flex:1;padding:14px 10px;text-align:center;border-right:1px solid #D7E3F8;">
      <p style="font-size:18px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">04</span></p>
      <p style="font-size:10px;color:#64748B;margin:6px 0 0;"><span leaf="">模块</span></p>
    </section>
    <section style="flex:1;padding:14px 10px;text-align:center;border-right:1px solid #D7E3F8;">
      <p style="font-size:18px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">12min</span></p>
      <p style="font-size:10px;color:#64748B;margin:6px 0 0;"><span leaf="">阅读</span></p>
    </section>
    <section style="flex:1;padding:14px 10px;text-align:center;">
      <p style="font-size:18px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">v2</span></p>
      <p style="font-size:10px;color:#64748B;margin:6px 0 0;"><span leaf="">方法</span></p>
    </section>
  </section>
</section>
```

## 组件 3 系统目录 system-toc

```html
<section style="margin:0 20px 34px;border:1px solid #D7E3F8;border-radius:14px;background:#F8FBFF;overflow:hidden;">
  <section style="padding:12px 16px;border-bottom:1px solid #D7E3F8;background:#FFFFFF;display:flex;align-items:center;justify-content:space-between;">
    <p style="font-size:11px;color:#2563EB;font-weight:900;letter-spacing:2px;margin:0;"><span leaf="">EXECUTION MAP</span></p>
    <p style="font-size:10px;color:#64748B;margin:0;"><span leaf="">3 STEPS</span></p>
  </section>
  <section style="padding:14px 16px;">
    <section style="display:flex;align-items:flex-start;margin-bottom:14px;">
      <span style="width:28px;height:28px;border-radius:8px;background:#2563EB;color:#FFFFFF;font-size:12px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:12px;"><span leaf="">01</span></span>
      <section style="flex:1;border-bottom:1px solid #D7E3F8;padding-bottom:12px;">
        <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0 0 4px;"><span leaf="">先定义场景</span></p>
        <p style="font-size:12px;color:#64748B;margin:0;line-height:1.6;"><span leaf="">用户是谁，问题在哪里，触发条件是什么。</span></p>
      </section>
    </section>
    <section style="display:flex;align-items:flex-start;margin-bottom:14px;">
      <span style="width:28px;height:28px;border-radius:8px;background:#EFF6FF;color:#2563EB;font-size:12px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:12px;border:1px solid #BFDBFE;"><span leaf="">02</span></span>
      <section style="flex:1;border-bottom:1px solid #D7E3F8;padding-bottom:12px;">
        <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0 0 4px;"><span leaf="">再拆模块</span></p>
        <p style="font-size:12px;color:#64748B;margin:0;line-height:1.6;"><span leaf="">输入、处理、输出和失败兜底分开讲。</span></p>
      </section>
    </section>
    <section style="display:flex;align-items:flex-start;">
      <span style="width:28px;height:28px;border-radius:8px;background:#EFF6FF;color:#2563EB;font-size:12px;font-weight:900;display:inline-flex;align-items:center;justify-content:center;margin-right:12px;border:1px solid #BFDBFE;"><span leaf="">03</span></span>
      <section style="flex:1;">
        <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0 0 4px;"><span leaf="">最后给指标</span></p>
        <p style="font-size:12px;color:#64748B;margin:0;line-height:1.6;"><span leaf="">用效果、成本、边界帮读者判断是否值得采用。</span></p>
      </section>
    </section>
  </section>
</section>
```

## 组件 4 章节标题 module-heading

```html
<section style="margin:48px 20px 22px;">
  <section style="display:flex;align-items:center;margin-bottom:10px;">
    <span style="font-size:11px;color:#2563EB;font-weight:900;letter-spacing:2px;margin-right:10px;"><span leaf="">MODULE 01</span></span>
    <section style="height:1px;background:#D7E3F8;flex:1;"><span leaf=""><br></span></section>
  </section>
  <h3 style="font-size:21px;line-height:1.35;color:#0F172A;margin:0;font-weight:900;">
    <span leaf="">先把复杂问题拆成模块</span>
  </h3>
  <section style="margin-top:12px;width:84px;height:4px;background:#2563EB;border-radius:999px;"><span leaf=""><br></span></section>
</section>
```

结语章节编号可替换为 `MODULE ///`，英文标签替换为 `SUMMARY`。

## 组件 5 正文段落 report-paragraph

```html
<p style="margin:0 20px 18px;font-size:15px;line-height:1.9;text-align:justify;color:#1F2937;">
  <span leaf="">一篇科技文章要先给读者一个</span><span style="border-bottom:2px solid #BFDBFE;font-weight:600;color:#0F172A;"><span leaf="">可扫描的理解框架</span></span><span leaf="">，再逐步展开功能、场景、指标和限制。读者需要的不是术语堆叠，而是清楚知道下一步该看哪里。</span>
</p>
```

## 组件 6 行内样式

```html
<strong style="color:#2563EB;"><span leaf="">核心概念</span></strong>
```

```html
<span style="border-bottom:2px solid #BFDBFE;font-weight:600;color:#0F172A;"><span leaf="">正文关键词</span></span>
```

```html
<span style="background:#EFF6FF;color:#0F172A;padding:1px 6px;border-radius:5px;border:1px solid #BFDBFE;font-weight:700;"><span leaf="">状态标签</span></span>
```

```html
<span style="background:#F1F5F9;color:#0F172A;padding:2px 6px;border-radius:4px;font-family:ui-monospace,Menlo,Monaco,Consolas,monospace;font-size:13px;"><span leaf="">inline_code</span></span>
```

## 组件 7 技术结论 callout-result

```html
<section style="margin:0 20px 24px;background:#F8FBFF;border:1px solid #D7E3F8;border-radius:12px;overflow:hidden;">
  <section style="background:#EFF6FF;border-bottom:1px solid #D7E3F8;padding:9px 14px;display:flex;align-items:center;justify-content:space-between;">
    <p style="font-size:11px;color:#2563EB;font-weight:900;letter-spacing:2px;margin:0;"><span leaf="">KEY RESULT</span></p>
    <p style="font-size:10px;color:#64748B;margin:0;"><span leaf="">VERIFIED</span></p>
  </section>
  <p style="font-size:15px;color:#0F172A;font-weight:800;margin:0;padding:15px 16px;line-height:1.85;text-align:justify;">
    <span leaf="">科技文章最重要的不是炫技，而是让读者快速理解系统怎样工作、何时有效、何处失效。</span>
  </p>
</section>
```

## 组件 8 模块流程 architecture-flow

```html
<section style="margin:0 20px 26px;background:#FFFFFF;border:1px solid #D7E3F8;border-radius:14px;padding:16px;">
  <p style="font-size:11px;color:#64748B;letter-spacing:2px;font-weight:900;margin:0 0 12px;"><span leaf="">ARCHITECTURE FLOW</span></p>
  <section style="display:flex;align-items:center;">
    <section style="flex:1;background:#EFF6FF;border:1px solid #BFDBFE;border-radius:10px;padding:12px 8px;text-align:center;">
      <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0;"><span leaf="">输入</span></p>
      <p style="font-size:10px;color:#64748B;margin:4px 0 0;"><span leaf="">需求与数据</span></p>
    </section>
    <span style="padding:0 8px;color:#2563EB;font-weight:900;font-size:14px;"><span leaf="">→</span></span>
    <section style="flex:1;background:#2563EB;border-radius:10px;padding:12px 8px;text-align:center;">
      <p style="font-size:14px;color:#FFFFFF;font-weight:900;margin:0;"><span leaf="">处理</span></p>
      <p style="font-size:10px;color:#DBEAFE;margin:4px 0 0;"><span leaf="">模型与规则</span></p>
    </section>
    <span style="padding:0 8px;color:#2563EB;font-weight:900;font-size:14px;"><span leaf="">→</span></span>
    <section style="flex:1;background:#EFF6FF;border:1px solid #BFDBFE;border-radius:10px;padding:12px 8px;text-align:center;">
      <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0;"><span leaf="">输出</span></p>
      <p style="font-size:10px;color:#64748B;margin:4px 0 0;"><span leaf="">结果与边界</span></p>
    </section>
  </section>
</section>
```

## 组件 9 数据摘要 metric-panel

```html
<section style="margin:0 20px 26px;border:1px solid #D7E3F8;border-radius:14px;overflow:hidden;background:#FFFFFF;">
  <section style="padding:12px 14px;background:#0F172A;">
    <p style="font-size:11px;color:#93C5FD;letter-spacing:2px;font-weight:900;margin:0;"><span leaf="">DATA SNAPSHOT</span></p>
  </section>
  <section style="display:flex;">
    <section style="flex:1;padding:16px 10px;text-align:center;border-right:1px solid #D7E3F8;">
      <p style="font-size:24px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">32%</span></p>
      <p style="font-size:11px;color:#64748B;margin:7px 0 0;"><span leaf="">效率提升</span></p>
    </section>
    <section style="flex:1;padding:16px 10px;text-align:center;border-right:1px solid #D7E3F8;">
      <p style="font-size:24px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">3步</span></p>
      <p style="font-size:11px;color:#64748B;margin:7px 0 0;"><span leaf="">接入路径</span></p>
    </section>
    <section style="flex:1;padding:16px 10px;text-align:center;">
      <p style="font-size:24px;color:#2563EB;font-weight:900;margin:0;line-height:1;"><span leaf="">低</span></p>
      <p style="font-size:11px;color:#64748B;margin:7px 0 0;"><span leaf="">维护成本</span></p>
    </section>
  </section>
</section>
```

## 组件 10 技术提示 protocol-note

```html
<section style="margin:0 20px 24px;padding:14px 16px;border-left:4px solid #2563EB;background:#F8FBFF;">
  <p style="margin:0 0 6px;">
    <span style="font-size:11px;color:#2563EB;font-weight:900;letter-spacing:2px;"><span leaf="">PROTOCOL NOTE</span></span>
  </p>
  <p style="font-size:14px;color:#1F2937;line-height:1.8;margin:0;text-align:justify;">
    <span leaf="">技术内容要减少空泛形容词，多给结构、条件和边界。</span>
  </p>
</section>
```

## 组件 11 对照表 spec-table

```html
<section style="margin:0 20px 26px;overflow-x:auto;border:1px solid #D7E3F8;border-radius:12px;">
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead>
      <tr>
        <th style="background:#EFF6FF;color:#0F172A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #D7E3F8;"><span leaf="">维度</span></th>
        <th style="background:#EFF6FF;color:#0F172A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #D7E3F8;"><span leaf="">说明</span></th>
        <th style="background:#EFF6FF;color:#0F172A;font-weight:900;padding:10px;text-align:left;border-bottom:1px solid #D7E3F8;"><span leaf="">判断</span></th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td style="padding:10px;border-bottom:1px solid #D7E3F8;color:#1F2937;"><span leaf="">场景</span></td>
        <td style="padding:10px;border-bottom:1px solid #D7E3F8;color:#1F2937;"><span leaf="">先确认谁会读</span></td>
        <td style="padding:10px;border-bottom:1px solid #D7E3F8;color:#2563EB;font-weight:800;"><span leaf="">必须明确</span></td>
      </tr>
      <tr>
        <td style="padding:10px;color:#1F2937;"><span leaf="">边界</span></td>
        <td style="padding:10px;color:#1F2937;"><span leaf="">说明什么情况下不可用</span></td>
        <td style="padding:10px;color:#2563EB;font-weight:800;"><span leaf="">建议前置</span></td>
      </tr>
    </tbody>
  </table>
</section>
```

## 组件 12 图片与素材 screen-frame

```html
<section style="margin:0 20px 24px;border:1px solid #D7E3F8;border-radius:14px;background:#F8FBFF;padding:10px;">
  <section style="background:#0F172A;border-radius:10px 10px 0 0;padding:7px 10px;">
    <span style="font-size:10px;color:#93C5FD;font-weight:800;letter-spacing:2px;"><span leaf="">SCREENSHOT</span></span>
  </section>
  <section style="background:#FFFFFF;border:1px solid #D7E3F8;border-top:0;border-radius:0 0 10px 10px;text-align:center;padding:8px;">
    <span leaf=""><img src="图片URL" style="max-width:100%;height:auto;display:block;margin:0 auto;"></span>
  </section>
</section>
<p style="font-size:12px;color:#64748B;text-align:center;margin:0 20px 24px;">
  <span leaf="">图片说明文字</span>
</p>
```

## 组件 13 结尾 CTA footer-brief

```html
<section style="margin:36px 20px 28px;border-top:1px solid #D7E3F8;border-bottom:1px solid #D7E3F8;padding:22px 0;text-align:center;">
  <p style="font-size:14px;color:#0F172A;font-weight:900;margin:0 0 8px;line-height:1.8;">
    <span leaf="">我是 {{作者名}}，{{简介}}。</span>
  </p>
  <p style="font-size:13px;color:#64748B;margin:0;line-height:1.8;">
    <span leaf="">如果你觉得今天这篇有收获，欢迎点赞、在看、转发三连，我们下篇见。</span>
  </p>
</section>
```

---

## 完整文章模板骨架

```html
<section style="max-width:677px;margin:0 auto;background:#FFFFFF;font-family:-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif;color:#1F2937;line-height:1.8;letter-spacing:0.2px;overflow-x:hidden;">
  <!-- 1. 仪表盘封面 dashboard-cover -->
  <!-- 2. 系统目录 system-toc -->
  <!-- 3. 技术结论 callout-result -->
  <!-- 4. module-heading + report-paragraph -->
  <!-- 5. architecture-flow / metric-panel / protocol-note / spec-table -->
  <!-- 6. 结语章节，编号替换为 MODULE /// -->
  <!-- 7. 作者签名 footer-brief -->
</section>
```

## 文章类型 → 组件组合配方表

| 文章类型 | 核心组件组合 | 点缀组件 |
|---|---|---|
| 教程/操作指南 | dashboard-cover + system-toc + module-heading + report-paragraph | protocol-note、architecture-flow、screen-frame |
| 盘点/工具清单 | dashboard-cover + system-toc + metric-panel | spec-table、callout-result |
| 观点/深度分析 | callout-result + module-heading + report-paragraph | protocol-note、metric-panel |
| 数据复盘/报告 | dashboard-cover + metric-panel + spec-table | protocol-note、callout-result |
| 生活/成长随笔 | 不推荐优先使用本主题 | callout-result、report-paragraph |
| 案例实战 | dashboard-cover + architecture-flow + spec-table | screen-frame、protocol-note |

## Markdown → 组件映射规则表

| Markdown 元素 | 对应组件 | 说明 |
|---|---|---|
| `# 标题` | dashboard-cover | 封面标题改写为技术报告式表达 |
| 开头 `> 引言` | callout-result | 作为核心结论或技术判断 |
| `## 章节标题` | module-heading | 章节编号 `MODULE 01/02/03`，结语用 `MODULE ///` |
| `### 子标题` | protocol-note 或通用 3a | 技术注意事项优先用 protocol-note |
| 普通段落 | report-paragraph | 每段主动标 1 到 3 个关键词 |
| `**加粗**` | 主色加粗 | 核心概念或关键结论 |
| `==高亮==` | 状态标签 | 少量使用 |
| `<u>下划线</u>` / `++文字++` | 正文关键词下划线 | 使用主题索引登记的下划线 CSS |
| 引用段落 | callout-result | 非开头引用也可使用 |
| 并列流程 | architecture-flow | 三步流程优先使用 |
| 数据/指标 | metric-panel 或 spec-table | 多指标用 metric-panel，明细用表格 |
| Markdown 表格 | spec-table | 信息密度高时使用 |
| 图片 | screen-frame | 保留原图 URL |
| 文末 | footer-brief | 作者签名和互动引导合并为唯一尾部 |
