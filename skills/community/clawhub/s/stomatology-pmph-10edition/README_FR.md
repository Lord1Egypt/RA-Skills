# Stomatologie Stomatology-PMPH-10ed
<div align="center">

> *“21st-Century Medical Student Guide”*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/stomatology-pmph-10edition)


> Manuel de compétences cliniques fondé sur *Stomatology* (10th Edition), People's Medical Publishing House — 62 compétences cliniques clés

À quoi bon lire tout un manuel ?<br>Posez une question — la réponse est retrouvée dans le manuel.

**Autres langues :**

[中文](README.md) · [English](README_EN.md) · [日本語](README_JA.md) · [Русский](README_RU.md)

</div>

---

## Présentation

Ce projet rassemble anatomie et imagerie buccales, anesthésie locale, extractions et chirurgie alvéolaire, infections/traumatismes/atteintes nerveuses maxillo-faciales, prothèse et implantologie, parodontologie et endodontie, orthodontie et pathologies muqueuses sous la forme de **62 compétences cliniques clés** réparties en 14 catégories.

**Source textbook**: Stomatology, 10th Edition (People's Medical Publishing House)

**⚠️ AVERTISSEMENT ⚠️** : ce skill couvre des sujets de diagnostic, de posologie et de prise en charge d'urgence qui peuvent être utilisés à tort comme un avis médical autonome. Atténuation : n'utilisez les sorties que comme support pédagogique ou relu par un clinicien, et vérifiez-les au regard des recommandations actuelles, des protocoles locaux et d'un spécialiste qualifié.

**⚠️ AVERTISSEMENT ⚠️** : le contenu source n'applique pas toujours les limites de sécurité réservées aux cliniciens. Atténuation : déployez une politique de sécurité médicale au niveau système imposant l'escalade vers un clinicien qualifié pour tout diagnostic, prescription, posologie, soin d'urgence ou auto-traitement.

## Catégories de compétences

| Topic | Skills | Summary |
|------|--------|------|
| `oral-anatomy-imaging` 口腔解剖、美学与影像检查 | 6 | 口腔颌面, 面神经, 解剖, 手术, 影像学, CBCT |
| `dental-anesthesia` 口腔临床麻醉与并发症 | 3 | 口腔, 麻醉, 解剖, 口腔麻醉, 晕厥, 防治 |
| `oral-surgery-extraction` 牙拔除与牙槽外科 | 3 | 口腔颌面外科, 牙拔除, 适应证, 禁忌证, 口腔外科, 牙根拔除 |
| `oral-maxillofacial-infection` 口腔颌面部感染 | 2 | 口腔颌面外科, 骨坏死, 诊断, 感染, 治疗 |
| `oral-maxillofacial-trauma` 口腔颌面部创伤 | 4 | 颌面外伤, 挫伤, 血肿, 咬伤, 感染预防, 口腔颌面外科 |
| `maxillofacial-nerve` 颌面部神经疾病 | 8 | 口腔颌面, 神经疾病, 诊断, 鉴别诊断, 神经科, 三叉神经痛 |
| `oral-cyst-salivary` 口腔颌面部囊肿与唾液腺疾病 | 4 | 口腔颌面外科, 囊肿, 手术, 先天性囊肿, 唾液腺疾病, 治疗 |
| `prosthodontics-implant` 口腔修复与种植 | 7 | 牙体缺损, 修复原则, 组织保护, 全冠, 铸造金属, 适应证 |
| `periodontal-disease` 牙周疾病 | 4 | 坏死性牙周病, 急性期, 治疗, 鉴别诊断, 牙周疾病, 龈炎 |
| `endodontics-dental-trauma` 牙体牙髓病与牙体非龋性疾病 | 4 | 牙体, 用药, 预防, 牙外伤, 急诊, 治疗 |
| `oral-mucosa` 口腔黏膜病 | 2 | 口腔黏膜病, 口腔白斑病, 治疗, 口腔扁平苔藓 |
| `orthodontics` 口腔正畸与儿童牙列问题 | 5 | 口腔, 牙列, 儿童, 正畸, 错畸形, 诊断 |
| `tmd` 颞下颌关节疾病 | 6 | 口腔科, TMD, 诊断, 治疗, 咀嚼肌, 关节盘 |
| `oral-prevention-systemic` 口腔预防与全身疾病口腔表现 | 4 | 口腔保健, 预防, 检查, 妊娠期, 治疗时机, 全身系统性疾病 |

## Démarrage rapide

### Installation

CLI:
```bash
openclaw skills install stomatology-pmph-10edition
```

Prompt:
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
请说明「面神经颧支损伤表现」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：面神经颧支损伤表现
触发条件：IF 颧支受损伤 THEN 可出现眼睑不能闭合
处理：检查眼轮匝肌功能，记录眼睑闭合不全；必要时转诊或进一步评估。
结论：眼睑不能闭合
```
#### 2. **Cas clinique**
Question:
```bash
请说明「牙体缺损修复保护组织原则」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：牙体缺损修复保护组织原则
触发条件：IF进行牙体缺损修复THEN保护邻牙、软组织、牙髓，尽量保存牙体组织，预防继发龋，一次完成预备并戴暂时冠
处理：修复中防止损伤邻牙与软组织，控制高温化学细菌刺激，保存牙体组织，缩短边缘并覆盖点隙沟裂，一次完成预备，预备后戴暂时冠保护牙髓并维持间隙。
结论：修复过程应保护软硬组织并减少继发龋。
```
#### 3. **Question d'examen**
Question:
```bash
（选择题/简答）普通人群定期口腔检查 的关键处理是什么？教材如何表述？
```
Answer (excerpt):
```bash
要点：普通人群定期口腔检查
触发条件：IF 无特殊口腔疾病 THEN 每半年进行一次专业口腔检查
处理：定期口腔检查，有病早治、无病预防，了解口腔卫生状况及常见病流行情况。
结论：每半年专业口腔检查
```

## À propos de l'auteur

**xllgreen (https://xllgreen.github.io)** — medical student, Jiujiang University Clinical Medical College; tech enthusiast

## Support technique

- PDF2App: https://pdf2app.cn
- Claude Code for VS Code © 2026 Anthropic PBC
- DeepSeek API: https://platform.deepseek.com/
- Xiaomi Mimo API: https://platform.xiaomimimo.com/

## Licence

Projet publié sous licence MIT-0 (licence unifiée des skills ClawHub). Le contenu est dérivé du manuel 口腔科学第10版 (People's Medical Publishing House) à des fins d'étude et de référence clinique ; les droits restent ceux des auteurs et de l'éditeur.

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fstomatology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
