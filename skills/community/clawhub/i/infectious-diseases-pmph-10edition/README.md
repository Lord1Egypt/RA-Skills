# 传染病学 Infectious Diseases-PMPH-10ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/infectious-diseases-pmph-10edition)


<br>
> 基于人民卫生出版社《传染病学》第10版的临床技能手册 — 95 项核心临床技能
<br>
<br>
<img src="/assets/InfectiousDiseases.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合感染性疾病防控总论、病毒性肝炎、呼吸道与肠道病毒感染、艾滋病与性病、细菌/螺旋体/立克次体/结核与深部真菌感染、寄生虫病及脓毒症抗菌治疗等核心领域，涵盖 **95 项关键临床技能**，分为 12 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《传染病学》第10版

**⚠️风险⚠️**：该技能涵盖传染病学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
infectious-diseases-pmph-10edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── infectious-disease-control/
│   ├── SKILL.md          # 传染病防控总论（18）
│   └── references.md     # 完整字段合集
├── liver-failure-support/
│   ├── SKILL.md          # 肝衰竭与人工肝支持（5）
│   └── references.md     # 完整字段合集
├── viral-hepatitis/
│   ├── SKILL.md          # 病毒性肝炎（5）
│   └── references.md     # 完整字段合集
├── respiratory-virus/
│   ├── SKILL.md          # 呼吸道病毒感染（5）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 8 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `infectious-disease-control` 传染病防控总论 | 18 | HIV、传播途径、高危人群、暴露风险、预防、消毒 |
| `liver-failure-support` 肝衰竭与人工肝支持 | 5 | 人工肝、肝衰竭、适应证、禁忌证、血液净化、并发症 |
| `viral-hepatitis` 病毒性肝炎 | 5 | 慢性乙肝、抗病毒治疗、核苷类似物、丙型肝炎、疗效判断、巨细胞病毒 |
| `respiratory-virus` 呼吸道病毒感染 | 5 | 流感、抗病毒治疗、用药方案、麻疹、诊断、传染病 |
| `enterovirus-infection` 肠道病毒感染 | 6 | 脊髓灰质炎、临床分型、分期、诊断、鉴别诊断、治疗 |
| `vector-borne-fever` 虫媒与出血热 | 4 | 肾综合征出血热、实验室诊断、抗体检测、预防措施、疫苗接种、诊断标准 |
| `hiv-sti` 艾滋病与性传播感染 | 9 | HIV感染、诊断标准、实验室检测、儿科、艾滋病期、机会性感染 |
| `bacterial-infections` 细菌性感染 | 11 | 细菌性腹泻、抗菌治疗、细菌性痢疾、诊断标准、粪便培养、中毒型菌痢 |
| `spirochete-rickettsia` 螺旋体病与立克次体病 | 3 | 立克次体病、恙虫病、诊断、治疗 |
| `tb-deep-mycosis` 结核病与深部真菌病 | 6 | 结核病、诊断、免疫学检查、分子生物学诊断、耐药检测、念珠菌病 |
| `parasitic-disease` 寄生虫病 | 16 | 绦虫病、诊断标准、鉴别要点、药物治疗、囊尾蚴病预防、泡型棘球蚴病 |
| `sepsis-antimicrobial` 脓毒症与抗菌药物应用 | 7 | 诊断标准、败血症、血培养、治疗原则、抗菌药物、降阶梯治疗 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install infectious-diseases-pmph-10edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Infectious Diseases-PMPH-10ed" (xllgreen/infectious-diseases-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/infectious-diseases-pmph-10edition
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
请说明「HIV传播途径与高危人群识别」的判断依据与处理要点。
```
Answer：
```bash
要点：HIV传播途径与高危人群识别
触发条件：IF 需要评估HIV暴露风险、传播途径或高危人群 THEN 按性接触、血液、母婴及其他医源性暴露分类判断
处理：HIV感染者和艾滋病患者是传染源，其血液、精液、阴道分泌物、胸腔积液、腹水、脑脊液、羊水和乳汁等可含病毒。传播途径包括：①性接触传播，为主要传播途径，包括同性、异性和双性性接触，无保护性接触风险更高，风险与性伴数量、性伴感染阶段、性交方式和保护措施有关；②经血液和血制品传播，如共用针具静脉吸毒、输入被污染的血液或血制品、介入性医疗操作；③垂直传播，感染HIV的孕妇可经胎盘、产道、产后血性分泌物和哺乳传播，HIV阳性孕妇约11%～60%会发生垂直传播；④其他，如接受感染者器官移植、人工授精、污染器械，医务人员被污染针头刺伤或破损皮肤受污染。男男同性恋、静脉注射药物依赖者、多性伴者、多次接受输血或血制品者为高危人群，15～49岁发病者占80%。
结论：暴露类型为{暴露类型}；若属于性接触、血液、母婴或医源性污染暴露，则存在HIV传播风险，需进一步检测和医学评估；食物、水、昆虫或日常接触目前无传播证据。
```
#### 2. **临床案例**
Question:
```bash
请说明「HIV感染诊断标准」的判断依据与处理要点。
```
Answer：
```bash
要点：HIV感染诊断标准
触发条件：IF 受检者符合成人/青少年/18月龄以上儿童任一感染条件， OR 符合18月龄及以下儿童任一感染条件 THEN 可诊断HIV感染
处理：成人、青少年及18月龄以上儿童，符合下列1项者即可诊断HIV感染：①HIV抗体筛查试验阳性和HIV补充试验阳性，补充试验包括抗体确证试验阳性、核酸定性检测阳性或核酸定量＞5000拷贝/ml；②有流行病学史或艾滋病相关临床表现，2次HIV核酸检测均为阳性；③HIV分离试验阳性。18月龄及以下儿童，符合下列1项者即可诊断感染：①为HIV感染母亲所生和2次HIV核酸检测均为阳性，第2次检测须在出生4周后采样进行；②有医源性暴露史，HIV分离试验结果阳性或2次HIV核酸检测均为阳性；③为HIV感染母亲所生和HIV分离试验阳性。
结论：符合对应年龄组任一项条件，可诊断为HIV感染；否则不能仅凭单一筛查结果确诊。
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）败血症疑诊与确诊依据 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：败血症疑诊与确诊依据
触发条件：IF 急性高热、白细胞及中性粒细胞明显增高且不限于单一系统，或局部感染加重、抗菌治疗无效、出现迁徙病灶，或严重基础病/导管者发热(T>38℃)、低体温、低血压(收缩压<90mmHg)、少尿(<20ml/h)且不能用其他原因解释，THEN 应疑诊败血症；血和/或骨髓培养阳性可确诊。
处理：结合感染灶、挤压疮疖史、导管、基础疾病及生命体征判断；使用抗菌药物前留取血培养，必要时加做骨髓培养。培养阳性即可确诊，阴性但临床高度怀疑时应复查并积极寻找迁徙病灶。
结论：疑诊败血症；血/骨髓培养阳性确诊
```

**其他示例：**
- "结合教材说明 HIV体外抵抗力与消毒方法 的诊断与处理。"
- "结合教材说明 成人及青少年艾滋病期诊断标准 的诊断与处理。"
- "结合教材说明 败血症经验性与降阶梯治疗 的诊断与处理。"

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

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《传染病学》第10版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Finfectious-diseases-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
