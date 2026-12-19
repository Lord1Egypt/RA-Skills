---
name: technical-agreement-writer
description: 基于采购技术协议模板 DOCX 与设备资料（PDF/DOCX/文字），生成格式与模板完全一致的新技术协议 DOCX。当用户要求"根据XX资料修改技术协议""按模板生成XX技术协议""格式与参考协议保持一致"、填写/清空协议署名与卖方栏、或调整协议页眉日期署名时使用。核心是复制模板 OOXML 并只替换文字，确保字体、表格、分节、页眉页脚零漂移。
agent_created: true
---

# Technical Agreement Writer

## Overview

以一份既有采购技术协议 DOCX 为模板、一份设备资料为内容来源，产出新的技术协议 DOCX。
默认要求"格式与模板完全一致"——因此**不重新排版**，而是复制模板的全部 OOXML 部件，
只替换 `word/document.xml`（及页眉/文档属性）的文字。这样字体、字号、表格边框、编号、
分节、页眉页脚全部与模板逐字节相同。

## Workflow Decision Tree

```
用户提供了模板 DOCX + 设备资料？
├─ 否 → 本 skill 不适用，转通用 DOCX 创作流程
└─ 是 → 按 Step 1-6 执行
    ├─ 用户强调"格式完全一致" → 走本 skill 的模板改写（唯一正确路径）
    └─ 用户要全新版式 → 转 workbuddy-docx 生成族
```

## Step 1 — 读取资料与模板

1. **设备资料**：PDF 走 `workbuddy-pdf` skill 提文本；DOCX 走快照读取。
   提取：型号、技术参数、配置清单（编号/名称/规格/数量/品牌/作用）、
   性能特点、适用胶水/材料、适用范围、使用条件（温湿度/气压/电源/尺寸/重量）。
2. **模板结构**：
   ```bash
   python3 scripts/inspect_template.py <template.docx>
   ```
   记录 body 元素下标：封面表、修订记录表、签署表、技术正文起止、各类样式供体段落、
   页眉段落。

## Step 2 — 明确用户的填写/清空偏好

逐项确认或在无明确指示时采用默认：

| 项目 | 默认 |
|---|---|
| 买方主体 | 沿用模板（无新信息时） |
| 卖方/乙方填写栏 | 用户说不填写 → 清空；正文条款中的"卖方"角色措辞保留 |
| 编写人 / 修订人 | 用户指定（如张三）→ 填封面 PREPARED 与修订记录 Revise by，以及页眉 PREPARED BY |
| 负责 / 批准 / 发布栏 | 无指示 → 保持空白 |
| 整机型号 | 用户说不出现 → 全文正则 `型号-[\w-]+` 扫描，连近似部件型号一并去掉 |
| 日期 | 无指示 → 今日日期；用户指定 → 用指定值 |

关键区分：用户说"卖方不填写"指**填写栏位**留空；条款里的"卖方负责送货"是义务主体，
**必须保留**。详见 `references/ooxml-pitfalls.md` §6。

**编写立场**（重要）：若用户说「甲方编写」「约束乙方」「甲方口吻」，不能只改称谓——
立场、义务、验收权、索赔权都要改写。此时**必须先读 `references/party-a-voice.md`**
并按其模板重写基本情况、声明段、技术章节义务、交货验收、售后和签署段。
未说明立场时默认中立，交付时主动问一句是否需要甲方口径。

## Step 3 — 编写编辑计划 JSON

按 `references/plan-format.md` 编写 plan.json：
- `cell_edits`：封面项目名/卖方/日期、修订记录版本描述与修订人
- `paragraph_edits`：基本情况、供货范围等零散段落
- `section_replace`：技术正文整段替换，`donors` 支持段落 `{donor_index, text}` 与表格 `{table_donor_index, rows, widths}` **按顺序混排**；技术参数表、配置清单表直接写成表格 donor
- `header_string_replacements` / `header_date_edits`：页眉署名与日期
- `core_replacements`：文档属性作者/最后修改者
- `forbidden_strings` / `required_strings`：校验清单

技术正文写作原则：
- 保留模板的章节骨架（机械技术要求 → 详细参数 → 使用条件 → 其他要求 → 电控 → 备注）
- 商务章节（交货验收 / 售后 / 签署）原样保留
- 数据全部来自资料，不编造；资料缺项写"本批次资料未提供"或留白

## Step 4 — 执行改写

```bash
python3 scripts/build_from_template.py \
  --template <模板.docx> --output <输出.docx> --plan plan.json --verify-word
```

脚本自动完成：按 plan 替换文字、生成表格 donor（克隆模板表格样式）、复用模板根标签
并补回 ET 提升出来的 `xmlns:a`/`xmlns:pic` 等声明（避免 unbound prefix）、校验
`mc:Ignorable` 前缀、跨所有 XML 部件扫描禁/必填字符串、格式部件差异警告。

## Step 5 — 验证（必做）

1. **结构**：脚本内的 validate 已检查命名空间与字符串；确认无 VALIDATION FAILED。
   含表格时再看 stdout 的 `tables in document.xml:` 是否符合预期。
2. **格式部件**：确认 stderr 无 "WARN: format part changed"（页眉因改署名允许变化）。
3. **Word 实测**：
   ```powershell
   $doc = $word.Documents.Open($path, $false, $true, $false)
   $doc.Content.Text.Length
   $doc.Sections.Item(1).Headers.Item(1).Range.Text
   ```
   确认 OPEN_OK、页眉内容正确。COM 脚本 cleanup 可能被安全策略拦截，
   OPEN_OK 输出已足够判断，不必重试。
4. **刷新预览**：若用户看到的还是旧内容，先全局扫描确认文件正确，
   再 `get_pool_status` → `close_file` 关掉同路径旧实例 → `present_files` 重载。
   详见 `references/ooxml-pitfalls.md` §8。

## Step 6 — 交付

`present_files(<输出.docx>)` 打开成品。简要说明改了哪些栏位、保留了哪些措辞、
整机型号与卖方栏的处理方式，让用户确认。

## 迭代

用户后续提出署名、日期、栏位调整时，**改 plan.json 后重跑 Step 4-5**，
不要在编辑器里逐处手工替换——可复现且不会破坏格式。

## Resources

### scripts/
- `inspect_template.py` — 列出模板 body 元素下标与表格结构，用于生成 plan 的 index
- `build_from_template.py` — 按 plan 改写模板 OOXML 并校验，唯一生成入口

### references/
- `plan-format.md` — plan.json 全部字段说明与 index 取得方法
- `ooxml-pitfalls.md` — 命名空间丢失、run 拆分、paraId 重复、编辑器缓存等必踩坑与规避
- `party-a-voice.md` — 甲方口吻改写指南：称谓对照、各章节改写模板、对甲方不利让步的删除规则、模板/生成后下标差异
