---
name: mifu-learning-plan
description: 米赋AI学习方案生成器（数学/物理等各科通用）。当用户要求"做学习方案/课时计划/N课时方案"（基于诊断课报告、月考/期中试卷分析）时使用。产出家长版方案（HTML→docx+PDF双格式），固定五节结构与米赋品牌版式，支持"明确课时数"和"不明确课时数（模块制）"两种模式。触发词：学习方案、课时方案、课时计划、xx课时学习方案。
agent_created: true
---

# 米赋学习方案生成器（各科通用）

## Overview

依据学生的诊断材料（诊断课报告/逐字稿、试卷照片/PDF、月考分析）生成"学生-科目学习方案"（家长版），HTML 源文件转 docx + PDF 双格式交付，米赋品牌版式。定稿基准：林晴初20课时（2026-11-10）、李怡然15课时（2026-11-11）、朱诗博数学/物理无课时模式（2026-11-13）、许睿涵60课时（2026-11-22，总览模块制版）。

## 两种模式

- **明确课时数**：标题与文件名带"N课时"，首页信息表含"方案课时"行，总览与详细计划按课时编号（课时1、课时2…）。
- **不明确课时数**（用户 2026-11-13 要求）：标题/文件名只写"学习方案"，不出现任何课时数量；总览与详细计划用**模块制**（模块一/二…＋课题），每模块末尾"模块小测＋讲评"行；首页信息表不含"方案课时"行。

## 文档结构（固定五节，用户已定稿确认）

1. **首页**：brand-bar（logo+宣传语）→ 紫渐变 banner（标题"学生·科目学习方案"）→ 三行信息表（学生姓名/科目、年级/学校、依据材料/方案日期）→ 目录框
2. **一、学情诊断**：一句引入 + "维度/具体表现"条目表（已具备/试卷实测/主要断点/方案设计，可加"诊断课实测""学校老师分析"等行）。**禁止大段文字**（用户 2026-11-11 明确要求条理化）。
3. **二、加强方向**：两列表（方向/做法），编号①②③④⑤
4. **三、教学实施方式**："项目/安排"条目表（课堂组织/动态检验/得分率优先/解题或书写规范/错题管理/课后任务/小测与衔接）。**不要写精确到分钟的课堂时间分配**（用户 2026-11-11 要求表述笼统）。
5. **四、学习方案总览**：表（模块[合并行]/课题/核心知识点）。**按模块合并为一行一个模块（用户 2026-11-22 明确要求宽泛表述）**——课题与知识点写板块级概括（如"函数基础与知识导图""含参求参、交点与临界讨论"），**不逐课时罗列**；细粒度课时安排全部放"五、详细计划"节，总览只负责一眼看清框架。**不设教材列**——用户教材版本未知时不写任何版本与章节号（用户 2026-11-11 明确要求删除人教版表述）。
6. **五、分模块（分课时）详细计划**：每个课题一个小表，**只含两行：核心知识、课堂安排**（用户明确要求；不写对应试卷/得分技巧/答题规范/课后任务行）
7. 页脚品牌条（米赋AI+宣传语）

硬规则：
- **数据溯源纪律（2026-11-22 许睿涵案例，最高优先级）**：学情诊断/实施方式里的每条事实性表述必须能在原始材料中找到出处；**禁止从性格标签（如"ESFJ 外向"）外推行为特征**（如"被游戏分流、吃表扬、偏科语文英语强"——许睿涵案中此类虚构被用户当场质询，全量返工）；学生自述、家长观察、老师转述三源不得互相混淆归因。交付前逐条与原文比对，发现无出处表述一律删除或改挂真实出处。
- **手写批阅分数是低置信单源数据**：答题卡/试卷上手写总分在常规分辨率下易误读（许睿涵案 3/9 难辨，63 误读实为 69）。录入前高分辨率放大核对，**并向用户确认或标注"以成绩单为准"**，不得当作确定事实直接写进交付物。
- 分课时/分模块的"课堂安排"**不得提及试卷题号**，用核心知识语言表述课堂流程（例题数、变式数、我来讲、小测）
- **不提及教材版本**（除非用户明确给出教材）
- 学情诊断与教学实施方式一律条目化表格，正文段落只留一句引入
- 目录必须用 `<ul><li><a href="#secN">` 结构（见坑点），条目"一、二、三…"不带自动编号
- 章节标题 h2 带 `id="secN"` 供目录跳转
- 融入学校老师/家长等第三方分析时，写进学情诊断的独立条目行，并在信息表"依据材料"中注明
- 交付前跑 de-ai-flavor 的 ai_scan.py，破折号 ≤2

## 工作流

