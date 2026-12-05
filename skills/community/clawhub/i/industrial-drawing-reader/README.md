# industrial-drawing-reader

本机工业图纸识读技能（P&ID MVP），输出带证据和置信度的结构化 JSON。

> **人工复核提醒**：当前是规则 MVP，不是生产可用。输出为候选结果；低置信项与空几何不得当作“确认无”。欢迎在 GitHub / SkillHub 分享图纸类型、报错与实操效果，用于规则泛化。

## 安装布局（先看这一段）

本技能不是独立可跑的：它把 `cad-file-reader` 当唯一识图底座，正式链路还要 `lis-skill-bus`。
三个技能默认按**同级目录**解析，即：

```
<skills 根目录>/
├── industrial-drawing-reader/     ← 本技能
├── cad-file-reader/               ← 必需，DXF/DWG 解析
└── lis-skill-bus/                 ← 可选，bus 正式路由
```

装到别处时用环境变量指定，不要改脚本：

| 变量 | 作用 | 缺省值 |
|---|---|---|
| `CAD_SKILL_DIR` | 指向 `cad-file-reader` 目录 | `<技能上一级>/cad-file-reader` |
| `CAD_SKILLS_DIR` | 指向技能根目录 | 本技能所在目录的上一级 |
| `OCR_BIN` | `ocr_image` 可执行文件 | `PATH` 中查找，或 `<CODEX_HOME>/bin/ocr_image` |
| `CODEX_RUNTIME_PY` | 指定 Python 解释器 | 有 Codex 运行时则用其 python3，否则用系统 `python3` |

依赖缺失时入口会直接报错并以退出码 5 结束，不会抛裸的 `FileNotFoundError`。

## 快速开始

```bash
SKILL_DIR="/path/to/skills/industrial-drawing-reader"

# 1) 冒烟：自动生成合成样例 → 跑链路 → 校验 schema
bash "$SKILL_DIR/scripts/demo.sh"

# 2) 正式链路（需要 lis-skill-bus）
bash "$SKILL_DIR/../lis-skill-bus/integration/industrial_bus_run.sh" \
  --project 项目 --building 楼栋 --floor 楼层 \
  --drawing /path/to/drawing.dxf -o ./my_output

# 3) 直连模式：仅开发/回归调试
bash "$SKILL_DIR/scripts/run_pid.sh" /path/to/drawing.dxf -o ./my_output
bash "$SKILL_DIR/scripts/run_pid.sh" /path/to/drawing.dxf \
  --from-cad-detail detail.json -o ./my_output
```

输出 JSON：`<out>/industrial-drawing-reader-v0.json`。可选 `--export-graphml` / `--export-sqlite`
导出到 `--export-dir`（缺省同 `<out>`）。

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功 |
| 2 | 参数错误（如 `--bus-entry` 与 `--from-cad-detail` 同时给） |
| 3 | bus 未命中 `cad-contract/v1`，不降级自行解图 |
| 4 | 契约来源文件与输入路径不一致 |
| 5 | 依赖缺失（cad-file-reader / image-ocr / cad_scan.sh 未找到） |
| 6 | 不支持的图纸类型（`machining` 仅为契约枚举占位，显式拒绝、不产空结果） |

## Windows

完整包（GitHub / 本地）带 `.cmd` 包装，与 `.sh` 一一对应：

```bat
scripts\demo.cmd
scripts\run_pid.cmd 图纸.dxf -o 输出目录
scripts\pid_validate.cmd schemas\pid-v0.schema.json 输出目录\industrial-drawing-reader-v0.json
```

`.cmd` 依次探测 `py -3` → `python` → `python3`，都找不到时报错退出 3。

**SkillHub 轻量包不含 `.cmd`**（平台按扩展名拒收批处理文件），Windows 上改用
`py -3 scripts\pid_pipeline.py 图纸.dxf -o 输出目录`。

`cad-file-reader/vendor` 是按平台编译的原生扩展：从 macOS 拷到 Windows 会报
`DLL load failed`，需在 Windows 上跑一次 `cad-file-reader\scripts\install_vendor.cmd` 重装，
本技能复用同一份 `vendor`（由 `CAD_SKILL_DIR` 决定）。

## 依赖

- `cad-file-reader` >= 0.54.4（唯一识图底座，版本以 `manifest.json` 为准）
- `lis-skill-bus` >= 0.1.14（正式路由，可选）
- `image-ocr`（PDF/扫描图取文字，可选）
- 本机 Python 运行时；ezdxf 复用 `cad-file-reader/vendor`，不额外装 torch/opencv/networkx

## 边界

见 SKILL.md。

## 路由验证（2026-12-02）

- 样例 `examples/sample_pid.dxf`（`demo.sh` 可自动生成）：cad_scan 得到 18 段几何 / 11 条块记录；
  bus push → bus pull → P&ID 消费 → `pid-v0` schema PASS。
- 输出 `symbol_count=6`、`connection_count=11`、`review_count=4`。该样例仅验证链路，
  不代表真实项目精度。
- 合成契约（1 条管线 + 2 块符号）：`--from-cad-detail` 可生成 1 条连接，schema PASS。

> 自测脚本 `tests/test_pid.py` 只随源码仓库分发，不在 SkillHub 轻量包内；
> 轻量包请用 `scripts/demo.sh` 做冒烟。

## 规格/公称直径规范化（s09 已回写）

- `scripts/pid_meta.py` 支持 `De110/外径110`、`中103/公称直径150/管径80`、分数英寸（`1/2"`、`3/4"`）、`N INCHES` 词与常见英寸转公称 DN（`1"=25`、`4"=100`）。
- `De/中` 及非标值按标准档就近近似，属概算辅助值，需设计复核，调用侧应保留 `review_required`。
