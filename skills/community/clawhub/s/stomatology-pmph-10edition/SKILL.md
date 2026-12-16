---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 8b767896aea246352c7184810403e325_0e0f4c74f84311f1b0e9525400dc9a98
    ReservedCode1: V/5Anvwl/VTY4Af7jO/GASw1BBLAkmBGIG+MvXwz+VfLIfeGYR/KKHqg5kAfBaQKEXiwfehtAT0cjdcz7EcnvFfjb0/oUZxJHPMQjaguW07zAaseD+7URxiLYpRNzvRONxxp5VW55D4WmYeDn50gqpPw+7xLcilDAKAJeYWi3BFTsGdFK9rxVrvl3ms=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 8b767896aea246352c7184810403e325_0e0f4c74f84311f1b0e9525400dc9a98
    ReservedCode2: V/5Anvwl/VTY4Af7jO/GASw1BBLAkmBGIG+MvXwz+VfLIfeGYR/KKHqg5kAfBaQKEXiwfehtAT0cjdcz7EcnvFfjb0/oUZxJHPMQjaguW07zAaseD+7URxiLYpRNzvRONxxp5VW55D4WmYeDn50gqpPw+7xLcilDAKAJeYWi3BFTsGdFK9rxVrvl3ms=
---



# 口腔科学 Stomatology-PMPH-10ed

> 教材：人民卫生出版社《口腔科学》第10版 ｜ 主题 14 个 ｜ 临床技能 62 项 ｜ 术语表见 `glossary.json`

## 路由规则（先查表，再进目录）

1. 收到问题后，先用问题里的疾病名 / 操作名 / 关键词在下方表格中定位主题目录；
2. 读取该主题的 `SKILL.md`，用「检索关键词」与要点标题定位到具体条；
3. 需要完整字段时读取该主题的 `references.md`；
4. 机器检索可直接读 `index.json`（`term_index` 为关键词 → 主题目录映射）。

## 主题检索表

| 主题目录 | 中文主题 | 技能数 | 检索关键词 |
|---------|---------|-------|-----------|
| `oral-anatomy-imaging/` | 口腔解剖、美学与影像检查 | 6 | 口腔颌面、面神经、解剖、手术、影像学、CBCT、MRI、PET-CT、口腔美学、牙齿分析 |
| `dental-anesthesia/` | 口腔临床麻醉与并发症 | 3 | 口腔、麻醉、解剖、口腔麻醉、晕厥、防治、过敏 |
| `oral-surgery-extraction/` | 牙拔除与牙槽外科 | 3 | 口腔颌面外科、牙拔除、适应证、禁忌证、口腔外科、牙根拔除、并发症防治 |
| `oral-maxillofacial-infection/` | 口腔颌面部感染 | 2 | 口腔颌面外科、骨坏死、诊断、感染、治疗 |
| `oral-maxillofacial-trauma/` | 口腔颌面部创伤 | 4 | 颌面外伤、挫伤、血肿、咬伤、感染预防、口腔颌面外科、颌面创伤、诊断、治疗 |
| `maxillofacial-nerve/` | 颌面部神经疾病 | 8 | 口腔颌面、神经疾病、诊断、鉴别诊断、神经科、三叉神经痛、体格检查、面瘫、治疗、手术 |
| `oral-cyst-salivary/` | 口腔颌面部囊肿与唾液腺疾病 | 4 | 口腔颌面外科、囊肿、手术、先天性囊肿、唾液腺疾病、治疗、鉴别诊断 |
| `prosthodontics-implant/` | 口腔修复与种植 | 7 | 牙体缺损、修复原则、组织保护、全冠、铸造金属、适应证、种植义齿、禁忌证、口腔修复、可摘局部义齿 |
| `periodontal-disease/` | 牙周疾病 | 4 | 坏死性牙周病、急性期、治疗、鉴别诊断、牙周疾病、龈炎、妊娠期龈炎 |
| `endodontics-dental-trauma/` | 牙体牙髓病与牙体非龋性疾病 | 4 | 牙体、用药、预防、牙外伤、急诊、治疗、口腔、牙体牙髓、诊断 |
| `oral-mucosa/` | 口腔黏膜病 | 2 | 口腔黏膜病、口腔白斑病、治疗、口腔扁平苔藓 |
| `orthodontics/` | 口腔正畸与儿童牙列问题 | 5 | 口腔、牙列、儿童、正畸、错畸形、诊断、功能矫治、适应证、Angle III |
| `tmd/` | 颞下颌关节疾病 | 6 | 口腔科、TMD、诊断、治疗、咀嚼肌、关节盘 |
| `oral-prevention-systemic/` | 口腔预防与全身疾病口腔表现 | 4 | 口腔保健、预防、检查、妊娠期、治疗时机、全身系统性疾病、口腔治疗、出血性疾病、内分泌疾病、感染预防 |

