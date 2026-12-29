---
name: mifu-orid-sheet
description: 米赋AI云校·诊断课ORID学生总结表生成器。当用户要求"做ORID总结表/复盘表/学生当堂填写表/课堂总结单"，或诊断课教案的ORID环节需要配套填写表时使用。产出单页A4学生填写版（HTML/DOCX/PDF三格式），四区块O客观事实/R感受/I诠释/D决定各带引导问题与手写横线，内置米赋官方品牌。适用于任意学科。
agent_created: true
---

# 米赋诊断课 ORID 学生总结表

生成一张诊断课结束时学生当堂手写填写的单页 A4 总结表。定位：学生自查工具，语言口语化、引导具体、留足书写空间；带米赋官方品牌。

## 流程

### 第一步：复制模板并注入品牌

1. 复制 `assets/orid-template.html` 到输出目录（命名建议：`诊断课ORID学习总结表(学生填写版).html`）。
2. 运行 `scripts/inject_logo.py` 注入官方 logo：
   ```
   python scripts/inject_logo.py <输入>.html -o <输出>_branded.html
   ```
   脚本替换 `{{LOGO_FULL}}`（品牌条完整 logo）。输出 HTML 中搜 `data:image/png;base64` 应有 1 处。

### 第二步：按需微调（可选）

模板默认通用，可直接使用。如需按学生/学科定制，只允许改以下内容，不得动版式结构：
- `.q` 引导问题里的示例词（如默写导图→写化学方程式），示例必须来自该生课堂真实活动
- 区块数量固定为 4（O/R/I/D），每块横线 3 条，标题与提示语不改

### 第三步：三格式输出

1. DOCX（html-to-docx 插件，A4，需零 warning）：
   ```
   PYTHONPATH=<tencent-docx插件>/skills/html-to-docx/scripts python -m html_to_docx convert <_branded>.html -o <成品>.docx --page-size A4
   ```
2. PDF：Edge headless `--headless --disable-gpu --no-pdf-header-footer --print-to-pdf=<成品>.pdf file:///<_branded>.html 的绝对路径`，生成到 `_tmp.pdf` 后 `os.replace` 换名（目标可能被预览锁定，带重试）。

### 第四步：核验清单（全过才交付）

- PDF 恰好 1 页、含 1 张图片（logo）
- 四个关键词在位：客观事实/感受/诠释/决定；三条官方宣传语在位（为不教而教，为自学而学 / 赋能未来的自主学习型青少年 / 让每一节课都充满成就感）
- 破折号——为 0；无时间戳（\d{2}:\d{2}）
- 跑 `de-ai-flavor` 的 `ai_scan.py`：指数达标；"赋能"仅允许出现在官方宣传语那一句
- DOCX 转换 `"warnings": []`

## 版式要点（改版式前必读）

- 单页 A4：四区块各 `page-break-inside: avoid`；横线用全角下划线 `＿` 串（class="line"，nowrap 隐藏溢出），不用边框线（docx 转换更稳）
- 品牌条 slogan 右对齐用 `position:absolute; right:` —— 禁用 `margin-left:auto`（会触发转换器丢正文的 bug）
- 页脚为三句官方宣传语组合，不得改写措辞
- D 块引导语必须保留"不要写'多刷题'，要写成可检查的动作"——这是 ORID 落地的关键约束

## 交付物清单

- `诊断课ORID学习总结表(学生填写版).docx / .pdf`（+ html 源文件留存）
- 同步到 `D:/米赋AI/教研/专题课/`（如目录存在）
