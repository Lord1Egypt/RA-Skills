---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 8b767896aea246352c7184810403e325_06995522f84311f1aa13525400ffa3eb
    ReservedCode1: k4P/rMnueSsZNJyLKF1sikZKAn3QyPBdztCviUJ4B+0NziAnZ5yzlZB+HfeBRsCLNNgziM+/1FIQ0urbk0XW5M8HR+E4I4fLXKpiXgswe1VBbNmwGVoayJydWgMrkMW2AYYKchBK/hZPkuiNZNiIGw00RPC8nHsX8a2DDBBLfDmXYvbSO2GvZfjqsHs=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 8b767896aea246352c7184810403e325_06995522f84311f1aa13525400ffa3eb
    ReservedCode2: k4P/rMnueSsZNJyLKF1sikZKAn3QyPBdztCviUJ4B+0NziAnZ5yzlZB+HfeBRsCLNNgziM+/1FIQ0urbk0XW5M8HR+E4I4fLXKpiXgswe1VBbNmwGVoayJydWgMrkMW2AYYKchBK/hZPkuiNZNiIGw00RPC8nHsX8a2DDBBLfDmXYvbSO2GvZfjqsHs=
---



# 传染病学 Infectious Diseases-PMPH-10ed

> 教材：人民卫生出版社《传染病学》第10版 ｜ 主题 12 个 ｜ 临床技能 95 项 ｜ 术语表见 `glossary.json`

## 路由规则（先查表，再进目录）

1. 收到问题后，先用问题里的疾病名 / 操作名 / 关键词在下方表格中定位主题目录；
2. 读取该主题的 `SKILL.md`，用「检索关键词」与要点标题定位到具体条；
3. 需要完整字段时读取该主题的 `references.md`；
4. 机器检索可直接读 `index.json`（`term_index` 为关键词 → 主题目录映射）。

## 主题检索表

| 主题目录 | 中文主题 | 技能数 | 检索关键词 |
|---------|---------|-------|-----------|
| `infectious-disease-control/` | 传染病防控总论 | 18 | HIV、传播途径、高危人群、暴露风险、预防、消毒、灭活、医院感染控制、疫源地、感染控制 |
| `liver-failure-support/` | 肝衰竭与人工肝支持 | 5 | 人工肝、肝衰竭、适应证、禁忌证、血液净化、并发症、肝炎、分期、诊断、分类 |
| `viral-hepatitis/` | 病毒性肝炎 | 5 | 慢性乙肝、抗病毒治疗、核苷类似物、丙型肝炎、疗效判断、巨细胞病毒、治疗、抗病毒、预防、高危人群 |
| `respiratory-virus/` | 呼吸道病毒感染 | 5 | 流感、抗病毒治疗、用药方案、麻疹、诊断、传染病、实验室诊断、水痘、阿昔洛韦、带状疱疹 |
| `enterovirus-infection/` | 肠道病毒感染 | 6 | 脊髓灰质炎、临床分型、分期、诊断、鉴别诊断、治疗、康复、预防、疫苗、诊断标准 |
| `vector-borne-fever/` | 虫媒与出血热 | 4 | 肾综合征出血热、实验室诊断、抗体检测、预防措施、疫苗接种、诊断标准、临床分型、登革热、螺旋体病、蜱传疾病 |
| `hiv-sti/` | 艾滋病与性传播感染 | 9 | HIV感染、诊断标准、实验室检测、儿科、艾滋病期、机会性感染、CD4计数、梅毒、分期、诊断 |
| `bacterial-infections/` | 细菌性感染 | 11 | 细菌性腹泻、抗菌治疗、细菌性痢疾、诊断标准、粪便培养、中毒型菌痢、鉴别诊断、急救识别、病原学检查、霍乱 |
| `spirochete-rickettsia/` | 螺旋体病与立克次体病 | 3 | 立克次体病、恙虫病、诊断、治疗 |
| `tb-deep-mycosis/` | 结核病与深部真菌病 | 6 | 结核病、诊断、免疫学检查、分子生物学诊断、耐药检测、念珠菌病、病原学检查、抗真菌治疗、疗程、侵袭性曲霉病 |
| `parasitic-disease/` | 寄生虫病 | 16 | 绦虫病、诊断标准、鉴别要点、药物治疗、囊尾蚴病预防、泡型棘球蚴病、手术治疗、免疫学诊断、影像学检查、病原检查 |
| `sepsis-antimicrobial/` | 脓毒症与抗菌药物应用 | 7 | 诊断标准、败血症、血培养、治疗原则、抗菌药物、降阶梯治疗、用药方案、感染性休克、DIC防治、感染微生态学 |

## 目录结构

```
infectious-diseases-pmph-10edition/
├── SKILL.md          # 本文件：技能包入口与主题检索表
├── index.json        # 机读检索索引（关键词 → 主题目录）
├── glossary.json     # 术语表（按出现频次排序）
├── README.md         # 中文说明（另有 EN / JP / FR / RU 版）
├── infectious-disease-control/
│   ├── SKILL.md      # 传染病防控总论（要点 18 条）
│   └── references.md # 完整字段合集
├── liver-failure-support/
│   ├── SKILL.md      # 肝衰竭与人工肝支持（要点 5 条）
│   └── references.md # 完整字段合集
├── viral-hepatitis/
│   ├── SKILL.md      # 病毒性肝炎（要点 5 条）
│   └── references.md # 完整字段合集
├── respiratory-virus/
│   ├── SKILL.md      # 呼吸道病毒感染（要点 5 条）
│   └── references.md # 完整字段合集
├── enterovirus-infection/
│   ├── SKILL.md      # 肠道病毒感染（要点 6 条）
│   └── references.md # 完整字段合集
├── vector-borne-fever/
│   ├── SKILL.md      # 虫媒与出血热（要点 4 条）
│   └── references.md # 完整字段合集
├── hiv-sti/
│   ├── SKILL.md      # 艾滋病与性传播感染（要点 9 条）
│   └── references.md # 完整字段合集
├── bacterial-infections/
│   ├── SKILL.md      # 细菌性感染（要点 11 条）
│   └── references.md # 完整字段合集
├── spirochete-rickettsia/
│   ├── SKILL.md      # 螺旋体病与立克次体病（要点 3 条）
│   └── references.md # 完整字段合集
├── tb-deep-mycosis/
│   ├── SKILL.md      # 结核病与深部真菌病（要点 6 条）
│   └── references.md # 完整字段合集
├── parasitic-disease/
│   ├── SKILL.md      # 寄生虫病（要点 16 条）
│   └── references.md # 完整字段合集
├── sepsis-antimicrobial/
│   ├── SKILL.md      # 脓毒症与抗菌药物应用（要点 7 条）
│   └── references.md # 完整字段合集
```

## 使用约束

- 内容仅用于医学教育与临床决策参考，不替代执业医师判断；诊断、处方、剂量与急救决策须由合格临床医生确认。
- 引用时以教材原文为准，若与最新指南冲突，以最新指南与本地方案为准。
*（内容由AI生成，仅供参考）*
