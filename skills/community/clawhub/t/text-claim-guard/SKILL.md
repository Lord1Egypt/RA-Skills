---
name: text-claim-guard
displayName: 事实保全守卫
description: "Checks whether a rewrite changed facts: sentence-by-sentence comparison flagging changes to numbers, identifiers, modality, negation, quantifiers plus added/deleted sentences. Standard-library only, read-only."
version: 1.0.6
allowed-tools: Read, Bash
license: MIT-0
examples_en:
- "Check whether the rewrite changed any facts"
- "Flag every number or modality change in this revision"
- "Find where a hard requirement was softened into a suggestion"
---



# 事实保全守卫

**它只守一件事：改写有没有把事实改掉。**

不做去 AI 味、不做润色、不给文风打分、不发明任何文本。输入原文和改写稿，输出"哪些变更需要说明理由"的清单。

## 为什么需要它

去 AI 味、翻译、精简、改写都有同一个风险：**形式变漂亮了，事实边界悄悄变了**。

- "必须 < 10 A" → "可以 < 10 A"：强制程度反了
- "所有样本通过" → "部分样本通过"：量词反了
- "不代表通过" → "代表通过"：否定丢了
- "126 组" → "200 组"：数字变了

这些用肉眼逐句盯很容易漏。本工具用确定性规则抓，抓到就要求作者给出理由——给不出就撤回。

## 30 秒上手

```bash
python scripts/claim_guard.py --original 原文.md --revised 改写稿.md
python scripts/claim_guard.py --original a.md --revised b.md --format json
```

退出码：`0` 无待说明变更 / `1` 有待说明变更 / `2` 用法或输入错误。

仅标点变化可用授权规则豁免（不改变事实）；规则键只接受白名单内的 `style-punctuation`：

```bash
python scripts/claim_guard.py --original a.md --revised b.md --licensed-rule style-punctuation
```

**授权规则只认白名单：`style-punctuation` 是唯一生效规则键，只豁免 `punctuation`（标点/空格）类变更；传 `number`、`modality` 等事实类名字或自造规则名一律忽略（不产生豁免），`unlicensed` 永不豁免。**

## 检查维度

| 类型 | 抓什么 | 例子 |
|---|---|---|
| `number` | 数字内容变化 | 126 → 200 |
| `identifier` | 反引号标识符 / 拉丁标识符增删替换 | `v1.3.0` → `v1.2.0` |
| `modality` | 模态词集合变化 | 必须 → 可以、不得 → 允许 |
| `negation` | 否定词集合变化 | 不代表 → 代表 |
| `polarity` | 否定词没变但句子大幅重写（否定对象可能被换了） | 见测试 |
| `quantifier` | 量词集合变化 | 所有 → 部分、仅 → 至少 |
| `punctuation` | 仅标点/空格变化（低风险） | 。→ ! |
| `unlicensed` | 改写没有被任何规则解释 | 同义词替换但无授权 |
| `added` / `deleted` | 新增/删除整句 | 必须说明来源或删除理由 |

## 边界与诚实声明

1. **守卫不判断改写是否正确**，只判断"有没有变"。变更合理与否由人决定。
2. **纯调序不误报**：子句换位但相似度仍高时不报 polarity（实测 0.73 > 0.55 阈值不误报）。
3. **句子对齐靠相似度**（默认 0.55 阈值，可 `--threshold` 调）。极低相似度的整段重写会退化成"大量新增/删除"，需要人工核对——工具会如实报告，不假装配对成功。
4. **中英文混合句按汉字/拉丁字母数量判语种**；跨语种改写可能漏检，属已知边界。
5. **不识别同义词替换的事实等价**（"低于" vs "小于"）——这类变更标 `unlicensed`，由人判断是否需要说明。
6. **输入文件永不被修改**，不联网，不执行文本里的任何内容。

## 与去 AI 味技能的分工

本技能是**内容侧**（`src/skills/`），不属于嵌入式体系。它只做"改完之后守事实"这一半：

```
去 AI 味 / 润色 / 翻译  →  产出改写稿
                              ↓
                    text-claim-guard  ← 本技能
                              ↓
                   待说明清单 → 人逐条裁定
```

## 来源与致谢

设计对标 `processmission/agent-skills` 的 `compare_claims.py`（MIT）。本实现为纯标准库重写，去掉第三方依赖，保持"每处变更需要理由"的核心纪律。

## 复核命令

```bash
python -m pytest tests/test_claim_guard.py -q    # 19 passed
python scripts/claim_guard.py --original tests/samples/original.txt --revised tests/samples/clean_revised.txt   # exit 0
python scripts/claim_guard.py --original tests/samples/original.txt --revised tests/samples/bad_revised.txt     # exit 1，6 条 finding
```

## Gotchas（踩坑实录）

> 以下条目全部来自 `tests/test_claim_guard.py` 真实断言（本地 pytest 22 项全过），引用文件随包保留在 `tests/` 内可追溯。

- **失效**：看到「必须」改成「低于/小于」措辞就报语义漂移（`test` 断言：`必须小于 10 A` 与 `必须低于 10 A` 的 `kinds_for` 结果里 `modality` 为 0 命中），把同义改写给误判成红线  
  **绕法**：只看脚本判出的类别标签：`必须→可以` 才报 `modality`，`小于→低于` 不报；若只改了结尾标点（`test` 断言 `== ["punctuation"]`），单独评估是否接受。
- **失效**：以为正文里只要数字变了就必报 `number`（测试断言 `采集 126 组数据` 改为 `已采集 126 组数据` 时 `"number" not in kinds_for(...)`），漏看或误读增删状语的情况  
  **绕法**：`claim_guard.py` 的数字比较带语境过滤；审计时以完整 `report["summary"]` 与各项 `kinds` 清单为准，不能只凭肉眼看 diff 里的数字字面。
- **失效**：文本里没有改词，只是补了一个内联代码标识符（如加上反引号包住的 `motor-pid-tuner`）就被当成普通措辞微调放过（测试断言报 `identifier`）  
  **绕法**：把 `identifier` 类告警当显式变更对待——凡涉及技能名/标识符增减，必须回原稿核对指向对象是否被换包或改名。
