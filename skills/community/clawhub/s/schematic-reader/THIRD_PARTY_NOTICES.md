# 第三方组件与素材声明

> **本声明随发布包分发；`testdata/` 与 `vendor/` 两个开发副本目录不随包分发。**
>
> 为什么要单独写这一份：本技能在开发副本里使用过第三方工程文件与上游源码，
> 其中部分**许可未明示**（默认保留所有权利）。打包时必须排除，声明必须留档，
> 否则一旦误带就是许可风险，且事后无法追溯当时判断依据。

## 一、随包分发的内容

发布包只含以下内容，**不含任何第三方工程文件或上游源码**：

| 类别 | 内容 | 许可 |
|---|---|---|
| 本技能自有代码 | `scripts/*.py`、`SKILL.md`、`README_安装说明.md`、`references/*` | MIT（见包根 `LICENSE`） |
| 依赖声明 | `requirements.txt`（仅列包名与版本约束，不附带代码） | — |

打包口径见 `.releaseignore`：`testdata/` 与 `vendor/` 两目录整目录排除。

## 二、开发副本中的第三方素材（不随包分发，仅存档追溯）

### 可再分发（许可明确，若将来需随包分发须保留署名）

| 素材 | 权利人 | 许可 |
|---|---|---|
| `testdata/cadence_dat/`（BeagleBone Black PST 三件套） | BeagleBoard.org | CC BY-SA 4.0 |
| `testdata/eagle_sample/Pi_Wedge.sch` | SparkFun | CC BY-SA 4.0（硬件） |
| `testdata/kicad_cm5/CM5_MINIMA_3.*` | Pierluigi Colangeli | CERN-OHL-S-2.0（强互惠：修改后分发须同许可开源） |

### 不可随包分发（许可未明示，默认保留所有权利）

| 素材 | 来源 | 许可状态 |
|---|---|---|
| `testdata/pca10056.netlist.json`、`pca10056/`、`PCA10056_schematic.pdf` | Nordic Semiconductor nRF52840 DK（PCA10056）官方参考设计 | 未明示。Nordic 的 5-clause BSD 只约束 SDK/示例**软件**，不适用于硬件参考设计 |
| `testdata/eprj3-format/` | `easyeda/easyeda-eprj3-format`（HEAD `3adee06`） | 仓库 license 为 None，即未授予许可 |
| `vendor/easyeda-pro-analyzer/` | `easyeda-pro-analyzer`（MIT） | MIT，可再分发但本技能不随包附带，仅本地起 MCP 时使用 |

## 三、复核方式

```bash
# 1) 确认发布包不含开发副本目录（应无输出）
python -c "import sys;sys.path.insert(0,'work/lab/scripts');import release_rules as R;print([r for a,r in R.iter_release_files('.') if r.startswith(('testdata/','vendor/'))])"

# 2) 确认打包体积在技能上限内（< 3MB）
python work/lab/scripts/check_release_gate.py --only R1
```

素材许可如有变更，改本文件并在 `CHANGELOG.md` 记一行，不要只改 README。
