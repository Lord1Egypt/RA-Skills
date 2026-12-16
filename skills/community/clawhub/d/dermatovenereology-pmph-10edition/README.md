# 皮肤性病学 Dermatovenereology-PMPH-10ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/dermatovenereology-pmph-10edition)


<br>
> 基于人民卫生出版社《皮肤性病学》第10版的临床技能手册 — 60 项核心临床技能
<br>
<br>
<img src="/assets/Dermatovenereology.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合皮肤科诊断基础、皮炎湿疹、荨麻疹药疹、细菌/真菌/病毒感染性皮肤病、红斑鳞屑性与结缔组织病、皮肤肿瘤及性传播疾病等核心领域，涵盖 **60 项关键临床技能**，分为 13 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《皮肤性病学》第10版

**⚠️风险⚠️**：该技能涵盖皮肤性病学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
dermatovenereology-pmph-10edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── skin-barrier-percutaneous/
│   ├── SKILL.md          # 皮肤屏障与经皮吸收（6）
│   └── references.md     # 完整字段合集
├── diagnosis-and-examination/
│   ├── SKILL.md          # 皮肤病诊断与检查（7）
│   └── references.md     # 完整字段合集
├── drug-therapy/
│   ├── SKILL.md          # 皮肤科药物治疗（5）
│   └── references.md     # 完整字段合集
├── skin-care-prevention/
│   ├── SKILL.md          # 皮肤护理与疾病预防（4）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 9 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `skin-barrier-percutaneous` 皮肤屏障与经皮吸收 | 6 | 皮肤屏障、经皮吸收、药物安全、局部治疗、皮肤药理、屏障功能 |
| `diagnosis-and-examination` 皮肤病诊断与检查 | 7 | 皮肤病诊断、鉴别诊断、实验室检查、皮肤病、性病、症状 |
| `drug-therapy` 皮肤科药物治疗 | 5 | 外用治疗、糖皮质激素、安全用药、多形红斑、支持治疗、药疹 |
| `skin-care-prevention` 皮肤护理与疾病预防 | 4 | 皮肤美容、皮肤护理、皮肤病预防、感染性皮肤病、超敏反应 |
| `viral-skin` 病毒性皮肤病 | 2 | 带状疱疹、抗病毒、治疗、镇痛 |
| `bacterial-skin` 细菌性皮肤病 | 2 | 细菌性皮肤病、丹毒、蜂窝织炎、抗生素治疗、皮肤结核、抗结核治疗 |
| `fungal-animal-skin` 真菌与动物性皮肤病 | 6 | 真菌性皮肤病、孢子丝菌病、治疗、动物性皮肤病、疥疮、毛虫皮炎 |
| `eczema-urticaria-allergy` 皮炎湿疹与变态反应性皮肤病 | 5 | 荨麻疹、急性、抗组胺、抢救、慢性、生物制剂 |
| `pruritic-papulosquamous` 瘙痒性与红斑鳞屑性皮肤病 | 7 | 扁平苔藓、局部治疗、系统治疗、瘙痒症、诊断、鉴别诊断 |
| `connective-bullous` 结缔组织病与大疱性皮肤病 | 4 | 结缔组织病、皮肌炎、诊断、硬皮病、治疗、皮肤病 |
| `adnexal-pigment` 皮肤附属器与色素性皮肤病 | 4 | 色素性皮肤病、白癜风、治疗、黄褐斑、皮肤病、皮肤附属器疾病 |
| `genetic-neoplastic` 遗传性与肿瘤性皮肤病 | 6 | 黑素瘤、诊断、鉴别诊断、治疗、手术、皮肤肿瘤 |
| `sti` 性传播疾病 | 2 | 淋病、抗生素、用药方案、判愈标准、随访 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install dermatovenereology-pmph-10edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Dermatovenereology-PMPH-10ed" (xllgreen/dermatovenereology-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/dermatovenereology-pmph-10edition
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
请说明「角质层破坏增强吸收」的判断依据与处理要点。
```
Answer：
```bash
要点：角质层破坏增强吸收
触发条件：IF 角质层破坏或大面积皮肤缺损 THEN 皮肤吸收能力增强且水电解质丢失增加，需避免药物过量吸收并监测水电解质
处理：评估屏障状态；局部用药时减少剂量或避免高吸收部位；大面积缺损患者监测并补充水电解质，防止紊乱。
结论：屏障损伤：增强吸收/丢失，需监测
```
#### 2. **临床案例**
Question:
```bash
请说明「孢子丝菌病系统治疗」的判断依据与处理要点。
```
Answer：
```bash
要点：孢子丝菌病系统治疗
触发条件：IF确诊孢子丝菌病 THEN系统治疗
处理：伊曲康唑200～400mg/d，疗程3～6个月；或特比萘芬250mg/d；系统感染者用两性霉素B；禁忌/不耐受者局部温热40～43℃。
结论：按方案治疗并随访
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）淋病治疗方案 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：淋病治疗方案
触发条件：IF 无并发症淋病 THEN 单次头孢曲松钠1g肌注/大观霉素2g肌注(宫颈炎4g)/头孢克肟400mg口服/头孢噻肟1g肌注; IF 咽炎/妊娠/成人眼炎 THEN 头孢曲松钠1g或头孢噻肟1g单次; IF 新生儿眼炎 THEN 头孢曲松钠25-50mg/kg/d×3天; IF 复杂淋病 THEN 头孢曲松钠1g/d或大观霉素4g/d×≥10天
处理：按类型选药：无并发症单次；咽炎/妊娠/成人眼炎单次头孢；新生儿眼炎3天；盆腔炎/播散/附睾等连续≥10天。
结论：按类型选择淋病治疗方案
```

**其他示例：**
- "结合教材说明 密闭封包提高吸收 的诊断与处理。"
- "结合教材说明 疥疮局部治疗 的诊断与处理。"
- "结合教材说明 淋病判愈标准 的诊断与处理。"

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

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《皮肤性病学》第10版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fdermatovenereology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
