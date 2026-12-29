---
displayName: 设计前规格与 corner 输入核对
name: hw-spec-corner
version: 1.0.0
allowed-tools: "Read, Bash, Glob, Grep"
description: "Offline pure-standard-library linter for requirement and corner specs: checks min/max/unit/source completeness, inverted ranges, nominal out-of-range, duplicate names, unit-role mismatch and required voltage/current/temperature roles; lists undeclared transient or lifetime constraints in unverified instead of claiming full pass."
examples_en:
  - Check the voltage, temperature ranges and sources in my product spec before design starts
  - Lint these operating voltage and current limits against corner spec rules
  - Find parameters in my requirement spec that lack units or a traceable source
license: MIT-0
---



# hw-spec-corner — 设计前规格 / corner 输入核对

把「需求/规格书参数」在设计动手前先过一次确定性契约检查：区间不倒置、单位与角色对得上、每个边界有来源、电压/电流/温度基本维度不缺。脚本只做**确定性规则核对**，不替人拍板指标。

## 快速开始

在本技能目录下执行脚本（读随包示例，纯离线）：

```bash
python scripts/spec_lint.py check --spec examples/valid_spec.json
```

自测（不联网、不读外部文件）：

```bash
python scripts/spec_lint.py --selftest
```

## 输入格式速览

顶层对象含 `params` 非空数组，每项至少给：

| 字段 | 必填 | 说明 |
|---|---|---|
| `name` | 是 | 参数名，不可重复 |
| `role` | 建议必填 | `voltage` / `current` / `temperature` / `power` / `transient` / `lifetime`；前三个角色必须至少各有一条 |
| `min` / `max` | 是 | 数值上下限（拒绝布尔值冒充数字） |
| `unit` | 是 | 与该 `role` 匹配的单位白名单（如 `voltage` 只收 `V`/`mV`） |
| `source` | 是 | 非空来源出处（规格书章节 / 评审纪要编号），无来源不收 |
| `nom` | 否 | 标称值，填了就必须落在 `[min, max]` 内 |

完整单位表与规则码见 [规则与 Schema 分册](references/spec-rules.md)；可对照 [有效示例](examples/valid_spec.json) 与 `examples/invalid_range_spec.json`。

## 工作流（带 A1 回读与 A15 风险标签）

1. **整理参数表**：把需求书/会议纪要里的电压、电流、温度、负载瞬态、寿命约束整理成上述 JSON；每个数值标明出处。
2. **执行核对**（风险标签：`Read-Only / Headless`，不加 `--out` 时不写任何文件）：

   ```bash
   python scripts/spec_lint.py check --spec examples/valid_spec.json
   ```

3. **看 `status` 与 `unverified`，不只看退出码 0**：
   - `PASS`：规则错误 0 且无未验证项（仅表示输入契约完整）；
   - `PASS_WITH_UNVERIFIED`：退出码也是 0，但有 `unverified`（如缺负载瞬态或寿命约束）——**必须逐项回问需求方确认是否适用**；
   - `FAIL`：退出码 1，按 `errors[].code` 修改输入后重跑。
4. **可选落盘与回读（A1）**：加 `--out report.json` 时风险标签变为 `Local-File-Write`。写完后必须重新打开 `report.json` 核对 `status`、`errorCount`、`paramCount` 与终端输出一致，并核对文件非空、UTF-8 可解析。

## 与相邻技能的路由边界

| 需求场景 | 用哪个 |
|---|---|
| 设计前定义规格区间、来源三元组与 corner 输入完整性 | 本技能 `hw-spec-corner` |
| 替代元器件参数余量/封装脚序/库存核对 | `hw-part-selection` |
| 投产前 Gerber/BOM-CPL/钢网/拼板核对 | `hw-dfm-release` |
| 温压拉偏与老化试验矩阵生成 | 用 `embedded-production-test`（其扩展矩阵脚本在产线测试技能内） |

## Gotchas（踩坑实录）

> 以下条目来自本技能真实测试断言与报错分支（可在 `tests/test_spec_lint.py` 复现），不虚编现场案例。

- **失效**：只看命令退出码 0 就认定「规格全部边界齐了」，漏看 `status=PASS_WITH_UNVERIFIED`（未给 transient/lifetime 时脚本仍返回 0，`test_valid_minimal_returns_pass_with_unverified_for_optional_roles` 锁定）  
  **绕法**：退出码 0 只说明无规则 ERROR；交付前必须解析 JSON 的 `status` 与 `unverified`，把未声明的瞬态/寿命约束逐条列给需求方确认。
- **失效**：把 `min`/`max` 写成布尔值 `true`/`false`（Python 里 `True == 1`），或用单位 `mohm` 填电流参数（`test_nominal_outside_range_caught_and_bool_min_rejected`、`test_unit_role_mismatch_and_ambiguous_mohm_rejected`）  
  **绕法**：脚本显式拒绝布尔值，并按角色单位白名单拦截歧义单位；输入 JSON 时数值只写纯数字，`mΩ`/`MΩ` 歧义拼写先人工统一成明确物理量与单位。
- **失效**：以为单位核对会顺带把 `12 mV` 换算成 `0.012 V`（本脚本只做角色单位集匹配，不做跨单位换算）  
  **绕法**：同一物理量上下限先用同一单位表达再录入 JSON；单位只在同一角色允许集内匹配（`V` 与 `mV` 都允许，但混填会导致数值口径差 1000 倍，需人工统一）。
- **失效**：把 `status=PASS` 理解成「方案可行/参数选得够」  
  **绕法**：本工具只证明区间形式、来源和维度契约完整；参数余量是否够要再交 `hw-part-selection` 核对。

## 常见问题

- **为什么缺寿命约束不算 ERROR？** 寿命约束并非所有产品都有统一年限口径，强制编一个数字比标「未验证」更危险；脚本把它放进 `unverified` 并要求人工确认。
- **负例测试文件能直接跑吗？** `examples/invalid_range_spec.json` 是故意写反的区间示例，运行会返回退出码 1 并列出 `SPC-RANGE-INVERTED`，属于预期拦截结果。

## 输入数值契约与严格模式（2026-12-29 增补，未升版本）

- **非有限值一律拒收**：规格 JSON 里的裸 `NaN` / `Infinity` / `-Infinity` 常量，以及 `1e999` 这类指数溢出成 `inf` 的写法，全部在读入层拦下，退出码 **2**、`status=INPUT_ERROR`、`code=E_NONFINITE_INPUT`。这条是必要的：`min > max` 对 NaN 恒为假，不拦就会静默判「区间正常」。
- **`--strict`（M1 同标准）**：存在 `unverified` 未判定项时退出码由 0 变 1，默认行为不变。放在子命令前后都可以：
  `python scripts/spec_lint.py check --spec <json> --strict` 或 `python scripts/spec_lint.py --strict check --spec <json>`。
  用途：把「未声明瞬态/寿命约束」当阻断项卡交付时打开。
- 回归：`tests/test_nonfinite_guard_20261229.py`、`tests/test_strict_exit_code.py`。

## 能力边界

- **明确不做**：不做跨单位自动换算、不联网查询元器件库存与价格、不替代 datasheet 逐字核对、不替工程师拍板设计指标或做电路/PCB 设计签核。
- **已知限制**：只做静态 JSON 参数契约核对；跨参数耦合约束（如「电压升高时最大电流须降额」）不在规则内，须人工补充评审。
- **证据强度**：规则码与退出码经 11 个本地 pytest 与内置自测验证 [实测]；字段命名与角色集合属本工具契约 [基线]，未经第三方审核，不宣称已审核。
