# 契约与链路

本技能是**执行器**，不是识图器。所有块证据来自 `cad-file-reader`，本技能只搬运和执行。

## 链路

```
图.dwg ──[cad-file-reader/convert_dwg]──> 图.dxf（副本，可选）
   │
   └──[cad-file-reader/cad_scan --with-block-expand]──> 详情.json（block_geometry）
                                                          │
                        [cad_block_explode ingest] ───────┤ 搬运字段，生成契约
                                                          │
                        [lis-skill-bus push] ─────────────┤ 按源图 sha256 入库
                                                          │
                        [cad_block_explode explode] ──────┘ 校验指纹 → 炸开 → 副本 + 台账
```

为什么 DWG 必须先转 DXF：本技能不 `import ezdwg`、不解析 DWG（识图红线）。
底座转出的 DXF 副本才是这次编辑的载体，并且要对副本重新识图取契约——
副本与源 DWG 是两个文件，指纹不通用。

## 契约结构（cad-explode-contract/v1）

```json
{
  "schema": "cad-explode-contract/v1",
  "provenance": "reader",
  "contract_id": "cadex:912fea3cd3",
  "reader": {
    "skill": "cad-file-reader",
    "version": "0.47.0",
    "published_version": "0.41.3",
    "artifact": "/path/详情.json",
    "artifact_sha256": "…",
    "block_geometry_entries": 1
  },
  "source": {
    "file": "/path/图.dxf",
    "sha256": "…",
    "sha256_source": "local_hash"
  },
  "units": {"drawing_unit": "mm", "drawing_mm_per_unit": 1.0},
  "blocks": {
    "门窗编号": {
      "base_point": [0.0, 0.0],
      "refs": [
        {"handle": 156, "at": [0.0, 0.0], "layer": "0", "rotation_deg": 0.0,
         "scale": [1.0, 1.0, 1.0], "parent": null, "kind": "dxf_top_insert"}
      ]
    }
  },
  "nested_blocks": {"B": [{"handle": 154, "parent": "A", "kind": "dxf_nested_insert"}]},
  "boundary": "只搬运 cad-file-reader 的块证据…final_quantity=false。"
}
```

字段来源一一对应底座的 `block_geometry[].blocks[]`：

| 契约字段 | 底座来源 | 说明 |
|---|---|---|
| `blocks[].base_point` | `source=dxf_block_definition` 的记录 | 块基点 |
| `blocks[].refs[]` | `source=dxf_top_insert` 的记录 | 模型/布局空间里可直接炸的实例 |
| `nested_blocks` | `source=dxf_nested_insert` 的记录 | 只作为别的块内子块存在，需先炸父块 |
| `refs[].handle` | 底座句柄 | 底座存十进制，DXF 里是十六进制；命令两个都收 |

契约不改变底座任何字段含义，也不新增识图结论。

## 入口闸门与退出码

闸门是 `scripts/entry_gate.py`——从 `lis-skill-bus/lib/entry_gate.py` vendored 的只读副本
（canonical SHA-256 `f5c19c3f58bd4c9a547df01eaf9056639f441edc31d98073973ec2fc34481d00`），
与土建 / 钢结构 / 装饰等算量技能用的是同一份。要改行为，先改 canonical 再同步副本。

| 码 | 触发条件 | 谁报的 |
|---|---|---|
| `0` | 依赖齐全 | `check` / `--check-deps` |
| `20` | 缺 `cad-file-reader`，或 < 0.42.3 | 闸门（缺）+ 技能（版本门槛） |
| `21` | 缺 `lis-skill-bus`，或 < 0.1.11 | 闸门 |
| `22` | 契约无效：schema / `provenance` / `contract_id` / 源图 sha256 / 指纹不符 | `require_contract_origin()` |
| `23` | 直接给 `.dwg` / `.dwt` | `reject_drawing_source()` |

两层门槛是有意分开的：闸门只认 0.41.0（家族统一口径），炸块要 0.42.3
（动态块 `*U` 原名）。`check` 会把 `gate_reader_min` 和 `skill_reader_min` 都打出来，
不会出现"报就绪但炸不动"。

**两处底座并存**：`$HOME/.codex/skills/cad-file-reader`（旧）和
`$HOME/.workbuddy/skills/cad-file-reader`（新）同时存在时，闸门默认先搜 `$HOME/.codex`。
所以入口先按本技能的发现结果填 `CAD_FILE_READER_HOME` / `SKILLBUS_HOME`，
用户显式设过则不覆盖。想强制指定：`CAD_FILE_READER_HOME=/path/to/base ...`。