## 目录结构

```
stomatology-pmph-10edition/
├── SKILL.md          # 本文件：技能包入口与主题检索表
├── index.json        # 机读检索索引（关键词 → 主题目录）
├── glossary.json     # 术语表（按出现频次排序）
├── README.md         # 中文说明（另有 EN / JP / FR / RU 版）
├── oral-anatomy-imaging/
│   ├── SKILL.md      # 口腔解剖、美学与影像检查（要点 6 条）
│   └── references.md # 完整字段合集
├── dental-anesthesia/
│   ├── SKILL.md      # 口腔临床麻醉与并发症（要点 3 条）
│   └── references.md # 完整字段合集
├── oral-surgery-extraction/
│   ├── SKILL.md      # 牙拔除与牙槽外科（要点 3 条）
│   └── references.md # 完整字段合集
├── oral-maxillofacial-infection/
│   ├── SKILL.md      # 口腔颌面部感染（要点 2 条）
│   └── references.md # 完整字段合集
├── oral-maxillofacial-trauma/
│   ├── SKILL.md      # 口腔颌面部创伤（要点 4 条）
│   └── references.md # 完整字段合集
├── maxillofacial-nerve/
│   ├── SKILL.md      # 颌面部神经疾病（要点 8 条）
│   └── references.md # 完整字段合集
├── oral-cyst-salivary/
│   ├── SKILL.md      # 口腔颌面部囊肿与唾液腺疾病（要点 4 条）
│   └── references.md # 完整字段合集
├── prosthodontics-implant/
│   ├── SKILL.md      # 口腔修复与种植（要点 7 条）
│   └── references.md # 完整字段合集
├── periodontal-disease/
│   ├── SKILL.md      # 牙周疾病（要点 4 条）
│   └── references.md # 完整字段合集
├── endodontics-dental-trauma/
│   ├── SKILL.md      # 牙体牙髓病与牙体非龋性疾病（要点 4 条）
│   └── references.md # 完整字段合集
├── oral-mucosa/
│   ├── SKILL.md      # 口腔黏膜病（要点 2 条）
│   └── references.md # 完整字段合集
├── orthodontics/
│   ├── SKILL.md      # 口腔正畸与儿童牙列问题（要点 5 条）
│   └── references.md # 完整字段合集
├── tmd/
│   ├── SKILL.md      # 颞下颌关节疾病（要点 6 条）
│   └── references.md # 完整字段合集
├── oral-prevention-systemic/
│   ├── SKILL.md      # 口腔预防与全身疾病口腔表现（要点 4 条）
│   └── references.md # 完整字段合集
```

## 使用约束

- 内容仅用于医学教育与临床决策参考，不替代执业医师判断；诊断、处方、剂量与急救决策须由合格临床医生确认。
- 引用时以教材原文为准，若与最新指南冲突，以最新指南与本地方案为准。
*（内容由AI生成，仅供参考）*
