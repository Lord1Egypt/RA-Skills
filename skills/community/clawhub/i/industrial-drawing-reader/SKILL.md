---
name: industrial-drawing-reader
slug: industrial-drawing-reader
displayName: 工业图纸识图 · 管道仪表图 · 工艺流程图
version: 0.1.6
summary: 本机工业图纸识图：管道仪表图（P&ID）符号、工艺流程图管线拓扑、位号与介质提取，输出带置信度 JSON，不联网、不上传图纸。需人工复核，欢迎分享实操效果。
author: lis
license: CC-BY-NC-SA-4.0
description: "本机工业图纸识图：管道仪表图（P&ID）符号、工艺流程图管线拓扑、位号与介质提取，输出带置信度 JSON，不联网、不上传图纸。需人工复核，欢迎分享实操效果。触发词：P&ID、管道仪表图、工艺流程图、工业图纸识图、阀门、仪表、位号提取、管线拓扑。"
---

# industrial-drawing-reader（工业 P&ID 规则识图）

本技能只做**工业图纸识读与证据提取**，输出结构化 JSON，每条带 `confidence` 和 `review_required`。不做算量、不做造价、不做设计校验、不调用云端 OCR/LLM/视觉 API。

## 前置依赖

三个技能默认按**同级目录**解析；装到别处用环境变量指定，不要改脚本。

- `cad-file-reader` >= 0.54.4（DWG/DXF 唯一识图底座，**必需**）：`CAD_SKILL_DIR` 可覆盖
- `lis-skill-bus` >= 0.1.14（正式路由，拉到 `cad-contract/v1` 才需要）
- `image-ocr`（PDF/扫描图本机 OCR，可选）：`OCR_BIN` 可覆盖
- 本机 Python 运行时（ezdxf 复用 `cad-file-reader/vendor`；不装 torch/opencv/networkx）

依赖缺失时入口直接报错并退出码 5，不会抛裸 `FileNotFoundError`。详见 README「安装布局」。

## 正式用法（bus 路由）

```bash
# 技能根目录：默认同级安装；装到别处只改这一行
SKILLS="${CAD_SKILLS_DIR:-$HOME/.codex/skills}"

# cad-file-reader 解一次并发布契约（项目/楼栋/楼层按实际填写）
bash "$SKILLS/cad-file-reader/scripts/cad_scan.sh" 图纸.dxf \
  --with-geom --with-geom-layer --with-insert --format json \
  -o out/scan --detail-json out/detail.json
python3 "$SKILLS/cad-file-reader/scripts/cad_statesync.py" push \
  --detail-json out/detail.json --project 项目 --building 楼栋 --floor 楼层 \
  --source-file 图纸.dxf --specialty industrial

# lis-skill-bus 拉取并交给工业识图；未命中契约退出码 3，不重复解图
bash "$SKILLS/lis-skill-bus/integration/industrial_bus_run.sh" \
  --project 项目 --building 楼栋 --floor 楼层 --drawing 图纸.dxf -o out/pid
```

`industrial_bus_run.sh` 会校验 bus 契约来源与 `--drawing` 是同一文件。输出 JSON 的
`bus.mode=lis-skill-bus` 和 `bus.detail_geometry` 可用于核对契约证据量。

## 兼容/调试用法

```bash
# 直连模式只用于开发、回归和显式单图调试；正式项目优先走 bus。
scripts/run_pid.sh 图纸.dxf -o 输出目录
scripts/run_pid.sh 图纸.dwg -o 输出目录
scripts/run_pid.sh 图纸.pdf -o 输出目录

# 只消费 cad_scan detail JSON，不重新读图（调试契约时使用）
scripts/run_pid.sh 图纸.dxf --from-cad-detail out/detail.json -o 输出目录

# 图纸类型：只实现 P&ID；传 machining 会显式拒绝并退出 6（不产空结果）
scripts/run_pid.sh 图纸.dxf --drawing-type "P&ID" -o 输出目录

# 30 秒样例
scripts/demo.sh

# Schema 校验
scripts/pid_validate.sh schemas/pid-v0.schema.json 输出/industrial-drawing-reader-v0.json

# 自测（tests/ 只在源码仓库；SkillHub 轻量包用 demo.sh 冒烟）
python3 tests/test_pid.py
```

## 退出码

| 码 | 含义 |
|---|---|
| 0 | 成功 |
| 2 | 参数错误（`--bus-entry` 与 `--from-cad-detail` 互斥） |
| 3 | bus 未命中 `cad-contract/v1`，不降级自行解图 |
| 4 | 契约来源文件与输入路径不一致 |
| 5 | 依赖缺失（cad-file-reader / cad_scan.sh / OCR 未找到） |
| 6 | 不支持的图纸类型（`--drawing-type machining` 仅占位，显式拒绝、不产出空结果） |

## Windows 用法

完整包带 `.cmd` 包装，与 `.sh` 一一对应，最后都调到同一个 Python：

```bat
rem 直连单图
scripts\run_pid.cmd 图纸.dxf -o 输出目录
scripts\run_pid.cmd 图纸.dwg -o 输出目录

rem 30 秒样例（缺样例则先自动生成）
scripts\demo.cmd

rem Schema 校验
scripts\pid_validate.cmd schemas\pid-v0.schema.json 输出目录\industrial-drawing-reader-v0.json
```