**为什么不复用 `contract_guard`**：那个闸门强制 `coordinate_unit=mm` 和
`final_quantity=false`，是算量口径。炸块不产出量，坐标单位不影响几何编辑；
套上它只会逼人填一个假单位。来源与追溯这两件真正相关的事，本技能的
`require_contract_origin()` 一样强制。

## 指纹校验

`explode` 前比对 `source.sha256` 与实际文件：

- 一致 → 执行。
- 不一致 → 拒绝，提示重新识图（防止拿 A 图的契约改 B 图）。
- 契约里没有 sha256（生成契约时原图不存在）→ 拒绝，要求对着现有文件重新 `ingest`。

## 总线约定

- `ingest --push` 会写入 `_id = cadex:<project>:<sha256 前 10 位>`；
  bus 的 `find-contract` 只认带 `_id` 的条目，`_last` 会被跳过。
- `explode --project X` 走 `find-contract --source-file` 按指纹取契约；
  命中条目不是本契约 schema 时拒绝。
- 总线只是搬运，不解析图纸；状态默认落 `$HOME/.codex/skills/.skillbus/state.json`，
  可用 `SKILLBUS_STATE_DIR` 指向临时目录做回归。

## 异常处理

| 现象 | 原因 | 处理 |
|---|---|---|
| 退出码 `20` | 缺 `cad-file-reader` 或 < 0.42.3 | 装/升级底座；本技能不自行解图，也不拿旧底座凑合 |
| 退出码 `21` | 缺 `lis-skill-bus` 或 < 0.1.11 | `bash lis-skill-bus/install_skillbus.sh --apply` |
| 退出码 `22` | 契约 schema / `provenance` / `contract_id` / 源图 sha256 不合格，或与当前文件不符 | 回底座重新识图 → `ingest` 生成契约；不接受手拼契约 |
| 退出码 `23` | 直接把 `.dwg` / `.dwt` 当 `--source` | 用 `convert_dwg.sh` 转 DXF 副本，再对副本识图 |
| 提示"没有 block_geometry" | 详情 JSON 不是块识图产物 | 加 `--with-geom --with-block-expand` 重扫 |
| 指纹不一致 | 契约与文件不同源 | 对当前文件重新 `ingest` |
| 句柄在图上找不到 | 图被改过 | 重新识图；本技能不盲炸 |
| 外部参照被跳过 | 块内无几何 | 先在 CAD 里 `xref bind` |
| 写出失败并提示去掉 `--purge-unused` | 块被标注样式/表格等非 INSERT 对象引用 | 去旗标重试 |
| 圆变成椭圆 | 非等比缩放 | 正常几何结果 |
| 图里块很多但契约只列了几个 | 底座 < 0.42.3 不收录动态块 `*U` 匿名实例 | 升级底座后重新识图；或 `--handle` 指定；见下节 |
| `list` 里出现 `*U1 → 门连窗` | 正常：这是动态块，`--block 门连窗` 即可 | 无需处理 |
| 提示"疑似循环嵌套，已强制停止" | 坏图里 A 引 B、B 又引 A，`--depth 0` 永远到底不了 | 触顶在 64 层已自动停住；回 CAD 查块定义 |
| 提示"图纸空间还有 N 个块实例" | 底座只识模型空间 | 用 `--handle` 指定；不影响模型空间的统计 |
| 提示"几何自检没跑成" | 循环引用/ACIS 等让包围盒算不出来 | 本次无法自动核对，需目视比对输出 |
| 提示"N 个实例炸开失败" | ACIS/代理对象炸不成图元 | 输出里这些实例仍是块引用，不是丢图 |

## 动态块（`*U` 匿名实例）

AutoCAD 的动态块实例指向匿名块（`*U12` 这类）。**底座 0.42.3 起收录它们**：
`_dxf_expand_block_geometry` 放行 `*U` 开头的块定义，并从实例的 XDATA
`AcDbBlockRepBTag`（组码 1005）读出原名，写成块记录的 `dynamic_of` 字段。
`*D` 标注块、`*T` 表格块、`*Model_Space`/`*Paper_Space` 布局块仍然跳过。

契约里 `*U1` 的条目因此长这样：

```json
"*U1": {
  "anonymous": true,
  "dynamic_of": "门连窗",
  "refs": [{"handle": 328, "at": [0, 0], "kind": "dxf_top_insert", ...}]
}
```

