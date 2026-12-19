# 品牌与自定义配色（Branding）

> **何时读我**：接入机构/企业品牌色、按图型定制配色、或导出色板做设计交接时。
> **最短路径**：写一个 `brand.json` → `--palette-file brand.json`；交接用 `--export-palette out.json`。
> **回 INDEX**：SKILL.md「文件索引与 30 秒路由」。

## 一、配色文件 schema（v8.4.3）

```json
{
  "name": "acme-brand",
  "colors": ["#123456", "#778899", "#aa5500"],
  "roles": {"treatment": "#0a7d5a", "control": "#6b6b6b"},
  "charts": {"line": ["#8b0000", "#551a8b"]}
}
```

| 层 | 作用 | 优先级 |
|---|---|---|
| `colors` | 基础分类色板（按系列顺序循环） | 低于显式 `--palette` |
| `charts[<type>]` | 指定图型的专用色板（如 `line`/`bar`） | 高于 `colors` |
| `roles` | 语义角色的品牌色覆盖（control/treatment/disease/benefit/...） | 作用于数据 roles 映射后的角色色 |

优先级总序：`--palette`（CLI 显式）> `charts[当前图型]` > `colors` > 主题色板；`roles`
仅在 `atlas` 默认主题下与语义角色层配合生效（显式 `--theme` 时角色层本就不启用）。
显式 `--palette` 时**整份文件让位（`roles` 也不生效）**，stderr 打印 `[ignored]` 提示。

## 二、角色覆盖怎么用

数据带 `roles`（系列名→角色）或 `--semantic on` 自动识别后，角色默认取 atlas 角色色；
文件里的 `roles` 把对应角色换成品牌 hex：

```bash
python3 scripts/gen_figure.py -t bar -d data.json -o fig.png \
  --palette-file acme.json --semantic on
```

- 例：`{"roles": {"treatment": "#0a7d5a"}}` → 所有 treatment 系列用品牌绿。
- 未映射的系列仍按 `charts[type]`/`colors` 顺位取色，保证图内层级不乱。
- 品牌角色色同样会经过白底对比/灰度门禁（异常会在 stderr 提示）。

## 三、导出与交接

`--export-palette out.json` 输出当前解析结果与度量：

```json
{"name": "atlas", "colors": ["#2c6194", ...],
 "grayscale_min_delta_l": 5.8,
 "cvd": {"deutan": {"min_delta_e00": 10.7, "pair": [...]}, ...},
 "roles": {"control": "#8a8a8a", ...}}
```

用途：设计/品牌团队交接、CI 中核对品牌色未被主题覆盖、或把度量贴进投稿附录。
导出文件可直接作为 `--palette-file` 的 `colors` 来源二次使用（`roles` 字段同样可回灌）。

## 四、边界

- 品牌色若白底对比 <3:1，细线/文字仍会被 AF93 压暗（面积填充豁免）——品牌规范与可读性冲突时，导出报告里的 `grayscale_min_delta_l`/`cvd` 可作为评审依据。
- `charts` 的键必须是 canonical 图型名（`--list-types`），别名请写 canonical（`horizontal_bar`→`hbar`）。
- 文件不参与缓存：每次运行重新读取，改品牌色无需清缓存。
- 角色品牌色可能与文件色板灰阶接近（实测某品牌绿与赭金 ΔL* 仅 0.6）——灰度投稿前用 `--export-palette` 看 `grayscale_min_delta_l`，必要时加 `--hatch`/marker 形状冗余。
- 导出里的 `cvd.*.min_delta_e76` 与 `min_delta_e00` 取自**同一最差对**，两个度量口径并列展示（门禁用 ΔE00）。
