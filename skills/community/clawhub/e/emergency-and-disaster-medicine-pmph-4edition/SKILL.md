---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 8b767896aea246352c7184810403e325_1302d8f8f84311f1b0e9525400dc9a98
    ReservedCode1: A5A3i9LaOGdpOMfo9A8GLFgAuMr7+vJx0ADtB0JnrasYSuYGQKyKrYFH3o8WuEomzLhCNcn+mFaU9/d5UANOSqmhFkqB+0DvZASiaLa2EY60pzR4ttvNcubB+5gohYkMZlIv3xRV40E7dD+QqAomkun3Fz10J4egb8v4dQ4zJfhNbV2JdRyFxzY/J/o=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 8b767896aea246352c7184810403e325_1302d8f8f84311f1b0e9525400dc9a98
    ReservedCode2: A5A3i9LaOGdpOMfo9A8GLFgAuMr7+vJx0ADtB0JnrasYSuYGQKyKrYFH3o8WuEomzLhCNcn+mFaU9/d5UANOSqmhFkqB+0DvZASiaLa2EY60pzR4ttvNcubB+5gohYkMZlIv3xRV40E7dD+QqAomkun3Fz10J4egb8v4dQ4zJfhNbV2JdRyFxzY/J/o=
---



# 急诊与灾难医学 Emergency and Disaster Medicine-PMPH-4ed

> 教材：人民卫生出版社《急诊与灾难医学》第4版 ｜ 主题 22 个 ｜ 临床技能 82 项 ｜ 术语表见 `glossary.json`

## 路由规则（先查表，再进目录）

1. 收到问题后，先用问题里的疾病名 / 操作名 / 关键词在下方表格中定位主题目录；
2. 读取该主题的 `SKILL.md`，用「检索关键词」与要点标题定位到具体条；
3. 需要完整字段时读取该主题的 `references.md`；
4. 机器检索可直接读 `index.json`（`term_index` 为关键词 → 主题目录映射）。

## 主题检索表

| 主题目录 | 中文主题 | 技能数 | 检索关键词 |
|---------|---------|-------|-----------|
| `emergency-assessment-triage/` | 急诊评估与救治总则 | 2 | 急诊原则、生命支持、病情评估、急诊流程、动态评估、灾难分拣 |
| `fever-infection/` | 急性发热与急性感染 | 4 | 社区获得性肺炎、诊断标准、胸部影像学、CAP、病原体、经验性治疗、暴露史、急诊、发热、退热 |
| `dizziness-vertigo/` | 急性眩晕的定位识别 | 2 | 急诊、眩晕、中枢性、鉴别、周围性、HINTS |
| `hypoglycemia-metabolic/` | 低血糖等代谢急症 | 2 | 内分泌、低血糖、诊断、急诊 |
| `seizure-emergency/` | 抽搐与癫痫持续状态 | 2 | 急诊、抽搐、抗癫痫、气道、持续状态、抢救 |
| `dyspnea-pulmonary/` | 呼吸困难与肺部急症 | 4 | 呼吸困难、肺栓塞、诊断标准、用药方案、哮喘、肺功能、哮喘急性发作、急诊处理、支气管扩张剂、糖皮质激素 |
| `arrhythmia/` | 心悸与心律失常 | 4 | 心律失常、急诊用药、心血管、缓慢性心律失常、起搏器、急诊处理、室性心动过速、心电图诊断、电复律 |
| `chest-pain-acs/` | 急性胸痛与急性冠脉综合征 | 2 | 急诊、胸痛、心血管、诊断、ACS |
| `abdominal-pain/` | 急性腹痛 | 2 | 急性腹痛、炎症性腹痛、鉴别诊断、急诊处理、危重评估 |
| `back-limb-pain/` | 腰背及四肢疼痛 | 2 | 急诊处理、治疗原则、腰背痛、体格检查、诊断标准、腰椎间盘突出症 |
| `hemorrhage/` | 出血急症 | 6 | 咯血、诊断标准、急诊处理、用药方案、止血、消化道出血、失血量评估、活动性出血、内镜检查、血尿 |
| `vomiting-diarrhea/` | 呕吐与腹泻 | 2 | 呕吐、急诊处理、液体复苏、鉴别诊断、病史采集 |
| `renal-urinary-emergency/` | 肾脏与泌尿系统急症 | 6 | 急性尿潴留、导尿、膀胱造瘘、急诊处理、尿潴留、无尿、鉴别诊断、膀胱超声、肾内科、少尿无尿 |
| `shock/` | 休克救治 | 2 | 感染性休克、液体复苏、急救处理、过敏性休克、肾上腺素 |
| `poisoning/` | 急性中毒 | 4 | 食物中毒、病原学诊断、鉴别诊断、肉毒中毒、抗毒素、急救处理、急性中毒、诊断标准、有机磷、治疗原则 |
| `environmental-injury/` | 环境及理化因素损伤 | 8 | 毒蛇咬伤、鉴别要点、现场评估、急救处理、抗蛇毒血清、淹溺、现场急救、心肺复苏、热射病、降温治疗 |
| `mods-sepsis/` | 多器官功能障碍综合征与脓毒症 | 4 | MODS、循环支持、呼吸支持、氧代谢、应激性溃疡、胃肠保护、营养支持、危重症、诊断、评分 |
| `cpr-resuscitation/` | 心肺复苏与高级心血管生命支持 | 2 | 心肺复苏、用药方案、急救 |
| `trauma-emergency/` | 创伤急救 | 6 | 烧伤、复合伤、创伤急救、挤压伤、筋膜隔室综合征、创伤评分、院前急救、分诊、批量伤员、分拣 |
| `disaster-medicine/` | 灾难医学总论与救援组织 | 6 | 灾难医学、救援分期、应急管理、预防、培训、传染病防控、公共卫生、灾难伦理、检伤分类、资源分配 |
| `disaster-rescue-operations/` | 各类灾难的现场医学救援 | 8 | 辐射事故、分级标准、卫生应急、现场急救、去污洗消、核辐射救援、矿难救援、瓦斯爆炸、安全监测、现场撤离 |
| `disaster-psychology/` | 灾难心理救援 | 2 | 灾难心理救援、心理干预、精神卫生、危机干预、自杀预防、社区心理服务 |

