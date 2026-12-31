---
name: cad-file-reader
slug: cad-file-reader
displayName: CAD 图纸识图与证据提取
version: 0.76.0
license: CC-BY-NC-SA-4.0
author: lis
i18n: true
locale: zh-CN
locales: [zh-CN, en-US]
description: "CAD/DWG/DXF/PDF识图；只识图不算量。触发词：识图、DWG、P&ID。"
summary: "把 DWG/DXF/DWT/PDF 读成可追溯的图层、文字、块、几何、图框、专业候选和 cad-contract/v1；不算量、不结算。"
---

# cad-file-reader

## 定位与边界

本技能只做图纸数据底座：读取 DXF/DWG/DWT/PDF，输出图层、文字、块、图框、几何、专业识图候选和证据坐标，供算量、碰撞、场布或工业图技能消费。

- 不做设计合规审查、翻样、下料、造价或结算。
- 所有结果 `final_quantity=false`；候选不是最终工程量。
- 图上取不到的值标 `unknown` / `review_required`，不猜、不补、不把推断升成确认。
- 本地默认不联网；公司图纸、施工资料和客户信息不得交给云端模型、在线 OCR 或第三方转换。

## 结构化模型转储（cad-model/v1，0.68.0 新增）

`python3 scripts/run_cad.py cad_model <图.dwg|图.dxf> --out model.json`——给"按块定义/实体坐标"消费的下游（BIM refs/门窗实例等）一次拿全图纸事实：模型空间实体、全部块定义（嵌套块仿射矩阵、ATTRIB）、标注实测值，只输出图上事实，`final_quantity=false`。字段与用法见 `docs/cad-model-dump.md`。

## 快速开始

三个平台统一用 Python 入口；SkillHub 轻量包可不带 `.sh` / `.cmd`。

```bash
python3 scripts/run_cad.py doctor                 # 环境体检，只读
python3 scripts/run_cad.py tch_bootstrap --quiet  # 天正后端自检/执行位自愈
python3 scripts/run_cad.py tch_semantic 图.dwg 输出目录  # 天正图开箱通道
python3 scripts/run_cad.py demo                   # 合成样例，30 秒看结果
python3 scripts/run_cad.py cad_scan 图.dxf --format json -o 扫描结果
python3 scripts/run_cad.py cad_scan 图.dwg --with-mtext --with-geom \
  --with-geom-layer --with-block-expand --detail-json 详情.json -o 扫描结果
# 完整块展开（下游几何消费方用）：按出现逐次展开嵌套块 + CIRCLE/ARC 折线 + 块内世界坐标文字
python3 scripts/cad_scan.py 图.dxf --with-mtext --with-block-expand --block-expand-full \
  --detail-json 详情.json -o 扫描结果 --format json
# 结构化模型转储：见下方专节
python3 scripts/run_cad.py cad_model 图.dwg --out model.json
python3 scripts/run_cad.py cad_measure 详情.json --out-dir 测量候选
python3 scripts/run_cad.py cad_validate 候选.json
```

DWG 直读失败时先预检、再按需转换；不要覆盖原图。完整安装、平台启动器和依赖排障见 `docs/windows-quickstart.md` 与 `references/on-demand.md`。

**大图转换内存安全**：`convert_dwg.py` 挂独立进程内存看门狗（`--cap-mb` 默认 4096MB）。>8MB 旧版 DWG 未带低内存参数会被拒绝（`needs-low-memory`），正确用法：`convert_dwg.py 大图.dwg --allow-big --no-colors --modelspace-only --types "LINE LWPOLYLINE ARC CIRCLE TEXT MTEXT" --out 目标.dxf`；全量颜色加 `--force-full`，超限看门狗会 SIGKILL。切勿对大图省略参数直接全量转换。

## 入口路由

