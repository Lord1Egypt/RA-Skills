# 口腔科学 Stomatology-PMPH-10ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/stomatology-pmph-10edition)


<br>
> 基于人民卫生出版社《口腔科学》第10版的临床技能手册 — 62 项核心临床技能
<br>
<br>
<img src="/assets/Stomatology.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合口腔解剖与影像、临床麻醉与并发症、拔牙与牙槽外科、颌面部感染创伤与神经疾病、修复与种植、牙周与牙体牙髓病、正畸与口腔黏膜病等核心领域，涵盖 **62 项关键临床技能**，分为 14 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《口腔科学》第10版

**⚠️风险⚠️**：该技能涵盖口腔科学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
stomatology-pmph-10edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── oral-anatomy-imaging/
│   ├── SKILL.md          # 口腔解剖、美学与影像检查（6）
│   └── references.md     # 完整字段合集
├── dental-anesthesia/
│   ├── SKILL.md          # 口腔临床麻醉与并发症（3）
│   └── references.md     # 完整字段合集
├── oral-surgery-extraction/
│   ├── SKILL.md          # 牙拔除与牙槽外科（3）
│   └── references.md     # 完整字段合集
├── oral-maxillofacial-infection/
│   ├── SKILL.md          # 口腔颌面部感染（2）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 10 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `oral-anatomy-imaging` 口腔解剖、美学与影像检查 | 6 | 口腔颌面、面神经、解剖、手术、影像学、CBCT |
| `dental-anesthesia` 口腔临床麻醉与并发症 | 3 | 口腔、麻醉、解剖、口腔麻醉、晕厥、防治 |
| `oral-surgery-extraction` 牙拔除与牙槽外科 | 3 | 口腔颌面外科、牙拔除、适应证、禁忌证、口腔外科、牙根拔除 |
| `oral-maxillofacial-infection` 口腔颌面部感染 | 2 | 口腔颌面外科、骨坏死、诊断、感染、治疗 |
| `oral-maxillofacial-trauma` 口腔颌面部创伤 | 4 | 颌面外伤、挫伤、血肿、咬伤、感染预防、口腔颌面外科 |
| `maxillofacial-nerve` 颌面部神经疾病 | 8 | 口腔颌面、神经疾病、诊断、鉴别诊断、神经科、三叉神经痛 |
| `oral-cyst-salivary` 口腔颌面部囊肿与唾液腺疾病 | 4 | 口腔颌面外科、囊肿、手术、先天性囊肿、唾液腺疾病、治疗 |
| `prosthodontics-implant` 口腔修复与种植 | 7 | 牙体缺损、修复原则、组织保护、全冠、铸造金属、适应证 |
| `periodontal-disease` 牙周疾病 | 4 | 坏死性牙周病、急性期、治疗、鉴别诊断、牙周疾病、龈炎 |
| `endodontics-dental-trauma` 牙体牙髓病与牙体非龋性疾病 | 4 | 牙体、用药、预防、牙外伤、急诊、治疗 |
| `oral-mucosa` 口腔黏膜病 | 2 | 口腔黏膜病、口腔白斑病、治疗、口腔扁平苔藓 |
| `orthodontics` 口腔正畸与儿童牙列问题 | 5 | 口腔、牙列、儿童、正畸、错畸形、诊断 |
| `tmd` 颞下颌关节疾病 | 6 | 口腔科、TMD、诊断、治疗、咀嚼肌、关节盘 |
| `oral-prevention-systemic` 口腔预防与全身疾病口腔表现 | 4 | 口腔保健、预防、检查、妊娠期、治疗时机、全身系统性疾病 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install stomatology-pmph-10edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Stomatology-PMPH-10ed" (xllgreen/stomatology-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/stomatology-pmph-10edition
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
请说明「面神经颧支损伤表现」的判断依据与处理要点。
```
Answer：
```bash
要点：面神经颧支损伤表现
触发条件：IF 颧支受损伤 THEN 可出现眼睑不能闭合
处理：检查眼轮匝肌功能，记录眼睑闭合不全；必要时转诊或进一步评估。
结论：眼睑不能闭合
```
#### 2. **临床案例**
Question:
```bash
请说明「牙体缺损修复保护组织原则」的判断依据与处理要点。
```
Answer：
```bash
要点：牙体缺损修复保护组织原则
触发条件：IF进行牙体缺损修复THEN保护邻牙、软组织、牙髓，尽量保存牙体组织，预防继发龋，一次完成预备并戴暂时冠
处理：修复中防止损伤邻牙与软组织，控制高温化学细菌刺激，保存牙体组织，缩短边缘并覆盖点隙沟裂，一次完成预备，预备后戴暂时冠保护牙髓并维持间隙。
结论：修复过程应保护软硬组织并减少继发龋。
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）普通人群定期口腔检查 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：普通人群定期口腔检查
触发条件：IF 无特殊口腔疾病 THEN 每半年进行一次专业口腔检查
处理：定期口腔检查，有病早治、无病预防，了解口腔卫生状况及常见病流行情况。
结论：每半年专业口腔检查
```

**其他示例：**
- "结合教材说明 下颌下区手术切口定位 的诊断与处理。"
- "结合教材说明 铸造金属全冠适应证 的诊断与处理。"
- "结合教材说明 妊娠期口腔治疗时机 的诊断与处理。"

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

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《口腔科学》第10版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fstomatology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
