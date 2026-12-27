# ct-datacheck 规则成熟度与回扫规范（rule_maturity.md）

> 本文件定义 ct-datacheck 规则的成熟度分级、升级路径与回扫闭环机制。
> 共享 QC 规则库（ct-base/references/qc_rules.md）的单一事实来源。

---

## 1. 规则成熟度分布

### 当前成熟度（v0.5.0 起）

| 规则组 | 编号范围 | 当前成熟度 | 目标成熟度 |
|---|---|---|---|
| 单域数据质量 | DC.001-DC.009 | Automated | Gated |
| 单域扩展（CM/DS/SV） | DC.010-DC.018 | Automated | Gated |
| 离群检测 | DC.019-DC.020 | Scannable | Automated |
| 临床范围 | DC.021 | Automated | Gated |
| 跨域逻辑 | DC.101-DC.110 | Automated | Gated |

### 成熟度定义（与 ct-base/references/qc_rules.md 一致）

- **Advisory**：文字描述，依赖 AI 遵循
- **Scannable**：有正则/脚本，人工执行
- **Automated**：引擎自动运行
- **Gated**：交付前置条件，未通过不得交付

### 升级路径

```
Advisory → Scannable → Automated → Gated
```

**升级条件**：同类 issue 在 ≥2 次运行中重复出现，或规则判定可被确定性算法表达。

---

## 2. 回扫闭环

### 触发条件

1. **新增规则**：Advisory → Scannable 或更高级时，对已生成 qc_issues.csv 全量回扫
2. **规则升级**：Scannable → Automated / Gated 时，对同批已校验文件全量回扫
3. **发现新错误模式**：人工或 AI 发现新错误 → 提取模式 → 全量回扫

### 七步闭环

```
1. 发现 — 识别新错误模式或新规则
2. 提取 — 将错误转为可识别的正则/脚本
3. 全扫 — 对同批及既有文件运行扫描
4. 修复 — 修复所有命中项（人工或自动）
5. 复验 — 重新运行全部 QC 规则
6. 记录 — 记录规则、范围、命中数、修复数
7. 闭环 — 确认零残留后关闭本次回扫
```

### 回扫命令

```bash
# 对指定目录回扫某规则
python scripts/datacheck_build.py --data data_dir --rescan --rule DC.001

# 全量回扫所有 Automated 规则
python scripts/datacheck_build.py --data data_dir --rescan
```

### 回扫输出

```json
{
  "rescan_id": "RES-YYYYMMDD-NNN",
  "timestamp": "ISO-8601",
  "trigger": "new_rule_or_upgrade",
  "rule_id": "DC.001",
  "files_scanned": 42,
  "issues_found": 7,
  "issues_fixed": 7,
  "remaining": 0,
  "status": "closed"
}
```

---

## 3. 结构化审核步骤

审核 ct-datacheck 结果时，按以下固定顺序执行：

| 步骤 | 职责 | 可自动化 |
|---|---|---|
| R1 加载规则 | 加载 DC 规则 + CORE 规则，输出成熟度分布 | 是 |
| R2 单域扫描 | 逐域运行 DC.0xx | 是 |
| R3 跨域扫描 | 运行 DC.1xx | 是 |
| R4 人工复核 | 复核 WARNING 级 issue，判断是否预期 | 否 |
| R5 研究逻辑核对 | 依据 SAP/define 确认筛选条件/变量映射 | 半自动 |
| R6 结构验证 | 检查变量定义顺序、反模式、参数一致性 | 是 |
| R7 全量回扫 | 新规则触发全量历史文件扫描 | 是 |
| R8 留痕 | 生成 audit_trail JSON | 是 |

---

## 4. 规则注册表扩展

每条规则增加 `maturity` 字段，用于输出成熟度分布报告：

```python
RULES = {
    'DC.001': {
        'func': rule_dc001_missing_required,
        'description': '缺失值检查',
        'severity': 'Error',
        'maturity': 'Automated',
    },
    ...
}
```

CLI 新增 `--list-maturity` 参数输出当前规则成熟度分布。
