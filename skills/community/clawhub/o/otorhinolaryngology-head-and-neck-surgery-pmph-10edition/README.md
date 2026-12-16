# 耳鼻咽喉头颈外科学 Otorhinolaryngology Head and Neck Surgery-PMPH-10ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition)


<br>
> 基于人民卫生出版社《耳鼻咽喉头颈外科学》第10版的临床技能手册 — 114 项核心临床技能
<br>
<br>
<img src="/assets/OtorhinolaryngologyHeadandNeckSurgery.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合耳科学（中耳炎、听力障碍、眩晕）、鼻科学（鼻炎鼻窦炎、鼻出血、鼻肿瘤）、咽喉炎与气道梗阻、头颈部肿瘤、气管食管急症与睡眠呼吸障碍等核心领域，涵盖 **114 项关键临床技能**，分为 22 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《耳鼻咽喉头颈外科学》第10版

**⚠️风险⚠️**：该技能涵盖耳鼻咽喉头颈外科学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
otorhinolaryngology-head-and-neck-surgery-pmph-10edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── ear-imaging-diagnostics/
│   ├── SKILL.md          # 耳部影像学检查（2）
│   └── references.md     # 完整字段合集
├── otitis-media-cholesteatoma/
│   ├── SKILL.md          # 中耳炎性疾病、胆脂瘤及耳源性并发症（7）
│   └── references.md     # 完整字段合集
├── hearing-loss-tinnitus-rehab/
│   ├── SKILL.md          # 听力障碍、耳鸣与听觉康复（11）
│   └── references.md     # 完整字段合集
├── otosclerosis-vertigo/
│   ├── SKILL.md          # 耳硬化症与眩晕疾病（6）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 18 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `ear-imaging-diagnostics` 耳部影像学检查 | 2 | 耳科学、影像学、CT、MRI、内耳 |
| `otitis-media-cholesteatoma` 中耳炎性疾病、胆脂瘤及耳源性并发症 | 7 | 分泌性中耳炎、鉴别诊断、治疗原则、耳源性面瘫、治疗、迷路炎 |
| `hearing-loss-tinnitus-rehab` 听力障碍、耳鸣与听觉康复 | 11 | 耳鸣、治疗原则、药物治疗、耳科学、诊断标准、突发性聋 |
| `otosclerosis-vertigo` 耳硬化症与眩晕疾病 | 6 | 耳硬化症、诊断、听力学、手术、治疗、耳鼻喉 |
| `ear-trauma` 耳外伤与颞骨骨折 | 2 | 耳外伤、鼓膜、治疗、颞骨骨折、急救、并发症 |
| `lateral-skull-base-tumors` 侧颅底肿瘤 | 3 | 颈静脉球体瘤、诊断、影像、手术、放射治疗、颅底症状学 |
| `facial-nerve-disorders` 面神经疾病 | 3 | 半面痉挛、诊断标准、鉴别诊断、影像学检查、药物治疗、肉毒毒素 |
| `nasal-physiology-diagnostics` 鼻的生理学、检查与解剖变异 | 4 | 鼻生理、囊性纤维化、诊断、纤毛功能、预防、影像 |
| `rhinosinusitis-rhinitis` 鼻-鼻窦炎性疾病与鼻炎 | 13 | 诊断标准、急性鼻窦炎、影像学检查、治疗原则、上颌窦穿刺、耳鼻喉 |
| `epistaxis-csf-rhinorrhea` 鼻出血与脑脊液鼻漏 | 7 | 诊断标准、实验室检查、脑脊液鼻漏、治疗原则、手术指征、鼻出血 |
| `nasal-tumors-surgery` 鼻腔鼻窦肿瘤与鼻腔手术 | 8 | 鼻内镜手术、鼻中隔偏曲、术前评估、手术要点、鼻出血、鼻内镜止血 |
| `pharyngeal-infections` 咽部感染性疾病 | 4 | 耳鼻喉、慢性扁桃体炎、诊断、扁桃体切除术、手术、诊断标准 |
| `pharyngeal-function-dysphagia` 咽功能障碍与吞咽异常 | 2 | 鉴别要点、吞咽困难、病因分类、鼻音异常、共鸣障碍 |
| `pharyngeal-tumors` 咽部肿瘤 | 2 | 鼻咽癌、诊断、活检随访、漏诊防范、扁桃体恶性肿瘤、HPV检测 |
| `laryngeal-voice-disorders` 喉功能与发声障碍 | 5 | 嗓音评估、发声功能、检测指标、鉴别要点、功能性发声障碍、心理治疗 |
| `laryngeal-benign-tumors` 喉部良性肿瘤 | 2 | 喉肿瘤、手术治疗、喉乳头状瘤、血管瘤、治疗原则 |
| `airway-obstruction-emergency` 喉阻塞与气道急症 | 12 | 呼吸功能失常、气道管理、气管切开、耳鼻咽喉科、鉴别诊断、咯血 |
| `foreign-body-endoscopy` 食管气管异物与内镜检查 | 3 | 食管异物、诊断、食管镜、支气管镜、适应证、气道疾病 |
| `head-neck-oncology` 头颈部恶性肿瘤 | 6 | 颈段食管癌、诊断标准、TNM分期、影像学检查、综合治疗、同步放化疗 |
| `thyroid-disease-surgery` 甲状腺疾病与手术 | 4 | 甲状腺手术、喉上神经保护、应用解剖、颈部B超、甲状腺结节、鉴别诊断 |
| `neck-infections-granuloma` 颈部特殊感染 | 6 | 颈淋巴结结核、抗结核治疗、淋巴结手术、鉴别诊断、梅毒、驱梅治疗 |
| `neck-trauma-emergency` 颈部创伤急救 | 2 | 颈部血管损伤、急救、手术探查、气管损伤、气道管理、创伤修复 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install otorhinolaryngology-head-and-neck-surgery-pmph-10edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Otorhinolaryngology Head and Neck Surgery-PMPH-10ed" (xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition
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
请说明「耳部CT助诊耳病」的判断依据与处理要点。
```
Answer：
```bash
要点：耳部CT助诊耳病
触发条件：IF怀疑先天性耳畸形、颞骨骨折、中耳炎症或肿瘤 THEN行耳部CT冠状位+轴位扫描
处理：耳部CT可清晰显示颞骨骨性与软组织结构，对先天性耳畸形、颞骨骨折、中耳炎症、肿瘤有较高助诊价值；冠状位+轴位结合提供普通X线无法显示的依据。
结论：CT助诊耳部疾病
```
#### 2. **临床案例**
Question:
```bash
请说明「慢性扁桃体炎诊断要点」的判断依据与处理要点。
```
Answer：
```bash
要点：慢性扁桃体炎诊断要点
触发条件：IF 患者有反复急性扁桃体炎发作史且局部见慢性充血、瘢痕或隐窝脓栓 THEN 诊断慢性扁桃体炎
处理：扁桃体大小不作为诊断依据；结合病史与局部检查，排除生理性肥大、角化症和肿瘤。
结论：诊断慢性扁桃体炎
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）颈部血管损伤急救 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：颈部血管损伤急救
触发条件：IF 颈部开放伤有活动性出血、搏动性血肿、收缩期杂音、休克或脑缺血等 THEN 立即止血复苏并手术探查修复。
处理：活动性出血立即压迫止血，迅速输血输液、补充血容量、纠正酸中毒和休克；呼吸困难者气管插管或切开；用足量敏感抗生素并注射破伤风抗毒素；疑大血管损伤者在充分备血和大血管重建准备下手术探查修复。
结论：出血控制、休克纠正、血管修复
```

**其他示例：**
- "结合教材说明 MRI钆造影显示内耳 的诊断与处理。"
- "结合教材说明 扁桃体切除术适应证 的诊断与处理。"
- "结合教材说明 开放性气管损伤处理 的诊断与处理。"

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

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《耳鼻咽喉头颈外科学》第10版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fotorhinolaryngology-head-and-neck-surgery-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/otorhinolaryngology-head-and-neck-surgery-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
