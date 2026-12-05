HaluCatch 模块化拆分 — 设计决策说明

> 本文档同步至 v1.8.8 代码现状；行数随实现演进会有小幅漂移。

## 目录结构

```
halucatch/                    # 核心包
├── __init__.py               # 仅导出版本 __version__（3 行）
├── __main__.py               # python -m halucatch 入口（~5 行，调 cli.main）
├── config.py                 # MESSAGES(zh-CN/en) + detect_system_locale（~231 行）
├── scanner.py                # scan_folder + _is_test_file + _extract_version（~228 行）
├── classifier.py             # classify_skill（~19 行）
├── evaluators/               # 五维评估（地基/代码/规则/护栏/复杂度）+ 方法论自检
│   ├── __init__.py           # 聚合导出（~17 行）
│   ├── foundation.py         # check_foundation（~75 行）
│   ├── code_risks.py         # check_code_risks（~362 行，多语言扫描 + lang_stats）
│   ├── rules.py              # check_rules + _is_tool_skill（~88 行）
│   ├── guardrails.py         # check_guardrails + _branch_density（~216 行）
│   ├── complexity.py         # check_complexity（~686 行，最大评估器：代码工程型 11 项 / 方法论型 9 项加权平均 + 覆盖率折扣）
│   └── methodology.py        # check_methodology（~78 行）
├── reporter.py               # generate_report，输出专业版/标准版/AI 行动版三份报告（~446 行）
└── cli.py                    # main + _read_config_lang + _friendly_error（~182 行）
halucatch_core.py             # 向后兼容入口（~21 行，导入 halucatch.cli.main）
```

## 设计原则

1. **零依赖**：所有模块仅使用 Python 标准库（locale/json/argparse/datetime），不引入外部包。
2. **单一职责**：每个模块对应一个功能边界，模块内高内聚。
3. **AI 可复现**：绝大多数模块单文件 ≤200 行，便于 AI 完整理解；大型模块豁免但保持模块内结构清晰——`complexity`(~686)/`reporter`(~446)/`code_risks`(~362) 因承载多指标评估与三版报告而超出。
4. **向后兼容**：`halucatch_core.py` 保留，所有现有用法不受影响。
5. **可扩展**：新增评估维度时，只需在 `evaluators/` 下新建文件，`evaluators/__init__.py` 注册即可。

## 依赖关系

```
__main__.py ──▶ cli.main
cli.py ──▶ scanner.py · classifier.py · evaluators/* · reporter.py · config.py
reporter.py ──▶ classifier.py · config.py
evaluators/ 内部单向链:  methodology ──▶ guardrails ──▶ rules
```

要点：

- `cli.py` 是唯一入口/协调者：扫描（scanner）→ 分类（classifier）→ 五维评估（evaluators）→ 生成报告（reporter）。
- `reporter.py` 只依赖 `classifier`（判 Skill 类型）与 `config.MESSAGES`；评估结果由 cli 收集后以 dict 传入，`reporter` 不直接 import 任何 evaluator、也不消费 scanner 输出。
- `evaluators/` 对外经 `__init__.py` 聚合导出六个 check；模块间仅一条单向链：`methodology` 复用 `guardrails._branch_density`，`guardrails` 复用 `rules._is_tool_skill`。
- `scanner.py`、`classifier.py`、`config.py` 相互独立，仅使用标准库。
