---
displayName: EMC 预一致性与整改量产门禁
name: hw-emc-precompliance
version: 1.0.0
allowed-tools: Read, Bash, Glob, Grep
description: "EMC pre-compliance helper: lambda/20 slit length checks, ordered triage for RE/CE/ESD/EFT and other categories with non-probabilistic statistics disclaimers, SMT producibility gate for prototype-only hand fixes, and GB/T 18268.1-2025 checklists."
examples_en:
  - RE emissions failed, give me a triage order that checks environment first
  - Passing EMC on a prototype with copper tape on the seam - can we mass produce this
  - Is a 15 mm seam too large at 1 GHz and 6 GHz
license: MIT-0
---



# EMC 预一致性与整改量产门禁

EMC 整改最容易掉进两个坑：
1. **拿统计数字当本板诊断**：听说「电源滤波不当占 32%」就不测近场直接加滤波器；听说「环境误判 18%」就死活不肯怀疑暗室布置。
2. **手改样机陷阱**：工程师在样机接缝随手贴一圈铜箔、飞线串个磁环，频谱掉下来了就收工——到了 SMT 产线，铜箔形状、飞线位置和搭接压力根本复制不出来，量产机集体翻车。

本技能用离线脚本把尺度核算、排查顺序和量产转化门禁固定下来。**不给出「认证必过」结论，也不凭记忆写法定限值数字。**

## 快速开始

先跑离线自测（退出码 0 表示脚本正常）：

```bash
python scripts/emc_precheck.py --selftest
```

缝隙尺度与测试类别排查（返回 0）：

```bash
python scripts/emc_precheck.py slit --length-mm 15 --freq-mhz 1000 6000
python scripts/emc_precheck.py triage --category RE
```

整改可量产门禁（手改无量产替代样例返回 1，SMT 转化样例返回 0）：

```bash
python scripts/emc_precheck.py remedy-check --plan examples/remedy_hand_mod.json
python scripts/emc_precheck.py remedy-check --plan examples/remedy_production_ready.json
```

标准核对清单（只给核查项与待确认声明，返回 0）：

```bash
python scripts/emc_precheck.py standard --part GB/T18268.1-2025 --scope all
```

## 四项检查怎么判读

### 1. 缝隙 λ/20（`slit`）

- 波长 `λ = c / f`（光速取 299792458 m/s），λ/20 门槛：1 GHz ≈ **14.9896 mm**（常说 15 mm），6 GHz ≈ **2.4983 mm**（常说 2.5 mm）。
- 只要存在 `slitLengthMm > lambda20LimitMm` 的行，该缝隙在对应频率标 `exceedsLambda20=true`。
- 边界细节：因为精确值是 2.4983 mm 而非整 2.5 mm，**2.5 mm 的缝在精确判据下也算略超 6 GHz λ/20**。
- 输出强制附带限制声明：λ/20 是尺度经验线，不等于屏蔽效能计算；真实屏蔽还看缝深（波导截止）、接缝接触阻抗、内部激励强度与引出线缆共模天线效应。

### 2. 排查顺序与统计背景（`triage`）

- 支持 `RE`（辐射发射）、`CE`（传导发射）、`ESD`（静电）、`EFT`（电快速瞬变）、`SURGE`（浪涌）、`RS`（辐射抗扰）、`CS`（传导抗扰）、`DIP`（电压跌落/中断）八类。
- 每类给出带顺序号的 `orderedSteps`（先做第 1 步再做第 2 步）：RE 第 1 步固定是**确认不是测试环境假象**（关被测件测本底、查校准系数、查极化与参考板）。
- `statisticalContext` 原样保留总纲 1480 例统计数字：RE 12.0% 为最大项（分母口径未给出）、电源滤波不当 32%、接地不良 +40%、外壳 27%、软件看门狗 +35%、环境误判 +18%、滤波整改有效率 83.4%、铁氧体 57.6%。
- **汇报纪律**：必须说明这些百分比是案例统计分布或关联因素比例，分母口径未逐项核验，**不是本板某项根因的概率**；看门狗 +35% 也不等于「加看门狗能治好 EMC」——看门狗只能复位恢复，不解决辐射源或泄放路径。

### 3. 整改可量产门禁（`remedy-check`）

JSON 字段规则与常见 SMT 转化方向见 `references/emc-triage-and-remedy-rules.md`。判定要点：

