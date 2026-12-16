# 口腔科学 Stomatology-PMPH-10ed
<div align="center">

> *“21st-Century Medical Student Guide”*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/stomatology-pmph-10edition)


> 人民衛生出版社『Stomatology』(10th Edition) に基づく臨床スキルハンドブック — 62 件の主要臨床スキル

一冊まるごと読む必要はありません。<br>質問をひとつ入力すれば、教科書から解答を自動で探し出します。

**その他の言語:**

[中文](README.md) · [English](README_EN.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## プロジェクト概要

本プロジェクトは口腔解剖と画像診断、局所麻酔、抜歯・歯槽外科、顎顔面の感染・外傷・神経疾患、補綴・インプラント、歯周病・歯髄疾患、矯正・口腔粘膜疾患を体系的に整理し、14 のトピック分類にわたる **62 件の主要臨床スキル**を収録しています。

**Source textbook**: Stomatology, 10th Edition (People's Medical Publishing House)

**⚠️注意⚠️**：本スキルは診断・投与量・救急対応を含み、独立した医療助言として誤用される可能性があります。緩和策：出力は教育または臨床医によるレビュー済みの参考資料としてのみ使用し、最新のガイドライン・地域プロトコル・専門医の判断で検証してください。

**⚠️注意⚠️**：元コンテンツは臨床医限定の安全境界を常に厳守しているとは限りません。緩和策：診断・処方・投与量・救急処置・自己治療の判断を資格ある臨床医へエスカレーションするシステムレベルの医療安全ポリシーを導入してください。

## スキル分類一覧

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

## クイックスタート

### インストール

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

### 使い方

1. **使用タイミング** — ルート `SKILL.md` の検索キーワードと要点見出し
2. **手順** — 各トピック `SKILL.md` のトリガー条件と実行要点
3. **注意事項** — 禁忌・投与量・安全境界
4. **参考資料** — `references.md` の全項目と教科書出典

検索経路：ルート `SKILL.md` のトピック表 → トピック `SKILL.md` → トピック `references.md`。機械検索は `index.json`。

### 質問のしかた

#### 1. **概念**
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
#### 2. **臨床症例**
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
#### 3. **試験問題**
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

## 作者について

**xllgreen (https://xllgreen.github.io)** — medical student, Jiujiang University Clinical Medical College; tech enthusiast

## 技術サポート

- PDF2App: https://pdf2app.cn
- Claude Code for VS Code © 2026 Anthropic PBC
- DeepSeek API: https://platform.deepseek.com/
- Xiaomi Mimo API: https://platform.xiaomimimo.com/

## ライセンス

本プロジェクトは MIT-0 ライセンス（ClawHub スキル統一ライセンス）で公開されています。内容は人民衛生出版社『口腔科学第10版』に基づく学習・臨床参考用の資料であり、著作権は原著者および出版社に帰属します。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Fstomatology-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/stomatology-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
