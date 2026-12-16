---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 8b767896aea246352c7184810403e325_104cdf95f84311f1aa13525400ffa3eb
    ReservedCode1: 2BJ0sGjIOeqWMQ0hGVNU/BovfHTAoqyGnSDxmNxJmKuDjEKh/ze8Vz5wwRdUWNEoy31PTZ9iS6h+DMRxeWTuzzkmvWcvdyBfwzdcx5yNYFCjvfCV4wkVJIgjgN2NrOibeRu9gexfBDjKxw7s18AUpLsZ6lOovvTl1Lw1GOutwOrsYqsBxGNBv+pDguw=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 8b767896aea246352c7184810403e325_104cdf95f84311f1aa13525400ffa3eb
    ReservedCode2: 2BJ0sGjIOeqWMQ0hGVNU/BovfHTAoqyGnSDxmNxJmKuDjEKh/ze8Vz5wwRdUWNEoy31PTZ9iS6h+DMRxeWTuzzkmvWcvdyBfwzdcx5yNYFCjvfCV4wkVJIgjgN2NrOibeRu9gexfBDjKxw7s18AUpLsZ6lOovvTl1Lw1GOutwOrsYqsBxGNBv+pDguw=
---



# 眼科学 Ophthalmology-PMPH-10ed

> 教材：人民卫生出版社《眼科学》第10版 ｜ 主题 16 个 ｜ 临床技能 72 项 ｜ 术语表见 `glossary.json`

## 路由规则（先查表，再进目录）

1. 收到问题后，先用问题里的疾病名 / 操作名 / 关键词在下方表格中定位主题目录；
2. 读取该主题的 `SKILL.md`，用「检索关键词」与要点标题定位到具体条；
3. 需要完整字段时读取该主题的 `references.md`；
4. 机器检索可直接读 `index.json`（`term_index` 为关键词 → 主题目录映射）。

## 主题检索表

| 主题目录 | 中文主题 | 技能数 | 检索关键词 |
|---------|---------|-------|-----------|
| `eye-exam-diagnostics/` | 眼科检查与专科诊断技术 | 4 | 瞳孔检查、神经梅毒、鉴别诊断、斜视检查、Parks三步法、眼肌麻痹、眼科检查、视力检查、低视力评估、验光 |
| `ophthalmic-pharmacology/` | 眼科用药与给药操作 | 2 | 眼科用药、滴眼液、给药方法、用药安全、眼周注射、适应证、给药方式 |
| `dry-eye-ocular-surface/` | 干眼与眼表功能异常 | 2 | 角膜病、诊断、眼表、泪膜、生理 |
| `eyelid-lacrimal/` | 眼睑与泪器疾病 | 4 | 睑腺炎、霰粒肿、鉴别诊断、治疗、切开排脓、抗生素、泪道阻塞、泪道冲洗、诊断、婴儿泪道阻塞 |
| `conjunctiva-cornea/` | 结膜与角膜疾病 | 8 | 角膜病、诊断、治疗、病毒性结膜炎、抗病毒治疗、糖皮质激素、沙眼、药物治疗、并发症处理、角膜炎 |
| `uveitis/` | 葡萄膜疾病 | 4 | 前葡萄膜炎、鉴别诊断、急性闭角型青光眼、睫状肌麻痹剂、糖皮质激素、治疗原则、葡萄膜炎、Behcet病、诊断标准、治疗 |
| `lens-cataract/` | 晶状体疾病 | 2 | 晶状体疾病、先天性白内障、手术、糖尿病性白内障、治疗 |
| `glaucoma/` | 青光眼 | 7 | 青光眼、诊断、筛查、急症、鉴别诊断、药源性眼病、糖皮质激素、抗惊厥药、继发性青光眼、治疗 |
| `vitreoretina/` | 玻璃体与视网膜疾病 | 6 | 玻璃体疾病、玻璃体积血、诊断、超声检查、治疗原则、玻璃体切割、孔源性视网膜脱离、裂孔定位、眼底检查、手术治疗 |
| `neuro-ophthalmology/` | 视神经与视路疾病 | 2 | 视神经炎、免疫球蛋白、用药方案、前部缺血性视神经病变、糖皮质激素、巨细胞动脉炎 |
| `refractive-error/` | 屈光不正与矫治 | 4 | 远视、矫正指征、弱视预防、儿童远视、睫状肌麻痹验光、配镜处方、屈光不正、近视、诊断标准、预防 |
| `strabismus-amblyopia/` | 斜视与弱视 | 6 | 斜视、上斜肌麻痹、诊断要点、歪头试验、AV型斜视、诊断标准、手术治疗、鉴别诊断、眼球运动、弱视 |
| `orbit-tumor/` | 眼眶疾病与眼内眼眶肿瘤 | 8 | 眼内肿瘤、视网膜母细胞瘤、诊断、影像学检查、治疗原则、化学治疗、手术治疗、眼眶骨折、手术指征、修复重建 |
| `ocular-trauma/` | 眼外伤 | 4 | 眼外伤、化学烧伤、急救、结膜囊冲洗、药物治疗、并发症防治、巩膜破裂、诊断要点、感染性眼内炎、玻璃体腔注药 |
| `systemic-eye-disease/` | 全身疾病的眼部表现 | 3 | 早产儿视网膜病变、筛查、眼底检查、治疗原则、转诊、眼科学、全身疾病、诊断 |
| `blindness-prevention/` | 防盲治盲与低视力康复 | 6 | 防盲治盲、儿童盲、预防措施、公共卫生、低视力康复、助视器、个体化训练、儿童眼病、预防保健、屈光不正 |

