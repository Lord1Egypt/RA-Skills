# 竖版 440px 手机端 SVG 会议纪要组件模板与配色速查

本文件提供免费版标准 **经典深海配色（`440px` 宽手机竖版）** 的完整自包含 SVG 组件模板。生成时严格按下列尺寸与色值拼装，确保微信、企微、飞书、钉钉点开长图一目了然且绝不叠字。

## 一、画布与排版基准

- **画布尺寸**：`viewBox="0 0 440 [H]"`，`width="100%" style="max-width: 440px;"`，背景 `<rect width="440" height="[H]" rx="16" fill="#F7F8FA"/>`
- **模块栅格**：模块宽 `400`（左右各留 `20px`），模块上下间距 `≥ 20px`，底部留白 `24px`
- **字号层级**：主标题 `19px` ｜ 模块栏标题 `15px` ｜ 子标题 `14px` ｜ 正文要点 `13px` ｜ 补充说明 `12px`；行距 `20–22px`
- **字体栈**：`font-family: 'PingFang SC', 'Microsoft YaHei', system-ui, sans-serif;`
- **折行与转义铁律**：
  - SVG `<text>` 不会自动换行，单行严格控制在 **≤ 22 个中文字符**，超长必须手动拆成多行 `<text>` 并逐行累加 `Y`（`+20px`）。
  - 文本写入前必须转义特殊符号：`&` → `&amp;`、`<` → `&lt;`、`>` → `&gt;`。

## 二、标准 XML 组件片段

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 440 [H]" width="100%" style="max-width: 440px;">
  <style>
    text { font-family: 'PingFang SC', 'Microsoft YaHei', system-ui, sans-serif; }
  </style>
  <rect width="440" height="[H]" rx="16" fill="#F7F8FA"/>

  <!-- 1. 页面标题栏（三行标题时 height 改 92） -->
  <rect x="20" y="20" width="400" height="80" rx="12" fill="#1A1A2E"/>
  <text x="220" y="48" text-anchor="middle" fill="#FFFFFF" font-size="19" font-weight="bold">会议主题</text>
  <text x="220" y="76" text-anchor="middle" fill="#A0A0B8" font-size="13">参会方 · YYYY-MM-DD</text>

  <!-- 2. 模块卡片（第二个高 12 的同色 rect 用于消除模块标题栏底部圆角） -->
  <rect x="20" y="[Y]" width="400" height="[CARD_H]" rx="12" fill="#FFFFFF" stroke="#E0E0E0" stroke-width="1"/>
  <rect x="20" y="[Y]" width="400" height="38" rx="12" fill="[色值]"/>
  <rect x="20" y="[Y+26]" width="400" height="12" fill="[色值]"/>
  <text x="36" y="[Y+25]" fill="#FFFFFF" font-size="15" font-weight="bold">模块标题</text>

  <!-- 3. 正文三层结构 -->
  <text x="36" y="[Y_TEXT]" fill="#333333" font-size="14" font-weight="bold">子议题标题</text>
  <text x="36" y="[Y_TEXT+22]" fill="#555555" font-size="13">• 正文要点（单行 ≤ 22 个中文字符）</text>
  <text x="36" y="[Y_TEXT+44]" fill="#999999" font-size="12">  补充口径或原话说明</text>

  <!-- 4. 分组待办 Checkbox（我方 #FF6B6B / 对方 #4ECDC4） -->
  <text x="36" y="[Y_ACT]" fill="#FF6B6B" font-size="13" font-weight="bold">▸ 我方待办</text>
  <rect x="36" y="[Y_ACT+10]" width="18" height="18" rx="3" fill="none" stroke="#FF6B6B" stroke-width="2"/>
  <text x="62" y="[Y_ACT+24]" fill="#333333" font-size="13">具体待办事项 · 负责人（截止日期）</text>

  <!-- 5. 时间轴条目（收官上线节点可将 #E67E22 换为 #27AE60） -->
  <rect x="36" y="[Y_TL]" width="8" height="46" rx="4" fill="#E67E22"/>
  <text x="54" y="[Y_TL+16]" fill="#333333" font-size="13" font-weight="bold">日期 / 阶段节点</text>
  <text x="54" y="[Y_TL+36]" fill="#555555" font-size="12">该阶段交付物</text>

  <!-- 6. 提示条（橙底风险 #FFF3E0/#E65100 · 绿底拍板 #E8F8F5/#1E8449 · 蓝底备注 #EBF5FB/#2471A3） -->
  <rect x="36" y="[Y_CALL]" width="368" height="32" rx="6" fill="#FFF3E0"/>
  <text x="48" y="[Y_CALL+20]" fill="#E65100" font-size="12">风险、分歧或待核实事项提示</text>

  <!-- 7. 模块内浅分割线 -->
  <rect x="36" y="[Y_DIV]" width="368" height="3" rx="1.5" fill="#F0F0F0"/>
</svg>
```

## 三、9 大候选模块与经典深海色板（每次严选 4–7 块）

| 模块 | 用途 | 标准色值 |
|---|---|---|
| 背景与目标 | 为什么开这个会、要解决什么问题 | `#95A5A6` |
| 各方诉求 | 每一方关心什么、底线条件是什么 | `#8E44AD` |
| 已确认方案 | 当场敲定的规则、报价、方案细节 | `#E74C3C` |
| 执行流程 | 落地步骤、用户路径、操作顺序 | `#27AE60` |
| 资源与分工 | 谁出什么资源、谁负责哪块 | `#4A6CF7` |
| 待确认事项 | 还没敲定的、有分歧需要会后核实的 | `#E67E22` |
| 时间节奏 | 关键里程碑、提测与上线截止日期 | `#E67E22` |
| 待办清单 | 按「我方 `#FF6B6B` / 对方 `#4ECDC4`」分组的可勾选行动项（必选） | `#1A1A2E` |
| 备注 | 背景数据、补充口径说明 | `#95A5A6` |
