# 下游取数契约（cad-file-reader → 各专项 skill）

> 本文件是**接口文档**，不是每次识图都要读的判据。什么时候读：
> ① 新建或修改一条下游链路 ② 下游报"字段缺失/字段名不对" ③ 回答"这个字段是什么含义"
> ④ 要给某个下游确认"它需要的图纸数据到底能不能拿到"。
>
> 主文件 `SKILL.md` 只留目录，不重复这里的字段细节。

## 一、按下游给命令

| 下游 | 命令 | 关键产物 |
|---|---|---|
| **炸块**（`cad-block-explode`） | `cad_scan.sh 图.dxf --with-geom --with-block-expand --detail-json d.json -o 扫描` | `block_geometry[].blocks[]` 与 `block_geometry[].segments[]` |
| **算量**（土建/装饰/安装/钢结构/市政/园林） | `cad_scan.sh 图 --with-geom --with-geom-layer --with-z --with-points --with-insert` | 图层名与实体图层归属、几何候选、Z、块引用；坐标/断面再叠 `cad_coords` / `cad_earthwork` |
| **绘制平面布置图** | `cad_site_geometry.sh` + `cad_coords.sh` + `cad_survey.sh` | 红线/道路/挡墙/土方候选、建筑轮廓、坐标表、坐标系与比例尺、朝向 |
| **工期计划** | `cad_floor_table.sh` + `cad_construction_joint.sh` + `cad_sheet_frame.sh` | **楼层表**（层号/结构标高/建筑标高/层高）、施工段划分依据（后浇带/伸缩缝/沉降缝/施工缝的位置与条数）、图纸目录与图号、图框、构件类型分布 |
| **施工段/工期（楼层依据）** | `cad_construction_joint.sh <detail.json>`（不给 `--elevation` 时会自动从本图层高表取楼层） | 层数与层高、逐层标高；配合施工段依据算「一层一段」的段数 |

## 二、炸块所需的字段（最容易被问的一组）

`block_geometry` 是一个 **list**，每个源文件一条，含：

| 键 | 内容 |
|---|---|
| `source_path` | 该条对应哪张图（多图时下游靠它区分） |
| `segments[]` | 几何段，已递归变换到世界坐标，每段带 `source_block` |
| `blocks[]` | 块定义与块引用混排，靠 `source` 区分 |
| `units` | 图纸单位（`$INSUNITS`） |
| `notes[]` | 展开过程提示（未解出、截断等） |
| `truncated` | 是否因 20 万段上限被截断 |

`blocks[]` 每条记录的字段：

```
block_name / name   块名（*U121 这类是动态块匿名定义）
source              见下方「三态」，下游必须按它分类
insert              插入点 [x, y]
rotation_deg        旋转角（度）
scale               缩放 [sx, sy, sz]
layer               引用所在图层
parent              嵌套时的父块名
handle              句柄（底座十进制）
anonymous           是否匿名块（*U 开头）
dynamic_of          动态块原名（仅 DXF 产物可得）
base_point          块基点（仅块定义记录有）
```

## 三、字段口径（供数时必须一并交代）

### 1. `source` 三态决定下游怎么分类

| 取值 | 含义 | 下游怎么用 |
|---|---|---|
| `dxf_block_definition` / `dwg_block_definition` | 块**定义**，没有插入点 | 只取 `base_point`，不要当实例 |
| `dxf_top_insert` / `dwg_top_insert` | 模型空间**顶层引用**，可直接操作 | 这才是"图上有几个这个块" |
| `dxf_nested_insert` / `dwg_nested_insert` | **嵌套**引用 | 需先炸父块，不能单独操作 |

混用会把上千个块定义当成实列。实测一张图 1031 条 block 记录里，多数是定义。

### 2. 底座的 `source` 在下游契约里可能被改名成 `kind`

`cad-block-explode` 的 `ingest` 把 `source` 的值读出来存进它自己的 `kind` 字段，
值是同一组 `dxf_*` / `dwg_*` 字符串。所以：

- 读**底座 detail JSON** → 字段名是 `source`
- 读**炸块契约 JSON** → 字段名是 `kind`，值相同

不是字段丢了，是转存时改了名。遇到下游说"source 找不到"，先确认它读的是哪一层产物。

### 3. `dynamic_of` 只有 DXF 产物有

动态块原名存在 XDATA 的 `AcDbBlockRepBTag` 里。底座 raw 层没有 XDATA 接口，
**DWG 直读路径拿不到原名**，只能标 `anonymous: true`。

所以 DWG 图上的动态块：

- 走 DXF 产物 → 有 `dynamic_of`，可按下游认识的名字操作
- 走 DWG 直读 → 只有 `*U121` 这类编号，只能按 `handle` 或插入点定位

这条是能力边界，不是待修 bug。

### 4. 图纸空间不覆盖

底座只识模型空间。图纸空间（布局）里的块引用不会出现在 `blocks[]` 里。
下游需要时只能按 `handle` 指定，或在 CAD 里先转到模型空间。

下游若按 `blocks[]` 统计"全图块数"，会少算图纸空间那部分——供数时要点明。

