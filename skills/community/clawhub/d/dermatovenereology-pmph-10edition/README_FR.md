# Dermatologie et vénéréologie Dermatovenereology-PMPH-10ed
<div align="center">

> *“21st-Century Medical Student Guide”*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/dermatovenereology-pmph-10edition)


> Manuel de compétences cliniques fondé sur *Dermatovenereology* (10th Edition), People's Medical Publishing House — 60 compétences cliniques clés

À quoi bon lire tout un manuel ?<br>Posez une question — la réponse est retrouvée dans le manuel.

**Autres langues :**

[中文](README.md) · [English](README_EN.md) · [日本語](README_JA.md) · [Русский](README_RU.md)

</div>

---

## Présentation

Ce projet rassemble diagnostic dermatologique, eczéma et dermatites, urticaire et toxidermies, infections cutanées bactériennes/fongiques/virales, maladies papulosquameuses et connectivites, tumeurs cutanées, IST sous la forme de **60 compétences cliniques clés** réparties en 13 catégories.

**Source textbook**: Dermatovenereology, 10th Edition (People's Medical Publishing House)

**⚠️ AVERTISSEMENT ⚠️** : ce skill couvre des sujets de diagnostic, de posologie et de prise en charge d'urgence qui peuvent être utilisés à tort comme un avis médical autonome. Atténuation : n'utilisez les sorties que comme support pédagogique ou relu par un clinicien, et vérifiez-les au regard des recommandations actuelles, des protocoles locaux et d'un spécialiste qualifié.

**⚠️ AVERTISSEMENT ⚠️** : le contenu source n'applique pas toujours les limites de sécurité réservées aux cliniciens. Atténuation : déployez une politique de sécurité médicale au niveau système imposant l'escalade vers un clinicien qualifié pour tout diagnostic, prescription, posologie, soin d'urgence ou auto-traitement.

## Catégories de compétences

| Topic | Skills | Summary |
|------|--------|------|
| `skin-barrier-percutaneous` 皮肤屏障与经皮吸收 | 6 | 皮肤屏障, 经皮吸收, 药物安全, 局部治疗, 皮肤药理, 屏障功能 |
| `diagnosis-and-examination` 皮肤病诊断与检查 | 7 | 皮肤病诊断, 鉴别诊断, 实验室检查, 皮肤病, 性病, 症状 |
| `drug-therapy` 皮肤科药物治疗 | 5 | 外用治疗, 糖皮质激素, 安全用药, 多形红斑, 支持治疗, 药疹 |
| `skin-care-prevention` 皮肤护理与疾病预防 | 4 | 皮肤美容, 皮肤护理, 皮肤病预防, 感染性皮肤病, 超敏反应 |
| `viral-skin` 病毒性皮肤病 | 2 | 带状疱疹, 抗病毒, 治疗, 镇痛 |
| `bacterial-skin` 细菌性皮肤病 | 2 | 细菌性皮肤病, 丹毒, 蜂窝织炎, 抗生素治疗, 皮肤结核, 抗结核治疗 |
| `fungal-animal-skin` 真菌与动物性皮肤病 | 6 | 真菌性皮肤病, 孢子丝菌病, 治疗, 动物性皮肤病, 疥疮, 毛虫皮炎 |
| `eczema-urticaria-allergy` 皮炎湿疹与变态反应性皮肤病 | 5 | 荨麻疹, 急性, 抗组胺, 抢救, 慢性, 生物制剂 |
| `pruritic-papulosquamous` 瘙痒性与红斑鳞屑性皮肤病 | 7 | 扁平苔藓, 局部治疗, 系统治疗, 瘙痒症, 诊断, 鉴别诊断 |
| `connective-bullous` 结缔组织病与大疱性皮肤病 | 4 | 结缔组织病, 皮肌炎, 诊断, 硬皮病, 治疗, 皮肤病 |
| `adnexal-pigment` 皮肤附属器与色素性皮肤病 | 4 | 色素性皮肤病, 白癜风, 治疗, 黄褐斑, 皮肤病, 皮肤附属器疾病 |
| `genetic-neoplastic` 遗传性与肿瘤性皮肤病 | 6 | 黑素瘤, 诊断, 鉴别诊断, 治疗, 手术, 皮肤肿瘤 |
| `sti` 性传播疾病 | 2 | 淋病, 抗生素, 用药方案, 判愈标准, 随访 |

## Démarrage rapide

### Installation

CLI:
```bash
openclaw skills install dermatovenereology-pmph-10edition
```

Prompt:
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

### Utilisation

1. **Quand l'utiliser** — mots-clés et titres des sujets dans le `SKILL.md` racine
2. **Étapes** — condition de déclenchement et points d'exécution du `SKILL.md` du sujet
3. **Précautions** — contre-indications, posologies et limites de sécurité
4. **Références** — champs complets et source du manuel dans `references.md`

Chemin de recherche : table du `SKILL.md` racine → `SKILL.md` du sujet → `references.md` ; recherche machine via `index.json`.

### Stratégie de questionnement

#### 1. **Concept**
Question:
```bash
请说明「角质层破坏增强吸收」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：角质层破坏增强吸收
触发条件：IF 角质层破坏或大面积皮肤缺损 THEN 皮肤吸收能力增强且水电解质丢失增加，需避免药物过量吸收并监测水电解质
处理：评估屏障状态；局部用药时减少剂量或避免高吸收部位；大面积缺损患者监测并补充水电解质，防止紊乱。
结论：屏障损伤：增强吸收/丢失，需监测
```
#### 2. **Cas clinique**
Question:
```bash
请说明「孢子丝菌病系统治疗」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：孢子丝菌病系统治疗
触发条件：IF确诊孢子丝菌病 THEN系统治疗
处理：伊曲康唑200～400mg/d，疗程3～6个月；或特比萘芬250mg/d；系统感染者用两性霉素B；禁忌/不耐受者局部温热40～43℃。
结论：按方案治疗并随访
```
#### 3. **Question d'examen**
Question:
```bash
（选择题/简答）淋病治疗方案 的关键处理是什么？教材如何表述？
```
Answer (excerpt):
```bash
要点：淋病治疗方案
触发条件：IF 无并发症淋病 THEN 单次头孢曲松钠1g肌注/大观霉素2g肌注(宫颈炎4g)/头孢克肟400mg口服/头孢噻肟1g肌注; IF 咽炎/妊娠/成人眼炎 THEN 头孢曲松钠1g或头孢噻肟1g单次; IF 新生儿眼炎 THEN 头孢曲松钠25-50mg/kg/d×3天; IF 复杂淋病 THEN 头孢曲松钠1g/d或大观霉素4g/d×≥10天
处理：按类型选药：无并发症单次；咽炎/妊娠/成人眼炎单次头孢；新生儿眼炎3天；盆腔炎/播散/附睾等连续≥10天。
结论：按类型选择淋病治疗方案
```

## À propos de l'auteur

**xllgreen (https://xllgreen.github.io)** — medical student, Jiujiang University Clinical Medical College; tech enthusiast

## Support technique

- PDF2App: https://pdf2app.cn
- Claude Code for VS Code © 2026 Anthropic PBC
- DeepSeek API: https://platform.deepseek.com/
- Xiaomi Mimo API: https://platform.xiaomimimo.com/

## Licence

Projet publié sous licence MIT-0 (licence unifiée des skills ClawHub). Le contenu est dérivé du manuel 皮肤性病学第10版 (People's Medical Publishing House) à des fins d'étude et de référence clinique ; les droits restent ceux des auteurs et de l'éditeur.

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fdermatovenereology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/dermatovenereology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