`list` 会显示成 `*U1 → 门连窗`，并在表尾汇总"动态块可用原名直接炸：门连窗（2 个实例）"。
`--block 门连窗` 会同时选中直接引用该块的实例和它的动态变体——用户眼里它们就是同一个块。

**底座低于 0.42.3**：不收录匿名块，顶层 INSERT 匹配不到就写
`notes: 顶层块引用 *U1（句柄 148）无同名块定义，已跳过` 并丢弃。这类记录随
`ingest` 进入契约的 `reader.block_notes`，`--block` 找不到时会把原话打出来。
此时只有两条路：升级底座后重新识图，或用 `--handle` 指定句柄。

`--handle` 仍然接受契约外的句柄（图纸空间实例、旧底座漏掉的实例），这是**用户显式
指定目标**，不是本技能自己扫图找块。台账里记在 `action.user_handle_targets`，与契约
来源分列。句柄写 `63`、`0x63`、`99` 都行。

## 炸开前后的自检

`explode` 默认做两件核对，写进台账 `result`：

| 字段 | 含义 | 判定 |
|---|---|---|
| `geometry_check` | 炸开前后合并包围盒对比 | 相对偏差 ≤ 1e-3 视为一致；超出则告警"请核对是否丢图" |
| `entities_before` / `after` / `delta` | 实体总数变化 | 与 `--dry-run` 的预估对照，差异大说明有实体未按预期展开 |

`geometry_check` 抓的是**静默丢图**：外部参照、ACIS 实体、代理对象炸不出来时不会报错，
但图形范围会变。大图想省时间可加 `--no-geometry-check`。

包围盒算不出来时（空图、循环引用、不可解析对象），结果为 `ok: null` 并给出原因，
终端会打印"几何自检：无法核对"——**不会静默当成通过**。这种情况建议目视比对输出。

## DWG 输出与回读校验

`explode` 默认同时写 DXF 和 DWG。DWG 由 **ODA File Converter** 转出，
写完立刻转回 DXF 比对，写进台账 `output.dwg`：

| 字段 | 含义 |
|---|---|
| `ok` | 是否交付成功（false 时产物已被删除） |
| `reason` | `no-oda`（没装转换器）/ `verify-failed`（校验没过）/ 其他异常 |
| `version` / `tool_version` | DWG 目标版本、ODA 版本 |
| `sha256` / `bytes` | 产物指纹与体积 |
| `verify` | 回读结果：`entities` 与 `entities_expected`、`layers` 与 `layers_expected`、`missing_layers` |

判定口径：实体数与图层集合必须和 DXF 完全一致，否则删除 DWG、只保留 DXF 并告警。
**没有可用的 ODA 时不拿 libredwg 兜底**——它在真实图上写出的是损坏位流。

DWG 只做格式转换，不改变内容：炸开逻辑仍然只作用在 DXF 上。

## 循环嵌套兜底

`--depth 0` 是"炸到底"，但循环嵌套的坏图永远到底不了：A 的块定义里引 B，B 又引 A，
每轮炸开都产生新的 INSERT，队列永不空。实测这种图 3 秒能跑近 3 万轮。

因此 `--depth 0` 有 64 层硬上限（`MAX_EXPLODE_LEVELS`），触顶时告警"疑似循环嵌套，
已强制停止"，剩余引用原样保留。正常图纸嵌套不过几层，不受影响。
`--dry-run` 的估算也做了环闭合（`_estimate_entities` 的 `path` 参数），不会给出失真数字。

## 干跑与版本

- `--dry-run`：只算不写，输出目标实例数、阵列展开份数、预计净增实体数。
  不创建任何文件，源图不动。执行前先跑这个能避免炸出几万个实体。
- `--dxf-version R12|R2000|R2004|R2007|R2010|R2013|R2018`：控制输出 DXF 版本，默认继承源图。
  下游 CAD 版本低、打不开新版 DXF 时用它降级（`R2018`/`AC1032` 两种写法都收）。

## 排障顺序

1. `cad_block_explode.sh check` 看三件依赖。
2. `list --contract` 看目标块是否有**顶层引用**（只出现在 `nested_blocks` 里的炸不了，要先炸父块）。
3. 确认 `--source` 是契约识的那张图（看 `list` 打印的"源图"）。
4. 目标是动态块或提示"不在契约覆盖内" → 用 `--handle`。
5. 仍失败再看台账 `result.failed_detail` 里的块名、句柄与异常类名。