| 任务 | 入口 | 说明 |
|---|---|---|
| 查看整张图概况 | `run_cad.py read_cad 图 --json` | 大图优先 `cad_scan`，不要直接展开全部实体树 |
| 批量分流 | `run_cad.py cad_triage 目录 --out 体检` | 判可直读、天正空壳、显示缓存、坏图 |
| 天正图判定 | `run_cad.py cad_tch 图 --gate` | 先判是否要 T3；完整结论去掉 `--gate` |
| 天正多类对象语义 | `run_cad.py tch_semantic 图.dwg [输出目录]` | 原生后端解析墙/洞口/尺寸标注/柱/文字/房间/标高/坐标/箭头/风管/楼梯/管道等，出 wall/opening/dimension/multi.json；需人工复核 |
| 批量识图台账 | `run_cad.py cad_batch 目录 -o 台账 --recursive` | 单图失败不影响整批 |
| 契约封装/复用 | `run_cad.py cad_statesync wrap/push/pull ...` | 统一 `cad-contract/v1` |
| 几何/专业候选 | `run_cad.py cad_structural_geometry` 等 | 先有 scan/detail，再按专业薄层提取 |
| 构件几何落位 | `run_cad.py cad_member_geometry <blocks.json\|detail.json>` | 墙双线+接头合并/柱轮廓落轴网/梁线对/门窗洞口（未依附留证）/楼梯栏杆成组 + 图幅去重/板兜底(回路+梁网格切分)/弧墙/标高证据；只出候选（confirmed/inferred/review 三档），不算量、不判合规 |
| 坐标/高程/土方证据 | `cad_coords`、`cad_elevation`、`cad_earthwork` | 只盘数据与证据，不算土方量 |
| PDF | `cad_pdf_ocr` / `pdf-inspect` | 渲染链 pdftoppm→pypdfium2→sips 回退（`--renderer` 可指定）；OCR 失败页留复核截图，不上传 |
| 位图/PNG/JPG 图纸 | `run_cad.py cad_raster_draw 图.png --out-dir 目录` | 几何（横/竖/斜线、圆、弧、残墨回收）+行级文字候选（逐字符 chars、噪声过滤、旋转摆平/低置信重读、构件标注归类与语义 category）；坐标=像素，全部 review_required，不参与测量；细节见 `CAPABILITIES.md` |

完整路由 `docs/domain-routing-full.md`，命令全集 `pack-index.md`。

### 天正多类对象语义补充通道（`tch_semantic`）

`cad_tch` 只做判定（是否天正图、是否需要 T3）。判定为天正对象图但桥接器读不到语义时，用 `python3 scripts/run_cad.py tch_semantic 图.dwg 输出目录` 直接解天正对象语义（产出 wall/opening/dimension/multi.json，无需先转 T3）；四后端字段、真图实测数据、输出契约与拒收边界见 `docs/tch-semantic.md` 与 `docs/first-run-tiansheng.md`。

## 最小契约

```json
{
  "source": {"file": "synthetic.dxf", "sha256": "..."},
  "candidates": [
    {"id": "c1", "category": "column", "layer": "COL", "confidence": 0.92,
     "evidence": {"text": "KZ1", "position": [1000, 2000]}}
  ],
  "review_candidates": [
    {"id": "r1", "category": "unknown", "confidence": 0.4,
     "review_reasons": ["missing_unit"], "review_notes": "缺少坐标单位"}
  ],
  "contract": {"source_schema": "cad-file-reader/v0", "final_quantity": false}
}
```

硬规则：

- `confirmed_evidence`：有直接文字、图层、几何、块或标注证据，置信度 ≥0.90。
- `inferred_candidate`：由邻近关系、图层语义或规则推断，置信度 0.50–0.89。
- `review_required`：低置信、缺比例/单位、文字绑定不明、几何冲突或图框外；不进入默认汇总主线。
- `cad-contract/v1` 必须带 `contract_id`、`source.sha256`、`coordinate_unit`、`reader_version` 和 `run_manifest`。
- 下游算量只吃契约，不重新解图；DWG/DXF/DWT 直接传给算量入口应按闸门 `23` 停止。

## 输出

| 文件 | 内容 |
|---|---|
| `scan/<图名>.json` | 文字、图层、块、图框、几何候选与证据 |
| `scan/<图名>_detail.json` | 可继续供数的详情，含 `block_geometry` 等 |
| `contracts/*.contract.json` | `cad-contract/v1`，给算量/碰撞/bus |
| `*.structural.json` 等 | 专业识图包候选，不是工程量 |
| `doctor-report.json/.md` | 依赖、转换器、能力分档 |
| `自检汇总.md` / `_state.json` | 批量失败、跳过与复核原因 |

## 按需读取

- 安装、平台、启动器、FAQ：`references/on-demand.md`
- 模型转储字段：`docs/cad-model-dump.md`；天正语义详情：`docs/tch-semantic.md`
- 下游字段与交接：`docs/downstream-supply.md`
- 契约底座：`docs/base-contract.md`
- 批量台账：`docs/batch-workbook.md`
- PDF（含矢量文字证据定位卡 `cad_evidence_card`）：`docs/pdf-pipeline.md`
- 转换与规范辅助（含参数级合规核对 `cad_compliance_check`）：`docs/conversion-and-normative.md`
- bus 联动：`docs/bus-integration.md`
- qto-project/v1：`docs/qto-linkage.md`
- 能力边界：`CAPABILITIES.md`
- 发布/真图回归：`docs/regression-scrub-checklist.md`

## 授权

CC-BY-NC-SA-4.0，仅限非商业用途。商业使用须另行取得作者书面授权；条款见 `LICENSE.md`。