| 情况 | 结果 | 规则 ID |
|---|---|---|
| `prototype_only=true` 或 `method_type` 为 `flywire`/`copper_tape`/`hand_wound_ferrite` 等手改类，且未给 `smt_alternative` | ERROR，退出码 1 | `EMC-REMEDY-NOT-PRODUCIBLE` |
| `smt_alternative` 文本里仍含「手工焊/手贴/飞线/铜箔胶带」等字样（假替代） | ERROR，退出码 1 | `EMC-REMEDY-NOT-PRODUCIBLE` |
| 有 `smt_alternative` 但 `smt_alternative_verified` 为 `false` | 不阻断，WARN（提示贴片件寄生参数与手改件不同，须正式工艺复测） | `EMC-SMT-ALT-UNVERIFIED` |
| 未做单变量 A/B 对照（`verified_a_b` 不为 `true`） | 不阻断，WARN | `EMC-REMEDY-AB-NOT-ISOLATED` |
| 有量产替代、替代已复测、有 A/B 证据 | errors=0, warnings=0（仍附安规/未核清单） | 无 |

### 4. 标准核对清单（`standard`）

- 内置 `GB/T18268.1-2025`（测量、控制和实验室用的电设备 电磁兼容性要求 第 1 部分：通用要求，对应 IEC 61326-1:2020 技术体系，采标细节以正式前言为准 `[待确认]`）。
- 按端口 `scope`（`enclosure` / `power_ac` / `power_dc` / `signal_io` / `performance` / `all`）输出核查清单。
- 故意**不内置 dBµV/m、dBµV 限值数字或放电电压等级数字**：这些法定数值与性能判据适用条款由脚本列为 `officialTextMustConfirm`，标 `[待确认：以现行正式标准文本及认证机构受理口径为准]`，避免 AI 背错数字误导整改目标。

## 常见问题

- **Q：λ/20 过了是不是屏蔽就没问题？**
  A：不是。长缝超 λ/20 提示泄漏风险大，但短缝若刚好切割电流回流路径、或缝隙直通内部强场，同样可能严重泄漏；外接线缆往往比机壳缝更是主要辐射天线。
- **Q：我把 `method_type` 改成 `filter_cap` 避开手工分类，脚本是不是就查不出来了？**
  A：脚本按你填的 `method_type` 和 `prototype_only` 判断，同时也看你写的 `fix` 与 `smt_alternative` 语义是否一致——给 AI 汇报或交工艺评审时**必须如实填原型手段与量产工艺**，自欺写错类型只会害自己的产线。工艺负责人审核时应人工核对实物照片。
- **Q：为什么 `standard` 不直接告诉我 30 MHz~1 GHz 限值是多少？**
  A：不同产品标准、测试距离（3 m/10 m）、Class A/B 和端口类别限值不同，凭记忆写一个数最容易错。脚本给你需要确认的参数清单，精确限值请从正式标准文本查表后填入你的测试记录。

## Gotchas（踩坑实录）

- **坑：把 6 GHz λ/20 当整 2.5 mm 用，导致 2.5 mm 缝被判「刚好达标」。** 精确值是 2.49827 mm，2.5 mm 实际略超。
  **绕法**：脚本用精确光速常数判定，测试里专门用 `2.5 mm`（超）与 `2.0 mm`（不超）对照锁定。
- **坑：`smt_alternative` 写成「产线手工焊一颗电容」骗过「非空替代」检查。** 早期只看字符串非空就会放过。
  **绕法**：脚本对替代文本做手工关键词扫描（`手工焊/手贴/飞线/铜箔胶带` 等），命中同样报阻断 ERROR，回归测试已覆盖。
- **坑：看门狗被当成 EMC 整改措施写进方案。** 复位恢复只是故障后兜底，不阻止干扰发生。
  **绕法**：ESD triage 输出明确注明看门狗统计关联 +35% 与容错恢复边界；`triage` 要求先查泄放路径与保护器件接地。

## 能力边界

