---
name: portfolio-risk-contribution
display_name: "组合波动风险贡献拆解"
version: "1.0.0"
description: "Decompose volatility from signed exposures and covariance, flagging asymmetry and nonpositive variance."
description_zh: "按有符号敞口和协方差方阵拆解组合波动，提示矩阵不对称及方差非正。"
---
# 组合波动风险贡献拆解

适用于核对同一期间、统一单位的组合数据和对冲效果。仅作辅助测算，不构成最终审计结论或投资建议。
未确认的政策参数均为 **拟议 / PENDING_POLICY_PARAM**。本版没有可配置业务阈值。

## 使用示例

在仓库根目录运行，Python 3.10+，仅依赖标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input portfolio.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。演示故意使用不对称矩阵。
`--format json|md` 默认 md。Markdown 表格用行内代码显示标识，保留 `__A__` 等标识中的下划线。JSON 中的 `id` 保留原字符串。
正常或仅警告返回 0，启用 `--strict-exit` 时任一 CRITICAL 返回 2，否则仍返回 0。
输入或命令行错误返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

portfolio.json 示例（UTF-8，可含 BOM）如下。

```json
{
  "exposures": [{"id": "A", "value": 3}, {"id": "B", "value": "-4"}],
  "covariance": [[1, 0], [0, 1]]
}
```

示例方差为 `25.000000`，波动率为 `5.000000`，贡献依次为 `1.800000`、`3.200000`，无预警。

## 输入约定

对象字段均必填，拒绝多余字段与重复键。字段名和字符串值均不允许 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

- `exposures` 为 1 至 500 个对象组成的数组。每项 `id` 为区分大小写的唯一字符串，限 1 至 64 个 Unicode 字母数字、下划线、点或连字符。`value` 为有符号敞口，可为零。
- `covariance` 为与敞口顺序一致的 N × N 数值数组。对角线须非负，其他元素允许负值。
- 数值接受 JSON 数字或十进制字符串，整数部分必填，可有负号和小数部分，整数和小数部分各最多 36 位 ASCII 数字。拒绝布尔、非有限数、空白和指数记法。

## 计算与边界

设敞口为 x，矩阵为 C。按输入顺序计算 m = Cx、v = xᵀm、σ = √v。正方差时第 i 项贡献为 xᵢmᵢ/σ。
使用 Decimal，按未舍入值判定，各结果独立 ROUND_HALF_UP 保留六位，负零归零。分项显示值之和可能有尾差。

|条件|处理|
|---|---|
|Cᵢⱼ 等于 Cⱼᵢ|通过对称性检查|
|Cᵢⱼ 小于或大于 Cⱼᵢ|CRITICAL ASYMMETRIC_COVARIANCE，报告首对冲突的零起始下标，原矩阵结果仅供排查|
|v < 0|CRITICAL NONPOSITIVE_VARIANCE，波动率和贡献均为 null|
|v = 0|同一告警，波动率为 0，贡献为 null|
|v > 0|计算贡献，负贡献表示抵减，不单独预警|

两类告警可并存。工具不验证矩阵整体半正定性、数据来源或期间一致性，不自动修正矩阵。

## JSON 输出

- `skill_id` 固定为 `420_portfolio_risk_contribution`，`policy` 为 `拟议 / PENDING_POLICY_PARAM`，`disclaimer` 为辅助测算声明。
- `variance`、`volatility` 分别为方差和波动率。计算结果均为六位小数字符串，无法计算时按上表返回 null，Markdown 显示“不可用”。
- `items` 为按输入顺序排列的对象数组，每项含 `id`、`exposure`（未舍入敞口的十进制字符串）、`marginal_covariance`（mᵢ）、`contribution`（波动贡献）。
- `alerts` 为告警数组，无告警时为 []。每项含字符串 `level`（CRITICAL）、`code`（见边界表）、`message`（中文说明）。

## 资源索引

- `engine.py` 提供 CLI、脱敏演示与计算逻辑。
- `test_engine.py` 提供标准库 unittest 回归测试，在当前进程内验证 CLI 入口和退出码。
