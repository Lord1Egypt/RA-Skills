# 急诊与灾难医学 Emergency and Disaster Medicine-PMPH-4ed
<div align="center">

> *「21世纪医学生指南」*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/emergency-and-disaster-medicine-pmph-4edition)


<br>
> 基于人民卫生出版社《急诊与灾难医学》第4版的临床技能手册 — 82 项核心临床技能
<br>
<br>
<img src="/assets/EmergencyandDisasterMedicine.png" width="260px">
<br>

何必苦苦读一本书<br>
只需输入一个问题，自动从课本中找到解决方案

<br>

**其他语言 / Other Languages:**

[English](README_EN.md) · [日本語](README_JP.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## 项目简介

本项目系统整合急危重症识别与复苏、休克与MODS、器官衰竭支持、中毒与理化损伤、创伤救治、灾难医学与批量伤员分级救治等核心领域，涵盖 **82 项关键临床技能**，分为 22 大主题分类。

**适用人群**：临床医师、医学生、规培与住院医师、公共卫生工作者

**参考教材**：人民卫生出版社《急诊与灾难医学》第4版

**⚠️风险⚠️**：该技能涵盖急诊与灾难医学相关的诊断、剂量、急诊处理与治疗决策主题，这些内容可能被误用为独立的医疗建议。

缓解措施：仅将输出作为教育或临床医生审核的参考资料使用，并根据当前官方指南、本地方案和合格专科医师核实建议。

**⚠️风险⚠️**：源内容并不始终严格执行仅限临床医生的安全界限。

缓解措施：部署系统级医疗安全政策，要求升级至合格临床医生进行诊断、开具处方、剂量分配、急诊护理及自我治疗决策。

## 项目结构

```
emergency-and-disaster-medicine-pmph-4edition/
├── SKILL.md              # 核心入口 — 主题检索表（名称/技能数/关键词）
├── index.json            # 机读检索索引（关键词 → 主题目录）
├── glossary.json         # 术语表（术语 + 出现频次）
├── README.md / README_EN.md / README_JP.md / README_FR.md / README_RU.md
├── emergency-assessment-triage/
│   ├── SKILL.md          # 急诊评估与救治总则（2）
│   └── references.md     # 完整字段合集
├── fever-infection/
│   ├── SKILL.md          # 急性发热与急性感染（4）
│   └── references.md     # 完整字段合集
├── dizziness-vertigo/
│   ├── SKILL.md          # 急性眩晕的定位识别（2）
│   └── references.md     # 完整字段合集
├── hypoglycemia-metabolic/
│   ├── SKILL.md          # 低血糖等代谢急症（2）
│   └── references.md     # 完整字段合集
└── ...                   # 其余 18 个主题目录
```

## 技能分类一览

| 分类 | 技能数 | 说明 |
|------|--------|------|
| `emergency-assessment-triage` 急诊评估与救治总则 | 2 | 急诊原则、生命支持、病情评估、急诊流程、动态评估、灾难分拣 |
| `fever-infection` 急性发热与急性感染 | 4 | 社区获得性肺炎、诊断标准、胸部影像学、CAP、病原体、经验性治疗 |
| `dizziness-vertigo` 急性眩晕的定位识别 | 2 | 急诊、眩晕、中枢性、鉴别、周围性、HINTS |
| `hypoglycemia-metabolic` 低血糖等代谢急症 | 2 | 内分泌、低血糖、诊断、急诊 |
| `seizure-emergency` 抽搐与癫痫持续状态 | 2 | 急诊、抽搐、抗癫痫、气道、持续状态、抢救 |
| `dyspnea-pulmonary` 呼吸困难与肺部急症 | 4 | 呼吸困难、肺栓塞、诊断标准、用药方案、哮喘、肺功能 |
| `arrhythmia` 心悸与心律失常 | 4 | 心律失常、急诊用药、心血管、缓慢性心律失常、起搏器、急诊处理 |
| `chest-pain-acs` 急性胸痛与急性冠脉综合征 | 2 | 急诊、胸痛、心血管、诊断、ACS |
| `abdominal-pain` 急性腹痛 | 2 | 急性腹痛、炎症性腹痛、鉴别诊断、急诊处理、危重评估 |
| `back-limb-pain` 腰背及四肢疼痛 | 2 | 急诊处理、治疗原则、腰背痛、体格检查、诊断标准、腰椎间盘突出症 |
| `hemorrhage` 出血急症 | 6 | 咯血、诊断标准、急诊处理、用药方案、止血、消化道出血 |
| `vomiting-diarrhea` 呕吐与腹泻 | 2 | 呕吐、急诊处理、液体复苏、鉴别诊断、病史采集 |
| `renal-urinary-emergency` 肾脏与泌尿系统急症 | 6 | 急性尿潴留、导尿、膀胱造瘘、急诊处理、尿潴留、无尿 |
| `shock` 休克救治 | 2 | 感染性休克、液体复苏、急救处理、过敏性休克、肾上腺素 |
| `poisoning` 急性中毒 | 4 | 食物中毒、病原学诊断、鉴别诊断、肉毒中毒、抗毒素、急救处理 |
| `environmental-injury` 环境及理化因素损伤 | 8 | 毒蛇咬伤、鉴别要点、现场评估、急救处理、抗蛇毒血清、淹溺 |
| `mods-sepsis` 多器官功能障碍综合征与脓毒症 | 4 | MODS、循环支持、呼吸支持、氧代谢、应激性溃疡、胃肠保护 |
| `cpr-resuscitation` 心肺复苏与高级心血管生命支持 | 2 | 心肺复苏、用药方案、急救 |
| `trauma-emergency` 创伤急救 | 6 | 烧伤、复合伤、创伤急救、挤压伤、筋膜隔室综合征、创伤评分 |
| `disaster-medicine` 灾难医学总论与救援组织 | 6 | 灾难医学、救援分期、应急管理、预防、培训、传染病防控 |
| `disaster-rescue-operations` 各类灾难的现场医学救援 | 8 | 辐射事故、分级标准、卫生应急、现场急救、去污洗消、核辐射救援 |
| `disaster-psychology` 灾难心理救援 | 2 | 灾难心理救援、心理干预、精神卫生、危机干预、自杀预防、社区心理服务 |

## 快速开始

### 安装

CLI：
```bash
openclaw skills install emergency-and-disaster-medicine-pmph-4edition
```

Prompt：
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Emergency and Disaster Medicine-PMPH-4ed" (xllgreen/emergency-and-disaster-medicine-pmph-4edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/emergency-and-disaster-medicine-pmph-4edition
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
请说明「急诊救命优先与ABC评估」的判断依据与处理要点。
```
Answer：
```bash
要点：急诊救命优先与ABC评估
触发条件：IF伤病员病情危重、病史不清或暂不能明确诊断，THEN立即按气道、呼吸、循环评估并优先抢救生命。
处理：先判断生命体征是否平稳；如有气道、呼吸或循环危险立即抢救，减少院前和院内延误，生命体征稳定后再行确定诊断和病因治疗。
结论：完成ABC评估并启动救命处置
```
#### 2. **临床案例**
Question:
```bash
请说明「呕吐患者初始评估与处理」的判断依据与处理要点。
```
Answer：
```bash
要点：呕吐患者初始评估与处理
触发条件：IF呕吐患者就诊，THEN先评估血流动力学和危急状况，再进行液体复苏、监护及病因对症处理。
处理：评估意识、腹部情况、神经系统体征和生命体征，询问持续时间、呕吐物有无血液及容量不足表现；建立静脉通道，容量不足者液体复苏，心电监护；持续呕吐者留置胃管，病因治疗为根本，可酌情选用镇吐药。
结论：稳定血流动力学并缓解呕吐
```
#### 3. **考试题目**
Question:
```bash
（选择题/简答）灾难心理救援启动与内容 的关键处理是什么？教材如何表述？
```
Answer：
```bash
要点：灾难心理救援启动与内容
触发条件：IF 发生灾难并启动应急救援 THEN 对相关人群实施紧急精神卫生服务
处理：由精神科医师、临床心理学家、社会工作者联合开展群体社会心理监测调控、个体应激管理疏导、心理创伤预防及精神障碍诊治、初步康复性干预。
结论：已对目标人群开展灾难心理救援服务
```

**其他示例：**
- "结合教材说明 急诊动态评估与处置流程 的诊断与处理。"
- "结合教材说明 呕吐物特征鉴别病因 的诊断与处理。"
- "结合教材说明 高风险灾民主动干预 的诊断与处理。"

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

本项目以 MIT-0 许可证发布（ClawHub 技能统一许可）。内容基于人民卫生出版社《急诊与灾难医学》第4版整理，仅供学习与临床参考，版权归原教材作者与出版社所有。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Femergency-and-disaster-medicine-pmph-4edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/emergency-and-disaster-medicine-pmph-4edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/emergency-and-disaster-medicine-pmph-4edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/emergency-and-disaster-medicine-pmph-4edition&type=date&legend=top-left" />
 </picture>
</a>
