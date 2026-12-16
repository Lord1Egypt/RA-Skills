# 眼科学 Ophthalmology-PMPH-10ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/ophthalmology-pmph-10edition)


<br>
> 基于人民卫生出版社《眼科学》第10版的临床技能手册 — 72 项核心临床技能
<br>
<br>
<img src="/assets/Ophthalmology.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合眼部检查与视觉生理、眼睑与结膜病、角膜与巩膜病、青光眼、晶状体与玻璃体病、视网膜与视神经病、眼外伤与眼眶病、屈光与斜弱视等核心领域，涵盖 **72 项关键临床技能**，分为 16 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《眼科学》第10版

**⚠️风险⚠️**：该技能涵盖眼科学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
ophthalmology-pmph-10edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── eye-exam-diagnostics/
│   ├── SKILL.md          # 眼科检查与专科诊断技术（4）
│   └── references.md     # 完整字段合集
├── ophthalmic-pharmacology/
│   ├── SKILL.md          # 眼科用药与给药操作（2）
│   └── references.md     # 完整字段合集
├── dry-eye-ocular-surface/
│   ├── SKILL.md          # 干眼与眼表功能异常（2）
│   └── references.md     # 完整字段合集
├── eyelid-lacrimal/
│   ├── SKILL.md          # 眼睑与泪器疾病（4）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 12 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `eye-exam-diagnostics` 眼科检查与专科诊断技术 | 4 | 瞳孔检查、神经梅毒、鉴别诊断、斜视检查、Parks三步法、眼肌麻痹 |
| `ophthalmic-pharmacology` 眼科用药与给药操作 | 2 | 眼科用药、滴眼液、给药方法、用药安全、眼周注射、适应证 |
| `dry-eye-ocular-surface` 干眼与眼表功能异常 | 2 | 角膜病、诊断、眼表、泪膜、生理 |
| `eyelid-lacrimal` 眼睑与泪器疾病 | 4 | 睑腺炎、霰粒肿、鉴别诊断、治疗、切开排脓、抗生素 |
| `conjunctiva-cornea` 结膜与角膜疾病 | 8 | 角膜病、诊断、治疗、病毒性结膜炎、抗病毒治疗、糖皮质激素 |
| `uveitis` 葡萄膜疾病 | 4 | 前葡萄膜炎、鉴别诊断、急性闭角型青光眼、睫状肌麻痹剂、糖皮质激素、治疗原则 |
| `lens-cataract` 晶状体疾病 | 2 | 晶状体疾病、先天性白内障、手术、糖尿病性白内障、治疗 |
| `glaucoma` 青光眼 | 7 | 青光眼、诊断、筛查、急症、鉴别诊断、药源性眼病 |
| `vitreoretina` 玻璃体与视网膜疾病 | 6 | 玻璃体疾病、玻璃体积血、诊断、超声检查、治疗原则、玻璃体切割 |
| `neuro-ophthalmology` 视神经与视路疾病 | 2 | 视神经炎、免疫球蛋白、用药方案、前部缺血性视神经病变、糖皮质激素、巨细胞动脉炎 |
| `refractive-error` 屈光不正与矫治 | 4 | 远视、矫正指征、弱视预防、儿童远视、睫状肌麻痹验光、配镜处方 |
| `strabismus-amblyopia` 斜视与弱视 | 6 | 斜视、上斜肌麻痹、诊断要点、歪头试验、AV型斜视、诊断标准 |
| `orbit-tumor` 眼眶疾病与眼内眼眶肿瘤 | 8 | 眼内肿瘤、视网膜母细胞瘤、诊断、影像学检查、治疗原则、化学治疗 |
| `ocular-trauma` 眼外伤 | 4 | 眼外伤、化学烧伤、急救、结膜囊冲洗、药物治疗、并发症防治 |
| `systemic-eye-disease` 全身疾病的眼部表现 | 3 | 早产儿视网膜病变、筛查、眼底检查、治疗原则、转诊、眼科学 |
| `blindness-prevention` 防盲治盲与低视力康复 | 6 | 防盲治盲、儿童盲、预防措施、公共卫生、低视力康复、助视器 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install ophthalmology-pmph-10edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Ophthalmology-PMPH-10ed" (xllgreen/ophthalmology-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/ophthalmology-pmph-10edition
Keep the work scoped to this skill only.
After install, help me finish setup from verified skill metadata.
Use only the metadata you can verify from ClawHub; do not invent missing requirements.
Ask before making any broader environment changes.
```

### 使用方式

每个主题目录包含四部分内容：
1. **使用时机** — 何时触发该主题（`SKILL.md` 检索关键词 + 要点标题）
2. **执行步骤** — 触发条件与执行要点（`SKILL.md`）
3. **注意事项** — 禁忌、剂量与安全边界（`SKILL.md` + `references.md`）
4. **参考文档** — 完整字段与教材出处（`references.md`）

检索路径：`SKILL.md` 主题检索表 → 主题 `SKILL.md` → 主题 `references.md`；机器检索读 `index.json`。

### 提问策略

#### 1. **概念**
Question:
```bash
请说明「阿-罗瞳孔诊断要点」的判断依据与处理要点。
```
Answer：
```bash
要点：阿-罗瞳孔诊断要点
触发条件：IF 直接光反射消失而集合反射存在，THEN 判定为Argyll Robertson瞳孔，提示神经梅毒可能。
处理：先查直接对光反射，再嘱患者由注视远方改为注视15cm处示指以查集合反射；直接光反射消失、集合反射存在即为阳性，需进一步排查神经梅毒。
结论：识别阿-罗瞳孔并提示病因排查
```
#### 2. **临床案例**
Question:
```bash
请说明「玻璃体积血诊断与病因排查」的判断依据与处理要点。
```
Answer：
```bash
要点：玻璃体积血诊断与病因排查
触发条件：IF 疑似玻璃体积血或眼底不能窥见 THEN 行双眼眼底检查及眼部超声检查
处理：行双眼眼底检查寻找病因；眼底不能窥见时做眼部超声，排除视网膜脱离和眼内肿瘤；可头高位卧床休息2天后再复查眼底。
结论：明确积血病因，排除视网膜脱离及肿瘤
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）儿童盲综合防治策略 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：儿童盲综合防治策略
触发条件：IF 需防治儿童盲或存在维生素A缺乏、麻疹、新生儿结膜炎、先天/遗传性眼病、早产儿视网膜病变等风险 THEN 采取预防、治疗与康复服务相结合的综合策略。
处理：初级卫生保健中加强初级眼病保健，消灭可预防病因；对可治疗眼病实施手术等有效治疗；建立视光学和低视力服务设施。我国还应加强孕期保健、避免近亲结婚、开展遗传咨询、优生优育，并防治维生素A缺乏、早产儿视网膜病变及儿童眼外伤。
结论：可预防病因受控，可治疗眼病获处理，减少儿童盲发生
```

**其他示例：**
- "结合教材说明 Parks三步法鉴别麻痹肌 的诊断与处理。"
- "结合教材说明 玻璃体积血分层治疗原则 的诊断与处理。"
- "结合教材说明 低视力助视器适配与康复 的诊断与处理。"

## 关于作者

**小绿绿 xllgreen(https://xllgreen.github.io)** — 九江学院临床医学院学生·科技极客

## 技术支持
<br>
PDF2App项目：https://pdf2app.cn
<br>
Microsoft Visual Studio Code：https://code.visualstudio.com/
<br>
Claude Code for VS Code：https://claude.com/
© 2026 Anthropic PBC
<br>
<br>
<img src="https://cdn.deepseek.com/logo.png?x-image-process=image%2Fresize%2Cw_1920" width="130px">
<br>DeepSeek API：https://platform.deepseek.com/
© 2026 杭州深度求索人工智能基础技术研究有限公司 版权所有
<br>
<br>
<img src="https://cdn.cnbj1.fds.api.mi-img.com/aife/mimo-blog-fe/doc_build/static/image/logo.99baaffe.png" width="130px">
<br>Xiaomi Mimo API：https://platform.xiaomimimo.com/
Copyright © 2010 - 2026 Xiaomi. All Rights Reserved
<br>

## 许可证

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《眼科学》第10版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fophthalmology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/ophthalmology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/ophthalmology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/ophthalmology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
