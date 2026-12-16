# 感染症学 Infectious Diseases-PMPH-10ed
<div align="center">

> *“21st-Century Medical Student Guide”*

[![License: MIT-0](https://img.shields.io/badge/License-MIT--0-yellow.svg)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-Skill-blueviolet)](https://claude.ai/code)
[![ClawHub](https://img.shields.io/badge/ClawHub-Skill-green)](https://clawhub.ai/xllgreen/infectious-diseases-pmph-10edition)


> 人民衛生出版社『Infectious Diseases』(10th Edition) に基づく臨床スキルハンドブック — 95 件の主要臨床スキル

一冊まるごと読む必要はありません。<br>質問をひとつ入力すれば、教科書から解答を自動で探し出します。

**その他の言語:**

[中文](README.md) · [English](README_EN.md) · [Français](README_FR.md) · [Русский](README_RU.md)

</div>

---

## プロジェクト概要

本プロジェクトは感染症対策総論、ウイルス性肝炎、呼吸器・腸管ウイルス感染症、HIV/性感染症、細菌・スピロヘータ・リケッチア・結核・深部真菌感染症、寄生虫症、敗血症の抗菌薬治療を体系的に整理し、12 のトピック分類にわたる **95 件の主要臨床スキル**を収録しています。

**Source textbook**: Infectious Diseases, 10th Edition (People's Medical Publishing House)

**⚠️注意⚠️**：本スキルは診断・投与量・救急対応を含み、独立した医療助言として誤用される可能性があります。緩和策：出力は教育または臨床医によるレビュー済みの参考資料としてのみ使用し、最新のガイドライン・地域プロトコル・専門医の判断で検証してください。

**⚠️注意⚠️**：元コンテンツは臨床医限定の安全境界を常に厳守しているとは限りません。緩和策：診断・処方・投与量・救急処置・自己治療の判断を資格ある臨床医へエスカレーションするシステムレベルの医療安全ポリシーを導入してください。

## スキル分類一覧

| Topic | Skills | Summary |
|------|--------|------|
| `infectious-disease-control` 传染病防控总论 | 18 | HIV, 传播途径, 高危人群, 暴露风险, 预防, 消毒 |
| `liver-failure-support` 肝衰竭与人工肝支持 | 5 | 人工肝, 肝衰竭, 适应证, 禁忌证, 血液净化, 并发症 |
| `viral-hepatitis` 病毒性肝炎 | 5 | 慢性乙肝, 抗病毒治疗, 核苷类似物, 丙型肝炎, 疗效判断, 巨细胞病毒 |
| `respiratory-virus` 呼吸道病毒感染 | 5 | 流感, 抗病毒治疗, 用药方案, 麻疹, 诊断, 传染病 |
| `enterovirus-infection` 肠道病毒感染 | 6 | 脊髓灰质炎, 临床分型, 分期, 诊断, 鉴别诊断, 治疗 |
| `vector-borne-fever` 虫媒与出血热 | 4 | 肾综合征出血热, 实验室诊断, 抗体检测, 预防措施, 疫苗接种, 诊断标准 |
| `hiv-sti` 艾滋病与性传播感染 | 9 | HIV感染, 诊断标准, 实验室检测, 儿科, 艾滋病期, 机会性感染 |
| `bacterial-infections` 细菌性感染 | 11 | 细菌性腹泻, 抗菌治疗, 细菌性痢疾, 诊断标准, 粪便培养, 中毒型菌痢 |
| `spirochete-rickettsia` 螺旋体病与立克次体病 | 3 | 立克次体病, 恙虫病, 诊断, 治疗 |
| `tb-deep-mycosis` 结核病与深部真菌病 | 6 | 结核病, 诊断, 免疫学检查, 分子生物学诊断, 耐药检测, 念珠菌病 |
| `parasitic-disease` 寄生虫病 | 16 | 绦虫病, 诊断标准, 鉴别要点, 药物治疗, 囊尾蚴病预防, 泡型棘球蚴病 |
| `sepsis-antimicrobial` 脓毒症与抗菌药物应用 | 7 | 诊断标准, 败血症, 血培养, 治疗原则, 抗菌药物, 降阶梯治疗 |

## クイックスタート

### インストール

CLI:
```bash
openclaw skills install infectious-diseases-pmph-10edition
```

Prompt:
```bash
Before installing anything, inspect the ClawHub skill metadata and setup requirements.
If the skill asks you to install a third-party package or CLI, verify its source, maintainer, and package contents before running the install command.
Install the skill "Infectious Diseases-PMPH-10ed" (xllgreen/infectious-diseases-pmph-10edition) from ClawHub only after those checks pass.
Skill page: https://clawhub.ai/xllgreen/infectious-diseases-pmph-10edition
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
请说明「HIV传播途径与高危人群识别」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：HIV传播途径与高危人群识别
触发条件：IF 需要评估HIV暴露风险、传播途径或高危人群 THEN 按性接触、血液、母婴及其他医源性暴露分类判断
处理：HIV感染者和艾滋病患者是传染源，其血液、精液、阴道分泌物、胸腔积液、腹水、脑脊液、羊水和乳汁等可含病毒。传播途径包括：①性接触传播，为主要传播途径，包括同性、异性和双性性接触，无保护性接触风险更高，风险与性伴数量、性伴感染阶段、性交方式和保护措施有关；②经血液和血制品传播，如共用针具静脉吸毒、输入被污染的血液或血制品、介入性医疗操作；③垂直传播，感染HIV的孕妇可经胎盘、产道、产后血性分泌物和哺乳传播，HIV阳性孕妇约11%～60%会发生垂直传播；④其他，如接受感染者器官移植、人工授精、污染器械，医务人员被污染针头刺伤或破损皮肤受污染。男男同性恋、静脉注射药物依赖者、多性伴者、多次接受输血或血制品者为高危人群，15～49岁发病者占80%。
结论：暴露类型为{暴露类型}；若属于性接触、血液、母婴或医源性污染暴露，则存在HIV传播风险，需进一步检测和医学评估；食物、水、昆虫或日常接触目前无传播证据。
```
#### 2. **臨床症例**
Question:
```bash
请说明「HIV感染诊断标准」的判断依据与处理要点。
```
Answer (excerpt):
```bash
要点：HIV感染诊断标准
触发条件：IF 受检者符合成人/青少年/18月龄以上儿童任一感染条件， OR 符合18月龄及以下儿童任一感染条件 THEN 可诊断HIV感染
处理：成人、青少年及18月龄以上儿童，符合下列1项者即可诊断HIV感染：①HIV抗体筛查试验阳性和HIV补充试验阳性，补充试验包括抗体确证试验阳性、核酸定性检测阳性或核酸定量＞5000拷贝/ml；②有流行病学史或艾滋病相关临床表现，2次HIV核酸检测均为阳性；③HIV分离试验阳性。18月龄及以下儿童，符合下列1项者即可诊断感染：①为HIV感染母亲所生和2次HIV核酸检测均为阳性，第2次检测须在出生4周后采样进行；②有医源性暴露史，HIV分离试验结果阳性或2次HIV核酸检测均为阳性；③为HIV感染母亲所生和HIV分离试验阳性。
结论：符合对应年龄组任一项条件，可诊断为HIV感染；否则不能仅凭单一筛查结果确诊。
```
#### 3. **試験問題**
Question:
```bash
（选择题/简答）败血症疑诊与确诊依据 的关键处理是什么？教材如何表述？
```
Answer (excerpt):
```bash
要点：败血症疑诊与确诊依据
触发条件：IF 急性高热、白细胞及中性粒细胞明显增高且不限于单一系统，或局部感染加重、抗菌治疗无效、出现迁徙病灶，或严重基础病/导管者发热(T>38℃)、低体温、低血压(收缩压<90mmHg)、少尿(<20ml/h)且不能用其他原因解释，THEN 应疑诊败血症；血和/或骨髓培养阳性可确诊。
处理：结合感染灶、挤压疮疖史、导管、基础疾病及生命体征判断；使用抗菌药物前留取血培养，必要时加做骨髓培养。培养阳性即可确诊，阴性但临床高度怀疑时应复查并积极寻找迁徙病灶。
结论：疑诊败血症；血/骨髓培养阳性确诊
```

## 作者について

**xllgreen (https://xllgreen.github.io)** — medical student, Jiujiang University Clinical Medical College; tech enthusiast

## 技術サポート

- PDF2App: https://pdf2app.cn
- Claude Code for VS Code © 2026 Anthropic PBC
- DeepSeek API: https://platform.deepseek.com/
- Xiaomi Mimo API: https://platform.xiaomimimo.com/

## ライセンス

本プロジェクトは MIT-0 ライセンス（ClawHub スキル統一ライセンス）で公開されています。内容は人民衛生出版社『传染病学第10版』に基づく学習・臨床参考用の資料であり、著作権は原著者および出版社に帰属します。

## Star History

<a href="https://www.star-history.com/?repos=xllgreen%2Finfectious-diseases-pmph-10edition&type=date&legend=top-left">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&theme=dark&legend=top-left" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&legend=top-left" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xllgreen/infectious-diseases-pmph-10edition&type=date&legend=top-left" />
 </picture>
</a>