## 目录结构

```
emergency-and-disaster-medicine-pmph-4edition/
├── SKILL.md          # 本文件：技能包入口与主题检索表
├── index.json        # 机读检索索引（关键词 → 主题目录）
├── glossary.json     # 术语表（按出现频次排序）
├── README.md         # 中文说明（另有 EN / JP / FR / RU 版）
├── emergency-assessment-triage/
│   ├── SKILL.md      # 急诊评估与救治总则（要点 2 条）
│   └── references.md # 完整字段合集
├── fever-infection/
│   ├── SKILL.md      # 急性发热与急性感染（要点 4 条）
│   └── references.md # 完整字段合集
├── dizziness-vertigo/
│   ├── SKILL.md      # 急性眩晕的定位识别（要点 2 条）
│   └── references.md # 完整字段合集
├── hypoglycemia-metabolic/
│   ├── SKILL.md      # 低血糖等代谢急症（要点 2 条）
│   └── references.md # 完整字段合集
├── seizure-emergency/
│   ├── SKILL.md      # 抽搐与癫痫持续状态（要点 2 条）
│   └── references.md # 完整字段合集
├── dyspnea-pulmonary/
│   ├── SKILL.md      # 呼吸困难与肺部急症（要点 4 条）
│   └── references.md # 完整字段合集
├── arrhythmia/
│   ├── SKILL.md      # 心悸与心律失常（要点 4 条）
│   └── references.md # 完整字段合集
├── chest-pain-acs/
│   ├── SKILL.md      # 急性胸痛与急性冠脉综合征（要点 2 条）
│   └── references.md # 完整字段合集
├── abdominal-pain/
│   ├── SKILL.md      # 急性腹痛（要点 2 条）
│   └── references.md # 完整字段合集
├── back-limb-pain/
│   ├── SKILL.md      # 腰背及四肢疼痛（要点 2 条）
│   └── references.md # 完整字段合集
├── hemorrhage/
│   ├── SKILL.md      # 出血急症（要点 6 条）
│   └── references.md # 完整字段合集
├── vomiting-diarrhea/
│   ├── SKILL.md      # 呕吐与腹泻（要点 2 条）
│   └── references.md # 完整字段合集
├── renal-urinary-emergency/
│   ├── SKILL.md      # 肾脏与泌尿系统急症（要点 6 条）
│   └── references.md # 完整字段合集
├── shock/
│   ├── SKILL.md      # 休克救治（要点 2 条）
│   └── references.md # 完整字段合集
├── poisoning/
│   ├── SKILL.md      # 急性中毒（要点 4 条）
│   └── references.md # 完整字段合集
├── environmental-injury/
│   ├── SKILL.md      # 环境及理化因素损伤（要点 8 条）
│   └── references.md # 完整字段合集
├── mods-sepsis/
│   ├── SKILL.md      # 多器官功能障碍综合征与脓毒症（要点 4 条）
│   └── references.md # 完整字段合集
├── cpr-resuscitation/
│   ├── SKILL.md      # 心肺复苏与高级心血管生命支持（要点 2 条）
│   └── references.md # 完整字段合集
├── trauma-emergency/
│   ├── SKILL.md      # 创伤急救（要点 6 条）
│   └── references.md # 完整字段合集
├── disaster-medicine/
│   ├── SKILL.md      # 灾难医学总论与救援组织（要点 6 条）
│   └── references.md # 完整字段合集
├── disaster-rescue-operations/
│   ├── SKILL.md      # 各类灾难的现场医学救援（要点 8 条）
│   └── references.md # 完整字段合集
├── disaster-psychology/
│   ├── SKILL.md      # 灾难心理救援（要点 2 条）
│   └── references.md # 完整字段合集
```

## 使用约束

- 内容仅用于医学教育与临床决策参考，不替代执业医师判断；诊断、处方、剂量与急救决策须由合格临床医生确认。
- 引用时以教材原文为准，若与最新指南冲突，以最新指南与本地方案为准。
*（内容由AI生成，仅供参考）*
