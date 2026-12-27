---
name: cad-file-reader
slug: cad-file-reader
displayName: CAD 图纸识图与证据提取
version: 0.68.0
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

`python3 scripts/run_cad.py cad_model <图.dwg|图.dxf> --out model.json`

给需要"按块定义/实体坐标"消费的下游（BIM 建模的 refs/门窗实例等）一次拿全图纸事实，避免下游各自 `import ezdxf`：

- `modelspace`：模型空间 TEXT / MTEXT / INSERT / DIMENSION / LINE / LWPOLYLINE；
- `blocks`：全部非匿名块定义 + 从模型空间可达的 `*U` 动态块/匿名块，含 `base_point` 与实体；
  块内 INSERT 带局部仿射矩阵 `matrix:[a,b,c,d,e,f]`（x'=a·x+b·y+e, y'=c·x+d·y+f）与 `attribs:[{tag,text,layer,x,y}]`；
- `DIMENSION`：`p2`/`p3`（defpoint2/3）+ `measurement`（ezdxf 实测）+ 非 `<>` 的覆盖文字；
- 文字统一走 `cad_scan.normalize`（`\M+5XXXX` GBK MBCS 与 `\U+XXXX` 解码，MTEXT 取 plain_text）；
- `.dwg` 先用 `read_cad.convert_dwg_to_dxf(prefer_oda=True)` 转 DXF（临时目录用完即删）；
- 只输出图上事实（drawn），不做语义/构件/算量判定，`final_quantity=false`。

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
# 结构化模型转储（cad-model/v1，0.68.0 新增）：文本/块引用+ATTRIB/标注几何/线/全部块定义
python3 scripts/run_cad.py cad_model 图.dwg --out model.json
python3 scripts/run_cad.py cad_measure 详情.json --out-dir 测量候选
python3 scripts/run_cad.py cad_validate 候选.json
```

DWG 直读失败时先预检、再按需转换；不要覆盖原图。完整安装、平台启动器和依赖排障见 `docs/windows-quickstart.md` 与 `references/on-demand.md`。

**大图转换内存安全**：`convert_dwg.py` 已挂独立进程内存看门狗（`--cap-mb`，默认 4096MB，不受 GIL 卡死影响）。>8MB 的旧版 DWG 若未带低内存参数会被前置闸门拒绝（`needs-low-memory`），正确用法：`convert_dwg.py 大图.dwg --allow-big --no-colors --modelspace-only --types "LINE LWPOLYLINE ARC CIRCLE TEXT MTEXT" --out 目标.dxf`。确需全量颜色解析加 `--force-full`，仍受内存闸约束，超限时看门狗会 SIGKILL 本进程。切勿对大图省略这些参数直接全量转换。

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
| 坐标/高程/土方证据 | `cad_coords`、`cad_elevation`、`cad_earthwork` | 只盘数据与证据，不算土方量 |
| PDF | `cad_pdf_ocr` / `pdf-inspect` | OCR 失败页留复核截图，不上传 |

完整路由看 `docs/domain-routing-full.md`，命令全集看 `pack-index.md`。

### 天正多类对象语义补充通道（`tch_semantic`）

`cad_tch` 只做判定（是否天正图、是否需要 T3）。当判定为天正对象图但桥接器读不到语义时，可用本补充通道直接解天正对象语义，无需先转 T3：

```bash
python3 scripts/run_cad.py tch_semantic 图.dwg 输出目录
# 产出 wall.json / opening.json / dimension.json / multi.json（对应 *-semantic-v1 契约）
```

- 输出字段含 `schema`/`parsed_by`/`semantic_coverage`/`review_required`/`reason_codes`/`items`/`failures`；`items` 默认只写前 200 条样本，全量计数看 stdout 的 `TOTAL/DECODED/FAILED`。另出 `review_summary.json`（分层/置信度）；`tch_review_pack`、`tch_overlay`、`tch_golden` 分别做拒收审计、复核覆盖层与回归校验。
- SkillHub 开箱：macOS 后端随包，首次运行自动校验执行位；公共 Python 依赖缺失时自动补齐。下载到图即可跑，详见 `docs/first-run-tiansheng.md`。
- 四个后端：墙（起终点/左右宽/厚度/**高度**/长度/角度/材质/洞口数）、洞口（位置/宽/高/厚/类型/门型号，含组合门窗子件）、尺寸标注（位置/方向/偏移/各段长度/弧半径/替代文字/比例）、多类对象 `multi`（柱/文字/多行文字/房间/标高/坐标/箭头/矩形/老虎窗/风管/楼梯/管道/幕墙，按 `by_type` 分类型统计，字段为各解码器真实回填值）。真图实测（2026-12-14）：A8 墙 100%/洞口 96.59%/尺寸 99.52%/多类 100%；A4 墙 99.94%/洞口 99.96%/尺寸 99.37%/多类 99.94%；车库 t8 墙 98.76%/洞口 100%/尺寸 98.85%/多类 99.88%；单图约 1–2 秒。文字对齐码/坐标朝向位/楼梯剖切显示位、墙 flags 高位显示位等纯显示属性已按「保留原值、不拒收几何」处理；房间明文 T20 布局（首字节5，520bit 步长轮廓）、组合门窗子件头变体（37/39 位）、墙头 raw=512/516 变体已兼容。
- **边界**：`review_required=true` 表示结果需人工复核（尚未与天正原生 T3 导出逐项真值对照）；零长度退化墙、点数不足 3 的退化房间、带形洞口仍按「宁缺毋错」拒收并给出 `reason_codes`；加密图、显示缓存为空的天正空壳图仍不支持；仅提供本机 macOS x86_64/arm64 后端，其他平台会明确失败而非静默出错。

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