- **明确不做**：不出具法定认证通过结论，不内置或编造 GB/T 18268.1 等标准的法定限值电压数字；不替代正式认证实验室测试，不做 SI/PI 电磁场数值仿真；内置 GB/T 18268.1-2025 未经官方文本核对的限值数字；把模板全 null 行当作限值已核对通过。
- **已知限制**：RE/CE 等失败项统计占比是经验背景分布，不等于本板根因概率；λ/20 缝隙判据只是经验几何门槛，实际屏蔽效能还受缝隙形状与搭接影响；案例库 8 个条目为统计背景与方法模板整理，具体整改效果须在相同测试布置下实测，不可按案例直接承诺 dB 改善值；port-verify 只核 limitValue 是否有来源三要素字段，不核实所填页码对应文字是否真是该限值。
- **证据强度**：λ/20 数值（1GHz 14.9896 mm、6GHz 2.4983 mm）与整改门禁经本地脚本测试 [实测]；统计背景比例为文献/经验分布 [自述]，未经第三方审核，不宣称已审核；案例库与端口模板/核验工具经本地测试覆盖 [实测]；除原厂文档外未经第三方审核，不宣称已审核。

## A7 输入来源契约与 A15 风险标签（可选严格模式，默认用法不变）

- **默认行为不变**：不传 `--input-spec`/`--strict-input`/`--risk-label` 时，CLI 参数、默认计算结果与 JSON 字段与此前完全一致（改造前后默认命令输出逐字节比对一致）。
- **`--input-spec <json>`**：从 JSON 读取带来源参数，格式为 `{"参数名": {"value": 数值或数值数组, "unit": "单位", "source": "出处"}}`（参数名用选项 `--xxx-yy` 对应的下划线 dest 名 `xxx_yy`）；拒绝空单位、空出处、布尔冒充数字、单值参数塞数组和未知参数名。
- **`--strict-input`**：开启严格档后，命令行里任何未经 `--input-spec` 提供来源的裸数值参数一律拒绝，输出 `{"error": ..., "code": "E_INPUT_SOURCE"}` 并以**退出码 2** 退出。
- **严格档示例命令**（在本技能目录执行，读随包示例返回 0）：

  ```bash
  python scripts/emc_precheck.py slit --length-mm 10 20 --strict-input --input-spec examples/a7_input_spec.json
  ```

- **来源回显**：启用 `--input-spec` 时把实际采用的来源记录回显（本脚本写在结果 JSON 的 `inputsWithSource`；若脚本为多分支输出则输出到 stderr 的 `a7Provenance` JSON 行，不污染 stdout 原有 schema）。
- **A15 风险标签 `--risk-label`**：传该可选开关时在结果 JSON 附加 `riskLabel`（只读计算输出为 `Read-Only / Headless`；若传入输出文件路径参数则为 `Local-File-Write`）；不传则不加键。
- **注意**：来源字段非空只代表调用方填写了出处字符串，不代表该来源数值已被物理实测独立证实。

## 深化扩展（2026-12-29 源码增补，未升版本）：整改案例库与端口—条款映射模板

- **`scripts/emc_case_port.py`**（纯标准库离线）三个子命令：
  - `cases [--category RE|CE|ESD|EFT|SURGE|RS|CS|DIP] [--evidence-level ...]`：查询 `references/emc-rectification-cases.json` 8 个整改案例（统计背景逐字引用总纲 §E5 的 1480 例分布并标 `[基线]`，长平行走线个案标 `[自述]`；每条带 `verificationMethod` 测量验证方法与 `limits` 非保证声明，不编造实验室整改前后 dB 数字）。
  - `port-template [--ports ...] [--out <json>]`：生成 `power_ac`/`power_dc`/`signal_io`/`enclosure` 端口测试项与条款映射模板，所有 `limitValue`、`standardClause`、`sourcePage` 一律为 `null`（不内置未经官方文本确认的法定限值数字）。
  - `port-verify --matrix <json> [--out <json>]`：核验填好的端口矩阵——未填限值的行如实列入 `unverified`（退出码仍 0，不冒充通过）；凡填了非空 `limitValue` 的行，必须是数值（布尔值拒绝报 `EMC-LIMIT-BAD-NUMBER`）且同时具备 `limitUnit`、`standardClause`、`sourcePage` 三要素，否则报 `EMC-LIMIT-UNSOURCED` 退出码 1。写出文件后自动 A1 回读核对。

在本技能目录执行的复核命令（均返回 0）：

```bash
python scripts/emc_case_port.py cases --category RE
python scripts/emc_case_port.py port-template --ports power_ac
python scripts/emc_case_port.py port-verify --matrix examples/port_matrix_template_example.json
```

