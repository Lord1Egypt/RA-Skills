---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 8b767896aea246352c7184810403e325_0b5b5075f84311f1b0e9525400dc9a98
    ReservedCode1: rRWw1/adRrFxKkb1xSRqgyVe6U/9H/F/tUTzPxjsUQEplLgB9OM7w15t2/CuOhY7zQlA5V3N9l/SZVoOeCXWdXNbmfH2sb66Pm+x1/VLsjEhTMj1xSBzgz71J9/Rg5a+Ma4LT1pvoMAK9Jo1v6+d/lF8qwPEVANPzQHOhMPQ8VV4N9aScorR5502NMk=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 8b767896aea246352c7184810403e325_0b5b5075f84311f1b0e9525400dc9a98
    ReservedCode2: rRWw1/adRrFxKkb1xSRqgyVe6U/9H/F/tUTzPxjsUQEplLgB9OM7w15t2/CuOhY7zQlA5V3N9l/SZVoOeCXWdXNbmfH2sb66Pm+x1/VLsjEhTMj1xSBzgz71J9/Rg5a+Ma4LT1pvoMAK9Jo1v6+d/lF8qwPEVANPzQHOhMPQ8VV4N9aScorR5502NMk=
---



# 皮肤性病学 Dermatovenereology-PMPH-10ed

> 教材：人民卫生出版社《皮肤性病学》第10版 ｜ 主题 13 个 ｜ 临床技能 60 项 ｜ 术语表见 `glossary.json`

## 路由规则（先查表，再进目录）

1. 收到问题后，先用问题里的疾病名 / 操作名 / 关键词在下方表格中定位主题目录；
2. 读取该主题的 `SKILL.md`，用「检索关键词」与要点标题定位到具体条；
3. 需要完整字段时读取该主题的 `references.md`；
4. 机器检索可直接读 `index.json`（`term_index` 为关键词 → 主题目录映射）。

## 主题检索表

| 主题目录 | 中文主题 | 技能数 | 检索关键词 |
|---------|---------|-------|-----------|
| `skin-barrier-percutaneous/` | 皮肤屏障与经皮吸收 | 6 | 皮肤屏障、经皮吸收、药物安全、局部治疗、皮肤药理、屏障功能、用药安全、水电解质、剂型 |
| `diagnosis-and-examination/` | 皮肤病诊断与检查 | 7 | 皮肤病诊断、鉴别诊断、实验室检查、皮肤病、性病、症状、体征、辅助检查、组织病理、免疫荧光 |
| `drug-therapy/` | 皮肤科药物治疗 | 5 | 外用治疗、糖皮质激素、安全用药、多形红斑、支持治疗、药疹、重症药疹、治疗、药物治疗、抗真菌药 |
| `skin-care-prevention/` | 皮肤护理与疾病预防 | 4 | 皮肤美容、皮肤护理、皮肤病预防、感染性皮肤病、超敏反应 |
| `viral-skin/` | 病毒性皮肤病 | 2 | 带状疱疹、抗病毒、治疗、镇痛 |
| `bacterial-skin/` | 细菌性皮肤病 | 2 | 细菌性皮肤病、丹毒、蜂窝织炎、抗生素治疗、皮肤结核、抗结核治疗、预防 |
| `fungal-animal-skin/` | 真菌与动物性皮肤病 | 6 | 真菌性皮肤病、孢子丝菌病、治疗、动物性皮肤病、疥疮、毛虫皮炎、预防、体股癣、局部治疗、手足癣 |
| `eczema-urticaria-allergy/` | 皮炎湿疹与变态反应性皮肤病 | 5 | 荨麻疹、急性、抗组胺、抢救、慢性、生物制剂、药疹、预防、治疗、皮炎 |
| `pruritic-papulosquamous/` | 瘙痒性与红斑鳞屑性皮肤病 | 7 | 扁平苔藓、局部治疗、系统治疗、瘙痒症、诊断、鉴别诊断、治疗、用药、皮肤病、苔藓 |
| `connective-bullous/` | 结缔组织病与大疱性皮肤病 | 4 | 结缔组织病、皮肌炎、诊断、硬皮病、治疗、皮肤病、大疱性皮肤病、局部治疗、系统治疗 |
| `adnexal-pigment/` | 皮肤附属器与色素性皮肤病 | 4 | 色素性皮肤病、白癜风、治疗、黄褐斑、皮肤病、皮肤附属器疾病、诊断 |
| `genetic-neoplastic/` | 遗传性与肿瘤性皮肤病 | 6 | 黑素瘤、诊断、鉴别诊断、治疗、手术、皮肤肿瘤、粟丘疹、光线性角化病、皮肤病、遗传性皮肤病 |
| `sti/` | 性传播疾病 | 2 | 淋病、抗生素、用药方案、判愈标准、随访 |

## 目录结构

```
dermatovenereology-pmph-10edition/
├── SKILL.md          # 本文件：技能包入口与主题检索表
├── index.json        # 机读检索索引（关键词 → 主题目录）
├── glossary.json     # 术语表（按出现频次排序）
├── README.md         # 中文说明（另有 EN / JP / FR / RU 版）
├── skin-barrier-percutaneous/
│   ├── SKILL.md      # 皮肤屏障与经皮吸收（要点 6 条）
│   └── references.md # 完整字段合集
├── diagnosis-and-examination/
│   ├── SKILL.md      # 皮肤病诊断与检查（要点 7 条）
│   └── references.md # 完整字段合集
├── drug-therapy/
│   ├── SKILL.md      # 皮肤科药物治疗（要点 5 条）
│   └── references.md # 完整字段合集
├── skin-care-prevention/
│   ├── SKILL.md      # 皮肤护理与疾病预防（要点 4 条）
│   └── references.md # 完整字段合集
├── viral-skin/
│   ├── SKILL.md      # 病毒性皮肤病（要点 2 条）
│   └── references.md # 完整字段合集
├── bacterial-skin/
│   ├── SKILL.md      # 细菌性皮肤病（要点 2 条）
│   └── references.md # 完整字段合集
├── fungal-animal-skin/
│   ├── SKILL.md      # 真菌与动物性皮肤病（要点 6 条）
│   └── references.md # 完整字段合集
├── eczema-urticaria-allergy/
│   ├── SKILL.md      # 皮炎湿疹与变态反应性皮肤病（要点 5 条）
│   └── references.md # 完整字段合集
├── pruritic-papulosquamous/
│   ├── SKILL.md      # 瘙痒性与红斑鳞屑性皮肤病（要点 7 条）
│   └── references.md # 完整字段合集
├── connective-bullous/
│   ├── SKILL.md      # 结缔组织病与大疱性皮肤病（要点 4 条）
│   └── references.md # 完整字段合集
├── adnexal-pigment/
│   ├── SKILL.md      # 皮肤附属器与色素性皮肤病（要点 4 条）
│   └── references.md # 完整字段合集
├── genetic-neoplastic/
│   ├── SKILL.md      # 遗传性与肿瘤性皮肤病（要点 6 条）
│   └── references.md # 完整字段合集
├── sti/
│   ├── SKILL.md      # 性传播疾病（要点 2 条）
│   └── references.md # 完整字段合集
```

## 使用约束

- 内容仅用于医学教育与临床决策参考，不替代执业医师判断；诊断、处方、剂量与急救决策须由合格临床医生确认。
- 引用时以教材原文为准，若与最新指南冲突，以最新指南与本地方案为准。
*（内容由AI生成，仅供参考）*