1. **收集学情**：读诊断课报告 docx（python-docx）、试卷照片/扫描件（pymupdf 渲染成图后逐页视觉细读，必要时左右分半提高清晰度）、月考分析截图。诊断原话（"公式记混""会做但结果不对"）原样融入学情诊断增强真实感。微信收图技巧见坑点。
2. **写 content.json**：按 `scripts/gen_plan.py` 头部注释的字段说明填内容（student/subject/grade/school/date/basis/lead/diag/directions/impl/overview/details/title_suffix）。课时数明确的把 title_suffix 设为"N课时学习方案"。
3. **生成 HTML**：`python scripts/gen_plan.py content.json -o 学生-科目学习方案.html`（自动含全部 CSS、品牌骨架、{{LOGO1/2/3}} 占位符）。
4. **注入 logo**：`python scripts/inject_logos.py <html>`（就地替换三处占位符）。
5. **一条龙构建**：`python scripts/build.py <html> -o <输出.docx>`——自动调 html_to_docx（tencent-docx 插件）转 docx、Edge headless 打印 PDF、8 秒重试替换被占用文件、输出核验数据（图片数/超链接数/破折号/PDF页数）。
6. **核验后交付**：present_files 双文件（不可用时 `explorer.exe /select,"<绝对路径>"` 弹出并选中主交付 PDF）；同步 D:/米赋AI/教研/专题课/；跑 ai_scan.py 报告 AI 味指数。

## 坑点（务必遵守，均踩过）

- **目录结构**：html-to-docx 的 toc_renderer 只认 `<nav class="doc-toc">` 内 `<ol>/<ul>` 的 `<li><a href="#id">`。用 `<div><a>` 会被**整块丢弃**（超链接数变 0）；用 `<ol>` 会在 Word 里带出 "1. 2." 编号。**必须 `<ul><li><a>` + CSS `list-style:none; padding-left:0`**。
- **CSS 陷阱**：转换器遇 `margin-left:auto` 会丢正文——需要居中/右置时用 `position:absolute; right:` 或显式 margin 值。
- **文件占用**：成品 docx/pdf 常被 Word/腾讯文档预览锁定（WinError 5），build.py 已内置 _new 暂存 + os.replace 重试；Edge 对中文文件名目标路径也可能写入失败，统一先写 `_tmp.pdf`。**注意：build.py 替换失败时只在报告里提示、新版留在 _tmp.pdf，核验时必须比对文件时间戳确认目标真被更新**（许睿涵案踩过：报告显示 PDF页数:8 但目标仍是旧版）。
- **bash 路径结尾反斜杠会转义闭引号**：`cp x "D:\dir\"` 直接语法错误，Windows 路径做 cp/目标参数一律用正斜杠 `D:/dir/`；复杂内联 python 核验脚本写临时 .py 文件执行，避免引号地狱。
- **返工流程（发现虚构/错误数据时）**：①先向用户承认无出处/误读，不辩解；②grep 定位全部出现位置（HTML+content.json+docx+pdf+归档目录）；③改源头（content.json 或 HTML），重建三格式；④DOCX（python-docx）与 PDF（pymupdf）双重 grep 核验零残留；⑤归档目录同步覆盖（旧归档同样带病，必须覆盖）。
- **venv**：WorkBuddy 的 python venv（`~/.workbuddy/binaries/python/envs/default`）可能丢失，先检查 pymupdf/python-docx 可导入，丢了就 `python -m venv --upgrade-deps` 重建 + 清华镜像装 pymupdf python-docx html-for-docx click beautifulsoup4 lxml pillow。
- **转换器位置**：`~/.workbuddy/plugins/cache/workbuddy-builtin/tencent-docx/<版本>/skills/html-to-docx/scripts`，需 PYTHONPATH 指向后 `python -m html_to_docx convert x.html -o x.docx --page-size A4`。PyPI 的 html-to-docx 包是空壳不可用。
- **微信收图**：图片以 .dat 加密存于 `D:\WeChat2\WeChat Files\<wxid>\FileStorage\Image\2026-11\`，XOR 密钥=首字节^0xFF（JPEG），按文件头（FFD8FF/89504E47）验证后逐字节异或即可还原；先用缩略图拼版（PIL montage）识别哪几张是试卷再细读。
- **AI 味**：禁用词见 de-ai-flavor skill；"赋能"只允许出现在品牌宣传语（页脚），正文禁用"兑现、保证提升、闭环、抓手"等。

## Resources

- `scripts/gen_plan.py`：**首选入口**——content.json → 完整 HTML（CSS+品牌骨架+占位符），字段说明见文件头注释
- `assets/plan-template.html`：旧版模板（林晴初20课时版式，含教材列）仅作版式参考，**新方案一律用 gen_plan.py**
- `assets/brand/logo-full.png`：米赋官方 logo
- `scripts/inject_logos.py`：注入三处 logo 占位符
- `scripts/build.py`：docx+PDF 一条龙构建与核验（自动定位转换器、处理文件占用）