- `.cmd` 依次探测 `py -3` → `python` → `python3`，都不在 PATH 时报错退出 3，并给安装指引。
- **SkillHub 轻量包不含 `.cmd`**：平台按扩展名拒收批处理文件。Windows 上用
  `py -3 scripts\pid_pipeline.py 图纸.dxf -o 输出目录`；或用 GitHub/本地完整包。
- `cad-file-reader` 的 `vendor/` 是**按平台编译**的（Windows 是 `.pyd`，macOS 是 `.so`）。
  跨平台拷包会报 `DLL load failed`，Windows 上跑一次 `cad-file-reader\scripts\install_vendor.cmd`
  让它在 Windows 上重装一次，本技能会复用同一份 `vendor`（`CAD_SKILL_DIR` 指向的那个）。

## 输入

| 格式 | 处理方式 |
|---|---|
| DWG/DWT | `cad-file-reader convert_dwg.sh` → DXF → ezdxf 实体树 |
| DXF | 直接 ezdxf 实体树（复用 cad-file-reader vendor） |
| PDF | `image-ocr` 本机 OCR → 文字候选 |
| 扫描图片 | `image-ocr` 本机 OCR → 文字候选 |

## 路由与边界

- 正式链路是 `cad-file-reader → cad-contract/v1 → lis-skill-bus → industrial-drawing-reader`。
- bus 模式不重新打开 DWG/DXF；只把 `text_records`、`geometry_segments`、
  `geometry_layers`、`geometry_entities`、`block_geometry` 转成本技能内部实体。
- 契约缺几何时按现有证据输出，并在 `bus.detail_geometry` 与 `review_required`
  中如实标记；不得把空结果说成“确认无符号/无管线”。
- 符号规则当前是 MVP：规则命中不代表生产可用，所有低置信候选须人工复核。

## 符号检测规则（首版）

| 方法 | 信号 | 置信度 |
|---|---|---|
| 块名匹配 | INSERT 块名含 gate/globe/ball/check/pump/tank/instrument 等 | 0.80–0.95 |
| 图层匹配 | 图层名含 VALVE/PUMP/INST/EQUIPMENT 等 | 0.70 |
| 几何指纹 | 小圆→仪表、菱形→仪表、大矩形→设备、交叉线→阀 | 0.55–0.65 |
| 邻近文字 | V-xxx 靠近阀符号、P-xxx 靠近泵符号等 | 绑定加分 |

## 拓扑重建

- 管线端点容差匹配（中位段长 × 2%）
- 图层路由：PIPE 层 → pipe，SIGNAL 层 → signal
- 符号连接：BFS 最短路径，路径越长置信度越低
- 介质绑定：CHW/STEAM/N2 等前缀文字 → medium
- 置信度 < 0.60 进 `review_required`

## 输出 JSON（industrial-drawing-reader/v0）

结构见 `schemas/pid-v0.schema.json`。关键字段：

- `symbols[]`: id/type/subtype/bbox/text/confidence/confidence_tier/evidence
- `texts[]`: id/text/bbox/confidence/linked_symbol_id/role
- `connections[]`: id/from/to/line_type/medium/confidence/evidence_points
- `metadata`: title_block/revision/scale/tags/tag_conflicts/pipe_segments/bom/meta_version/export_files
- `review_required[]`: item/reason/confidence
- `summary`: symbol_count/connection_count/review_count/text_count/confirmed_symbols/inferred_symbols（+管段/冲突/导出统计）

### 阶段 6 元数据与导出

- `scripts/pid_meta.py`：标题栏正则（图号/图名/版本/比例/日期/设计/校对/审核/材料）、
  位号（tag）冲突核查（同一位号出现多次）、管道号三段式（介质-线号-管径-规格）解析、
  轻量 BOM 候选。全部为保守候选，标注 `confidence`，未保证值的需人工核对。
- `scripts/export_graph.py`：把 v0 JSON 可选导出为 `pid-graph.graphml` 和/或
  `pid-graph.sqlite`（不改主 JSON 结构）。调用示例：
  ```bash
  python3 scripts/pid_pipeline.py 图纸.dxf -o out --export-graphml --export-sqlite
  python3 scripts/export_graph.py out/industrial-drawing-reader-v0.json -o out --format graphml --format sqlite
  ```

## 边界

- 不输出工程量、造价、清单量
- 不做设计合规审查
- 不调用云端模型，不上传图纸
- 不承诺 100% 精度，低置信一律复核
- 真实项目图纸不进仓库/测试集
- `machining` 只是 `schemas/pid-v0.schema.json` 里的契约枚举占位，本技能无机加工图规则：
  传 `--drawing-type machining` 会**显式拒绝并退出 6**，不产出空 JSON（空 `symbols` 会被下游误读成「确认无符号」）。
  枚举保留是为了不破坏已有下游的类型校验。
- 扫描 PDF/图片当前只可靠提取 OCR 文本；没有矢量几何时，符号/拓扑结果会标记为 `extraction_mode=ocr_text_only` 并输出 `incomplete_geometry` 复核项，不能当成“确认无符号”