## 目录结构

```
ophthalmology-pmph-10edition/
├── SKILL.md          # 本文件：技能包入口与主题检索表
├── index.json        # 机读检索索引（关键词 → 主题目录）
├── glossary.json     # 术语表（按出现频次排序）
├── README.md         # 中文说明（另有 EN / JP / FR / RU 版）
├── eye-exam-diagnostics/
│   ├── SKILL.md      # 眼科检查与专科诊断技术（要点 4 条）
│   └── references.md # 完整字段合集
├── ophthalmic-pharmacology/
│   ├── SKILL.md      # 眼科用药与给药操作（要点 2 条）
│   └── references.md # 完整字段合集
├── dry-eye-ocular-surface/
│   ├── SKILL.md      # 干眼与眼表功能异常（要点 2 条）
│   └── references.md # 完整字段合集
├── eyelid-lacrimal/
│   ├── SKILL.md      # 眼睑与泪器疾病（要点 4 条）
│   └── references.md # 完整字段合集
├── conjunctiva-cornea/
│   ├── SKILL.md      # 结膜与角膜疾病（要点 8 条）
│   └── references.md # 完整字段合集
├── uveitis/
│   ├── SKILL.md      # 葡萄膜疾病（要点 4 条）
│   └── references.md # 完整字段合集
├── lens-cataract/
│   ├── SKILL.md      # 晶状体疾病（要点 2 条）
│   └── references.md # 完整字段合集
├── glaucoma/
│   ├── SKILL.md      # 青光眼（要点 7 条）
│   └── references.md # 完整字段合集
├── vitreoretina/
│   ├── SKILL.md      # 玻璃体与视网膜疾病（要点 6 条）
│   └── references.md # 完整字段合集
├── neuro-ophthalmology/
│   ├── SKILL.md      # 视神经与视路疾病（要点 2 条）
│   └── references.md # 完整字段合集
├── refractive-error/
│   ├── SKILL.md      # 屈光不正与矫治（要点 4 条）
│   └── references.md # 完整字段合集
├── strabismus-amblyopia/
│   ├── SKILL.md      # 斜视与弱视（要点 6 条）
│   └── references.md # 完整字段合集
├── orbit-tumor/
│   ├── SKILL.md      # 眼眶疾病与眼内眼眶肿瘤（要点 8 条）
│   └── references.md # 完整字段合集
├── ocular-trauma/
│   ├── SKILL.md      # 眼外伤（要点 4 条）
│   └── references.md # 完整字段合集
├── systemic-eye-disease/
│   ├── SKILL.md      # 全身疾病的眼部表现（要点 3 条）
│   └── references.md # 完整字段合集
├── blindness-prevention/
│   ├── SKILL.md      # 防盲治盲与低视力康复（要点 6 条）
│   └── references.md # 完整字段合集
```

## 使用约束

- 内容仅用于医学教育与临床决策参考，不替代执业医师判断；诊断、处方、剂量与急救决策须由合格临床医生确认。
- 引用时以教材原文为准，若与最新指南冲突，以最新指南与本地方案为准。
*（内容由AI生成，仅供参考）*