## 四、楼层表字段（工期计划用）

`cad_floor_table.sh <detail.json>` → `.md` / `.json` / `.csv`

抄自结构图「层高表」，一行一层：

| 字段 | 含义 |
|---|---|
| `name` | 层名（`B1` / `1F` / `屋面` / `机房层`） |
| `name_source` | **必看**：`drawing_no` 图上写的就是这个号；`drawing_label` 图上写的是中文层名；`inferred_from_anchor` 层号字读不出、按同侧可读层号推；`inferred_from_elevation` 连锚点都没有、纯按标高推 |
| `raw_no` | 图上那一格的原样文字（可能是 `@L` / `䱀ۀ` 这类乱码） |
| `elev_struct_m` / `elev_arch_m` | 结构标高 / 建筑标高（m）。写着「基础顶」这类非数字时为 `null` |
| `height_m` | 层高（m）。缺层高列时为 `null` |
| `elev_m` | 结构标高优先、缺失时取建筑标高，供分段算高度用 |

顶层 `tables[]` 每张表一组（一张图并排画多个塔楼的层高表时会出现多组），`floors` 是第一张表。

`height_checks[]`：层高列与「相邻标高差」不一致的行——夹层、错层、或图上抄错，三种都可能，
只列出来不下结论。

**不要假定 `name` 一定是图上写的。** 部分字体把数字编到符号区，读回来是 `@L`/`䱀ۀ`；
实测 7#、9# 两栋 22 层里各有 13 行层号不可读，但图上还有 4/8/10/13/14/17/18 这些能读的层号，
脚本用它们当锚点推相邻层，推出来的序号与可读行完全吻合。要判断能不能直接用，
看 `name_source` 即可，不必自己再核一遍。

**表在块里就读不到。** 有的院把层高表做成块（图层名形如 `标准层$0$S-层高表文字`），
`cad_scan` 不展开块内文字，此时返回「未读到层高表」并说明原因——这不是图上没有表。

## 五、施工段字段（工期计划用）

`cad_construction_joint.sh <detail.json> [--elevation <elev.json>]` → `.md` / `.json` / `.csv`

`bases[]` 每条一个划分依据（后浇带 / 伸缩缝 / 沉降缝 / 施工缝 / 加强带）：

| 字段 | 含义 |
|---|---|
| `found` | 图上是否画了（`reliable=false` 时应读作「没读到」） |
| `layers[]` | 命中图层及各自段数 |
| `segment_count` / `total_length_m` | 有效段数、总长；`-填充`/HATCH 段只计 `filled_count`、不进总长 |
| `envelope_m` | 空间包络 `[宽, 高]`，用于判断是否单平面 |
| `orientation` | 水平 / 竖直 / 斜向段数 |
| `split.across_y` / `across_x` | `positions_m` 各处位置、`lengths_m` 该处带长、`spacings_m` 相邻间距 |
| `multi_plan` | 多平面混排。为 `true` 时 `positions_m` 是叠影，**不能用来分段** |
| `local_hints[]` | 如「纵向只找到 1 处、带长仅 1.6 m，属局部后浇带」 |

顶层 `reliable` / `layer_coverage`：几何图层名覆盖率 < 70% 时为 `false`，
所有 `found=false` 都要改述成「没读到」——实测 `3J区顶板布置.dwg` 15580 段里 15176 段无图层名。

**不要从 `positions_m` 直接推段数。** N 处平行带在理想情况下切成 N+1 段，但只在带子
贯穿整个平面时成立，`local_hints` 就是在挡这个。分几段归施工组织设计。

## 六、排障：下游报"拿不到数据"

按顺序查四件事：

1. **命令参数漏了**：`--with-block-expand` 的结果只写入 `--detail-json`，不指定详情文件时只打提示、不落盘。
2. **读错层级**：底座是 `source`，炸块契约是 `kind`；块定义不是实例。
3. **图本身没有**：`notes[]` 里会有"未解出块定义""展开为空""截断"这类原话，先读 notes 再怀疑字段。
4. **格式不支持**：DWG 直读拿不到 `dynamic_of`；AC1032 需 ODA；图纸空间不在模型空间扫描范围内。

## 七、四类下游当前供数状态

| 下游 | 状态 | 说明 |
|---|---|---|
| 算量 | 齐 | 构件几何、图层语义、图框归属、坐标表、断面表 |
| 绘制平面布置图 | 齐 | 红线/道路/挡墙/塔吊/建筑轮廓/坐标系 |
| 炸块 | 齐（已验证） | 实测 121 块定义 / 863 顶层引用，`cad-block-explode` 链路跑通 |
| 工期计划 | ✅ 齐（接口未定） | 该 skill 尚在其他机器制作，接口未定。目前能供：**楼层表**（`cad_floor_table.sh`，层号/结构/建筑标高/层高）、图纸目录与图号、构件类型分布、**施工段划分依据**（`cad_construction_joint.sh`）。**尚未供**：施工段的具体划分方案——那是施工组织设计的事，底座只给图上客观画了哪些可切分位置 |
