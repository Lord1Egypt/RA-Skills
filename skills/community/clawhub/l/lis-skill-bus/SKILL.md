---
name: lis-skill-bus
slug: lis-skill-bus
displayName: 本地 Skill 联动总线
summary: 本地契约总线：项目/楼栋/楼层溯源、同图只解析一次、契约推送与状态复用。
description: "Skill 总线复用 cad-contract/v1；不重复解图。触发词：技能总线、联动。"
version: 0.1.15
license: MIT
---

# lis-skill-bus（本地 MCP server 安装器）

## 识图契约红线（硬规则，禁止绕行）
- 算量技能**不得单独识别 DWG/DXF/PDF**：识图必须由 `cad-file-reader` 完成一次，产出统一契约后各算量技能共享复用（同一张图只解析一次）。
- **禁止算量技能自行 `import ezdwg/read_cad`、自带或重新下载 cad-file-reader 来解图**；底座缺失时如实标 `unavailable`，不得降级成“自己解图”。
- 用户要算量 = 必须先走 `cad-file-reader → 契约 → 算量`；计算入口默认拒绝直接 DWG，开发/回归调试才能用显式 `CAD_ALLOW_DIRECT=1` 逃生。
- `lis-skill-bus` 是连接 cad-file-reader 契约与各算量技能的唯一定接线；算量结果必须带契约来源（图号/坐标证据）。
- 底座口径：最低 **cad-file-reader 0.65.0**（天正内部构建标识 `wb-tch-semantic`），当前已对接 0.68.0；`scan` 需 ≥0.67.1、`model-dump` 需 ≥0.68.0。bus 负责发现、校验和调用，不接受算量技能自带的旧版识图实现。
- 天正图统一链：`bus → cad-file-reader 0.65.0+ → tch_bootstrap → tch_semantic → review_summary → cad-contract/v1 → 算量技能`。下游只消费 JSON/契约，不直接读 DWG/DXF。

## CAD 统一执行入口（0.1.13 新增）

```bash
python3 scripts/cad_reader_route.py check
python3 scripts/cad_reader_route.py run-tch --dwg 图.dwg --out 输出目录 [--cache-dir 缓存目录]
```

- `check` 定位本机 cad-file-reader，读取 manifest 版本；低于 0.65.0 明确失败。
- `run-tch` 先执行 `tch_bootstrap`，再调用 `run_cad.py tch_semantic`；失败即停，不降级为算量技能自解图。
- 输出四通道 JSON + `review_summary.json`；复核/审计用 cad-file-reader 的 `tch_review_pack`、`tch_overlay`、`tch_golden`。

### 结构化模型转储与通用扫描（0.1.15 新增）

```bash
python3 scripts/cad_reader_route.py scan -- <cad_scan 参数...>        # 透传 cad_scan（需 cad-file-reader >= 0.67.1）
python3 scripts/cad_reader_route.py model-dump --input 图.dwg --out model.json   # cad-model/v1（需 >= 0.68.0）
```

- `scan`：块展开 / 文字 / 几何等 `cad_scan` 参数原样透传给 cad-file-reader；`bim-generator` 的 `expand_blocks` 经此调用。
- `model-dump`：单图结构化模型（文本/块引用+ATTRIB/标注几何/LINE/全部块定义）→ `cad-model/v1`；供 BIM 预处理（门窗实例、做法/窗台/互校依据）消费，下游无需自引 ezdxf。
- 两个命令都先 `locate()` 校验 cad-file-reader 最低版本，不满足直接退出 3；不降级为下游自解图。


## 这是什么
`lis-skill-bus` 不是业务技能，不解析图纸、不算量。它是一个本地安装壳/总线：

- 安装到 `$HOME/.codex/mcp_servers/lis-skill-bus` 并注册 MCP（`mcp__lis_skill_bus__*`）；
- 供 cad-file-reader、5 个算量技能与 industrial-drawing-reader 共享项目状态与识图契约（状态默认存 `$HOME/.codex/skills/.skillbus/state.json`）；
- 纯 Python stdlib、不联网、跨平台（macOS / Linux / Windows）。

## 前置依赖

- **为什么强依赖**：正式识图链路固定为 `cad-file-reader -> cad-contract/v1 -> lis-skill-bus -> 算量技能`。`cad-file-reader` 负责唯一一次解图与证据契约，bus 只连接和复用契约，本身不解析图纸。缺 bus 时算量技能不得自行解图，只能消费已经由正式链路生成并留存的契约，或先安装 bus 后重跑正式链路。
- 至少一个 CAD 消费技能：**cad-file-reader + 至少一个**（土建 `tujian-suanliang`、安装 `anzhuang-suanliang`、装饰 `zhuangshi-suanliang`、园林 `yuanlin-suanliang`、钢结构 `gangjiegou-suanliang`，或工业 P&ID `industrial-drawing-reader`）；
- Python 3（本机已有 Codex 运行环境即足够）。

## 安装（一行命令）
```bash
bash install_skillbus.sh --apply
```
只想复制文件、不注册 MCP 时可用 `SKIP_MCP_REG=1 bash install_skillbus.sh --apply`；
Windows（GitHub 完整包）：`install_skillbus.cmd --apply`；SkillHub 版若被剔除 `.cmd`，用 `python install_py.py --apply`（功能等价）。

卸载只摘除 MCP 注册，保留已装文件：
```bash
bash install_skillbus.sh --uninstall
```

## 装上的好处
- **同一张图只解析一次**：cad-file-reader 解析完写契约，土建/安装/装饰/园林/钢结构/工业 P&ID 开工时直接复用，不重复读图；
- **7 技能共享**：共享项目 key / 楼层 / 契约，断点接续；
- **完全本地**：不联网、不上云，公司数据只落本机；
- **一行安装**：`bash install_skillbus.sh --apply`；
- **正式识图必须安装**：bus 是 `cad-file-reader` 与算量技能之间的唯一契约桥；缺 bus 时停止正式识图链路并提示安装，不提供第二套识图路径。

## 用法
- MCP 客户端注册样例见 `mcp-config.example.json`（Claude Desktop / Cursor / 其他 stdio 客户端）；
- CLI 直接可用：`python3 skillbus.py list-skills`、`python3 skillbus_client.py pull --project <项目>`；
- 端到端链路演示：`bash example_pilot/pilot_demo.sh`（会写本机状态，建议先设 `SKILLBUS_STATE_DIR` 到临时目录）。

## 红线
- 状态与契约仅本机；不透传公司数据、不上云、不进 Git 远端；
- 本技能只做安装引导，不改动 cad-file-reader、5 个算量技能和 industrial-drawing-reader 的算法与 canonical；
- 升级/删除前先备份。

## 工业图纸路由（v0.1.14）

正式链路固定为：

```bash
cad-file-reader/scripts/cad_scan.sh 图纸 --detail-json detail.json
cad-file-reader/scripts/cad_statesync.py push --detail-json detail.json --project 项目 ...
lis-skill-bus/integration/industrial_bus_run.sh --project 项目 --drawing 图纸
```

`industrial-drawing-reader` 只消费 bus 中的 `cad-contract/v1` 详情；未命中时 `industrial_bus_run.sh` 退出码 3，不降级自行解图。
