# 空间与地图（spatial_relations · map_layout）

> 本文件承接 `references/schema.md` 的空间与地图部分：只在写 `spatial.json` / `spatial_relations` / `map_layout`，或排查地图校验时读。`places` 与地点层级仍在 `schema.md`。

## spatial\_relations（空间关系与地图分级）· 可选

### 地图成熟度分级 M0–M4

地图不是一种渲染样式，而是一种证据等级：没有方位、距离、边界证据时，只能画拓扑关系图，不能画带东南西北和比例尺的地图。分级表述参考公开的证据化拆书规范（调研结论已并入本文）：

| 等级 | 名称    | 允许表达                | 不允许做                        |
| -- | ----- | ------------------- | --------------------------- |
| M0 | 地点索引  | 地点名、出现章节、父级未知       | 不生成坐标图                      |
| M1 | 拓扑图   | 包含、相邻、可达、传送         | 坐标可随机/自动摆放，只表达包含关系；不表达方位和距离 |
| M2 | 二维方位图 | 东南西北、边界、道路、局部坐标、区域  | 不把自动布局回写成事实坐标               |
| M3 | 多层地图  | 位面、上下界、星域、楼层、父地图下钻  | z 轴没有叙事依据就不上 3D             |
| M4 | 时态地图  | 地点状态、国界、控制权、路线随章节变化 | 不用修改旧数据的方式隐藏变化              |

**「地图」tab 当前含三个子视图**，默认进示意 2D：

| 子视图                | 定位                                                                | 数据                                                       | 默认          |
| ------------------ | ----------------------------------------------------------------- | -------------------------------------------------------- | ----------- |
| **示意 2D（map2d）**   | 默认地图视图。人工/自动近似坐标的示意布局，用于叙事导航；有 `atlas.stamps` 时叠 manifest 中的景物素材  | `map_layout.nodes` + `.regions`；连线来自 `spatial_relations` | ✅ 打开「地图」即进入 |
| **证据方位**（原 M2）     | 只消费带原文证据的 `direction` / `distance` / `contain`(带位置值) / `adjacent` | `spatial_relations`                                      | 手动切换        |
| **拓扑（topo）**（原 M1） | 次要视图。保留 `places.parent` 层级/拓扑树，不做美化                               | `places.parent`                                          | 手动切换        |

M0 只有地点列表；M1 只有示意坐标/拓扑；M2 由证据方位视图承接（层内 ≥3 条方向/距离约束才开放）；M3 用**层筛选**下钻父地图；M4 在示意 2D 里出现**时间切片**下拉，由 `map_layout.time_slices` 驱动。M3/M4 只在数据里真有显式层/切片时显示，不硬造。

### 层（layer）

一层 = 一个地图层根及其整棵子树。地图层根默认是 `parent` 为 null 的 L1 地点（如 `天南`）；
如果本书的地图只覆盖主大陆的一部分，也可以把 L2 的国/州当层根（例如 `越国` 挂到 `天南`、`虚天殿` 挂到 `人界`），
在该地点标 `"map_layer": true`，层计算到它为止，不再上溯。层根可以是 virtual 容器，但必须显式标 `map_layer`。

- 拓扑：默认显示某层子树；另有「全部」视图。
- 证据方位：只对**带 ≥3 条 direction/distance 约束**的层开放；不足时显示回退卡片（`该层方位证据不足（N 条方向/距离约束），已回退到 M1 拓扑图`），不得硬画。
- 示意 2D 层筛选选项：按本书实际范围取主大陆层（如 `天南` 或 `越国`）/ `乱星海` / `虚天殿` / `全部`，**默认** **`全部`**。归属判定：`nodes[].layer` 或 `regions[].layer` 指向的根地点子树包含该节点；没有 `layer` 的节点归 `全部`。切层时只显示该层节点/区域；「全部」显示整体关系。

### 条目结构

```json
{
  "id": "sr_lanzhou_jiayuan_center",
  "s": "p_lanzhou",
  "t": "p_jiayuancheng",
  "kind": "contain",
  "value": "center",
  "confidence": "high",
  "first_ch": 100,
  "evidence": { "ch": 100, "quote": "嘉元城位于岚州中部" },
  "note": "越国宏观；区域块内位置"
}
```

| 字段               | 类型     | 必填     | 说明                          |
| ---------------- | ------ | ------ | --------------------------- |
| `id`             | string | ✓      | `sr_` 前缀，全局唯一，蛇形小写          |
| `s` / `t`        | string | ✓      | 必须是 `places` 里的 id，`s != t` |
| `kind`           | enum   | ✓      | 枚举见下                        |
| `value`          | string | ✓      | ≤40 字，含义随 kind（见下）          |
| `confidence`     | enum   | ✓      | `high` / `medium` / `low`   |
| `first_ch`       | int    | ✓      | 1..`meta.chapters` 的整数      |
| `evidence.ch`    | int    | ✓      | 1..`meta.chapters` 的整数      |
| `evidence.quote` | string | ✓      | 原文片段，≤120 字，不含换行，不得改写原文     |
| `note`           | string | — | ≤60 字                       |

### kind 枚举与 value 语义

方向语义统一为「s 位于 t 的该方位」。

| kind             | value                                                                                                 | 进证据方位？       |
| ---------------- | ----------------------------------------------------------------------------------------------------- | ------------ |
| `direction`      | `north_of` `south_of` `east_of` `west_of` `northeast_of` `northwest_of` `southeast_of` `southwest_of` | 是            |
| `distance`       | 原文距离/时长短语，如 `百余里`、`一天一夜`、`三天路程`                                                                       | 是（弱约束）       |
| `contain`        | `north_part` `south_part` `east_part` `west_part` `center` `edge` `northeast_edge` 等区域位置；s=父，t=子      | 是（区域提示，不进象限） |
| `adjacent`       | `borders` 或 `nearby`                                                                                  | 是（软约束）       |
| `portal`         | 自由短语，如 `古传送阵`、`随机降落`                                                                                  | 否，只画拓扑       |
| `travel_path`    | 自由短语，如 `神风舟一天一夜`                                                                                      | 否，只画拓扑       |
| `road` / `river` | 自由短语                                                                                                  | 否，只画拓扑       |
| `separated_by`   | 分隔物短语，如 `山脉`                                                                                          | 否            |
| `in_between`     | `p_x` 与 `p_y`（两个已有地点 id）                                                                              | 否            |

### 可选性与回退

`spatial_relations` **可选**：缺失或空 list 时证据方位自动回退拓扑，不算错误。没有 `spatial.json` 时，data.json 的 `spatial_relations` 为 `[]`（保持字段存在，便于视图判断）。

### map\_layout（示意坐标）· 可选

`map_layout` 位于 data.json 顶层，是示意 2D 视图的人工/自动近似布局；源头是书目录下的 `spatial.json`。2D 的视觉层由 `map_layout.atlas` 控制：清单中的景物素材作为 `stamps` 景物层，9 件代码/SVG 作为路线、标记、题签、印章、罗盘。

```json
"map_layout": {
  "mode": "schematic",
  "note": "人工示意坐标（0–100 归一化画布，原点左上），非经纬度；坐标为叙事导航用近似摆放",
  "canvas": [100, 100],
  "regions": [
    { "id": "r_yueguo", "name": "越国", "shape": "land", "layer": "p_yueguo",
      "label_at": [22, 46], "polygon": [[4,14],[50,10],[52,74],[8,80]] },
    { "id": "r_luanxing", "name": "乱星海", "shape": "sea", "layer": "p_luanxinghai",
      "label_at": [76, 44], "polygon": [[56,10],[97,12],[95,78],[58,74]] },
    { "id": "r_xutian", "name": "虚天殿", "shape": "void", "layer": "p_xutian_dian",
      "label_at": [74, 91], "polygon": [[62,82],[90,82],[90,98],[62,98]] }
  ],
  "nodes": [
    { "place": "p_yuejing", "x": 44, "y": 50, "layer": "p_yueguo", "rank": 1, "label": true }
  ],
  "political_regions": [
    { "id": "pr_qixuanmen", "org": "e_qixuanmen", "name": "七玄门",
      "layer": "p_yueguo", "places": ["p_caixiashan", "p_shenshougu"],
      "color": "#8A6A4A", "opacity": 0.16, "label_at": [23, 55] }
  ]
}
```

| 字段                      | 规则                                                                             |
| ----------------------- | ------------------------------------------------------------------------------ |
| `mode`                  | 必填，固定 `schematic`                                                              |
| `note`                  | 必填，≤120 字，必须含「示意」或「非经纬度」（只写「叙事导航」会告警，不阻断构建）                                                  |
| `canvas`                | 必填，`[w,h]`，固定 `[100,100]`（归一化）                                                 |
| `regions[].id`          | `r_` 前缀，唯一                                                                     |
| `regions[].name`        | 非空；应与 `layer` 指向地点的原名一致，不派生「大陆」「海域」等后缀；校验只查 `layer` 存在，一致性由作者保证                                        |
| `regions[].shape`       | 枚举 `land` / `sea` / `void`（void=秘境小簇/卡片）                                       |
| `regions[].layer`       | 可空；若有必须是已有 `places` id（用来做层筛选归属）                                               |
| `regions[].polygon`     | ≥3 个 `[x,y]`，每点 0–100                                                          |
| `regions[].label_at`    | 可选 `[x,y]`，0–100；提供后作为区域名的固定锚点，不随视口/底边自动挪位；未提供时贴区域底边中点                         |
| `regions[].level`       | 可选 `1`/`2`；未填时按 `places[layer].level` 推断。L1 画底形，L2 画子区域水洗（约 0.1–0.22 透明度，边缘羽化） |
| `regions[].base`        | 可选；L1 底形资产 id（`geo_l1_*`），未填时按 `shape` 自动选 land/sea/void；按 contain 完整展示，不裁切    |
| `regions[].baseOpacity` | 可选 0–1；L1 底形透明度，默认 land 0.42、sea/void 0.5                                      |
| `nodes[].place`         | 必填，必须是已有 `places` id；同一 place 只能出现一次                                           |
| `nodes[].x` / `y`       | 必填，0–100                                                                       |
| `nodes[].layer`         | 可空；若有必须是已有 `places` id                                                         |
| `nodes[].rank`          | 可选，1=关键（低缩放显示）、2=次级、3=细节；默认 2                                                  |
| `nodes[].label`         | 可选布尔，默认 `true`（受 LOD 控制）                                                       |
| `nodes[].stamp`         | 可选布尔，默认 `true`；`false` 表示不使用自动兜底建筑素材（显式 `atlas.stamps` 仍可指定）                   |
| `political_regions[].id` | `pr_` 前缀，唯一                                                                     |
| `political_regions[].org` | 必填，必须是 `entities` 里 `type=org` 的实体 id；势力面不是 `places` 节点                                      |
| `political_regions[].name` | 可选显示名，缺省取 org 的 name                                                          |
| `political_regions[].layer` / `layers` | 挂靠的地理层（已有 `places` id）。不新增地图层；切层时按这里过滤                          |
| `political_regions[].places` | 可选，势力控制的地点 id；没有 `polygon` 时用这些地点的节点坐标算凸包                               |
| `political_regions[].polygon` | 可选 ≥3 个 0–100 的 `[x,y]`；手写边界优先于凸包                                            |
| `political_regions[].color` / `opacity` | 可选色值与 0–1 透明度；缺省用内置势力色板                                                      |
| `political_regions[].label_at` | 可选 `[x,y]`，势力名锚点；缺省取多边形平均点                                                      |

**势力面是叠加层**：`political_regions` 画在地理区域之上、建筑/路线/文字之下；它不参与 `places.parent` 的层级计算，也不是新的地图层。一个势力面可以跨多个地理层（`layers: [...]`）。

**层级包裹**：`regions` 只写 L1 的手绘疆域即可；L2（国/州/内海）的归属取 `places.parent`，面由该级子孙节点的凸包生成，并逐级收紧进父级多边形——所以子级不会跑出父级。缺失的 L1（如「天南」「人界」）也会按同一规则自动补出底形。L4 建筑节点会被拉向最近的 L3/L4 锚点祖先（≤0.9 画布单位），保证建筑落在城/山内部而不是散在野外。

#### terrain（可选，2D 会渲染）

`terrain` 是示意 2D 的代码地形层。山脊默认摆 `terrain_ridge_01` 手绘 stamp；河流、湖泊、岛链由代码绘制。坐标 0–100：

```json
"terrain": {
  "ridges": [ { "points": [[x,y],...], "width": 2.4, "region": "r_yueguo", "name": "太岳山脉" } ],
  "rivers": [ { "points": [[x,y],...], "width": 1.1, "region": "r_yueguo", "name": "…" } ],
  "lakes":  [ { "polygon": [[x,y],...], "region": "r_yueguo" } ],
  "islets": [ { "x": 70, "y": 34, "r": 1.6 } ]
}
```

| 字段         | 规则                                                                                               |
| ---------- | ------------------------------------------------------------------------------------------------ |
| `ridges[]` | 可选山脉脊线：`points` 为 ≥2 个 `[x,y]` 折线点，0–100；`width` 线宽；`region` 可空，若有必须是已有 `regions[].id`；`name` 可空 |
| `rivers[]` | 可选河流：`points` 折线点 0–100；`width` 线宽；`region` 可空；`name` 可空                                         |
| `lakes[]`  | 可选湖泊：`polygon` ≥3 个 `[x,y]`，0–100；`region` 可空                                                    |
| `islets[]` | 可选岛链：`x` / `y` 0–100；`r` 半径；必须是对象，不能写成 `[x,y,r]` 数组                                              |

`terrain` 缺失不报错；`atlas.terrainStamps=false` 时山脊回退代码墨线。

#### routes（弯曲航路，可选）

```json
"routes": [
  { "id": "rt_yueguo_luanxinghai", "s": "p_yueguo", "t": "p_luanxinghai", "kind": "portal", "curve": [[40,70],[50,60]], "label": "古传送阵" }
]
```

| 字段                 | 规则                                             |
| ------------------ | ---------------------------------------------- |
| `routes[].s` / `t` | 必填，必须是已有 `places` id                           |
| `routes[].kind`    | 枚举 `portal` / `travel_path` / `road` / `river` |
| `routes[].id`      | 可选；`time_slices[].routes` 用它引用这条路线（不写 id 时该切片只能按节点可见性过滤） |
| `routes[].curve`   | 可选 `[x,y]` 控制点列表，0–100；无则自动弧度                  |
| `routes[].label`   | 可选短语，如 `古传送阵`、`一天一夜`                           |

网页端把 `s/t` 点列和 `curve` 一起做 Catmull-Rom 平滑，按 `kind` 区分线型、端点、虚线和箭头。`routes` 缺失则不画航路；弯曲虚线表达的是传送/航线，**不是可测量的距离**。

#### time\_slices（时态地图，可选，M4）

`map_layout.time_slices` 是“按章节切片”的显式数据。有它才升级 M4；没有就不硬造时间轴。

```json
"time_slices": [
  {
    "ch": 120,
    "label": "越国篇",
    "note": "韩立离开越国前",
    "regions": ["r_yueguo"],
    "nodes": ["p_yuejing", "p_huangfenggu"],
    "routes": ["rt_yueguo_luanxinghai"]
  },
  {
    "ch": 500,
    "label": "乱星海篇",
    "regions": ["r_luanxinghai"],
    "nodes": ["p_luanxinghai"]
  }
]
```

| 字段                             | 规则                                            |
| ------------------------------ | --------------------------------------------- |
| `ch`                           | 必填，切片对应的读者章号；`first_ch` 可作为兼容回退               |
| `label` / `note`               | 可选，给读者看的切片名与说明                                |
| `regions` / `nodes` / `routes` | 可选，引用已有 id（`routes` 写的是 `routes[].id`）；读者版按 cutoff 只保留 `ch <= cutoff` 的切片 |
| 未写 id 的路线                     | 不受 `routes` 切片过滤，只随两端节点可见性隐藏                    |

M4 只表示“数据里有时态切片”，不表示渲染器必须做动画。页面按 `cutoff` 隐藏未来切片，并在示意 2D 工具栏提供切片下拉：`全部` 或 `第 N 章 · 切片名`；选中切片后按 `regions` / `nodes` / `routes` 过滤。没有 `time_slices` 时不显示该控件。

#### atlas（视觉风格包，可选）

`map_layout.atlas` 是示意 2D 的“风格包 + UI 配置”。不写时使用默认纸面、代码罗盘和自动题签：

```json
"atlas": {
  "title": { "text": "越国舆图", "x": 4.2, "y": 8.8, "size": 3.1, "direction": "vertical", "sealCh": "越" },
  "seal": { "ch": "越", "size": 2.55, "angle": -0.035 },
  "compass": { "x": 8.5, "y": 88, "size": 6.2, "opacity": 0.38 },
  "disclaimer": { "text": "示意舆图 · 方位与比例非精确", "x": 1.7, "y": 95.5 },
  "markers": { "p_yuejing": "city", "p_huangfenggu": "sect", "p_xutian_dian": "secret" },
  "titleByLayer": { "p_luanxinghai": { "text": "乱星海舆图", "sealCh": "乱" } },
  "stamps": [
    { "asset": "terrain_peak_02", "x": 28, "y": 32, "w": 13, "opacity": 0.6, "layer": "p_yueguo" },
    { "asset": "arch_city_wall_01", "attach": "p_yuejing", "w": 8.5, "markerOffset": 2.2 }
  ],
  "seaTexture": false,
  "terrainStamps": true
}
```

| 字段              | 规则                                                                                         |
| --------------- | ------------------------------------------------------------------------------------------ |
| `title`         | `text`、`x` / `y` 0–100、`size` 占画布宽百分比、`direction: vertical/horizontal`、`sealCh` 回退印章字      |
| `seal`          | 单字 `ch` 必填（不含空白）；`size`、`angle`；`x/y` 省略时自动落在题签正下方，题签变长也不会压住末字                             |
| `compass`       | `{x,y,size,opacity}` 或 `false` 关闭；固定 UI，不随地图缩放                                             |
| `disclaimer`    | 左下免责小印：`text` / `x` / `y`                                                                  |
| `markers`       | `place_id → "city" / "sect" / "secret" / "danger" / "place" / "none"`；`none` 不画标记，也不占标签保留框 |
| `titleByLayer`  | 层 id → 题签覆盖项（`text` / `sealCh` / 可选 `size`）；只在该层筛选时生效                                      |
| `stamps[]`      | 见下表                                                                                        |
| `seaTexture`    | 默认 `false`；`true` 时把 `water_sea_01.webp` 叠在海面，仍保留代码波纹与湿边                                   |
| `terrainStamps` | 默认 `true`；`false` 时山脊改用代码墨线                                                                |
| `palette`       | 可选颜色 token 覆盖：`ink` / `accent` / `seal` / `paper` / `water` / `route`                      |

**`stamps[]`** **字段**：

| 字段                            | 规则                                                     |
| ----------------------------- | ------------------------------------------------------ |
| `asset`                       | 必填，必须是 manifest 中 `web: true` 的资产之一                    |
| `attach`                      | 可选，必须是已有 `places` id；吸附到节点坐标，节点被层筛选隐藏时整个 stamp 一并隐藏    |
| `x` / `y`                     | 无 `attach` 时必填，0–100 绝对坐标                              |
| `w`                           | 可选，占画布宽百分比；默认按资产类型（地形 14 / 水 10 / 建筑 8 / 植被 6）         |
| `opacity`                     | 可选 0–1，默认 0.86                                         |
| `rotation`                    | 可选，角度                                                  |
| `flip`                        | 可选布尔，水平翻转                                              |
| `anchor`                      | 可选 `center`；默认用资产 manifest 的 pivot（多为脚底 `[0.5,0.875]`） |
| `markerOffset`                | 可选，建筑 stamp 会让节点点击标记向下让位的百分比                           |
| `order` / `offsetY` / `layer` | 可选绘制顺序、Y 偏移、层归属                                        |

**自动兜底**：`stamps` 里没有显式条目的节点，会按标记类型自动配一张通用 kit；具体可用 id 见 `atlas-kit/manifest.json` 中 `web: true` 的条目。山脉、谷、原、岛、海、沙漠等地理实体不配建筑，仍用矢量标记。

#### 位图资源与内联约定（asset）

示意 2D 的网页素材平铺在 atlas-kit 目录下（`resource_*.webp`），直接消费 webp，不再经过构建转换：

- 素材集合以 `atlas-kit/manifest.json` 的 `web` 标记为准；
- 仓库里的 60-map-surface 模块（安装包中已合并进 `template/viewer.js`）按类别引用这些 webp；缺图时构建失败；
- `atlas-kit/manifest.json` 是素材路径与 id 的唯一来源：`web: true` 的条目随包分发；构建时解析成 `_assets` 注入页面，代码不写死路径或 asset id。

**内联机制**：渲染代码不写素材路径与 id；构建时读取 `atlas-kit/manifest.json` 的 `web` 条目，把对应素材解析成 `data:` URI（inline）或相对路径（link），注入页面数据 `_assets`。构建日志打印实际张数与体积。

**体积**：以 `atlas-kit/manifest.json` 的 `web` 条数和构建日志为准；文档不写固定张数或体积。

**缺失行为**：`map_layout` 缺失时不报错，2D 视图显示「未提供示意坐标，已回退拓扑视图」并给切换按钮。`atlas` 缺失时用默认纸面、自动题签、代码罗盘。

#### 示意坐标 ≠ 证据坐标（含纸面免责）

- `map_layout` 的坐标是**人工/自动近似摆放**，用于叙事导航，**不是原文方位证据**；只有 `spatial_relations` 里的 `direction` / `distance` 才是原文方位证据。
- 示意 2D 不受“无证据不得摆方位”约束：可以只尊重 `places.parent` 包含关系；原文没写方位时允许随机/自动摆放，但必须做碰撞避让，不得压住建筑 stamp、题签和其他节点标签。随机坐标仍不是证据。
- 节点若在 `spatial_relations` 里存在 `kind ∈ {direction, distance}` 且以它为端点 → 徽标 `有原文方位证据`；其余节点 → 徽标 `近似摆放`。
- 示意坐标不写回 `places`，不进证据方位/拓扑的约束求解；不得渲染成证据坐标，不得显示比例尺/经纬网。
- 纸面上的山、海、建筑是**视觉底件**，不表达真实地理；`map_layout` 整体仍是人工示意坐标（非经纬度、非证据）。界面免责小印 `示意舆图 · 方位与比例非精确` 常在。

### validate 地图规则

规则标签「地图」。规则类别如下（error/warning 具体条数以 `validate.py` 实际实现为准）：

- **error 类别**：`mode` 非 `schematic`；`canvas` 非 `[100,100]`；`note` 超长或缺「非经纬度/示意」字样；`regions` / `nodes` 条目非对象；`regions[].id` 缺 `r_` 前缀或重复；`shape` 不在 `land/sea/void`；`layer` 指向不存在的 `places` id；`polygon` 不足 3 点或坐标越出 0–100；`nodes[].place` 不存在或重复；`x` / `y` 越出 0–100；`terrain` 内 `ridges` / `rivers` 折点不足或越界、`lakes.polygon` 不足 3 点、`islets` 必须是 `{x,y,r}` 对象且坐标/半径越界、`region` 指向不存在的 region id；`routes[].s` / `t` 不存在，`kind` 不在 `portal/travel_path/road/river`，`curve` 控制点越出 0–100；`atlas.title` / `atlas.seal` / `atlas.markers` / `atlas.stamps` 条目非对象、`seal.ch` 非单字、`asset` 不在 manifest 的 web 资产、`attach` 指向不存在节点、`stamps[].x/y` 无 `attach` 时缺失或越界。
- **warning 类别**：`label_at` 坐标越界或格式异常；`rank` / `label` 取值非法；`islets` 少于 4 个时海面可能偏空（以实现为准）。`terrain` 缺失不触发回退告警。

### validate 空间规则

规则标签「空间」。必须报 error：

1. `spatial_relations` 存在时必须是 list；条目必须是对象。
2. `id` 前缀 `sr_`、唯一。
3. `s` / `t` 不是已有地点 id，或 `s == t`。
4. `kind` 不在枚举内；`direction` 的 value 不在方位词表内。
5. `confidence` 不在 `high/medium/low`。
6. `first_ch` 非 1..chapters 的整数。
7. `evidence` 不是对象，或 `evidence.ch` 越界/非整数，或 `evidence.quote` 为空/超过 120 字/含换行。
8. `value` 为空或超过 40 字。

报 warning：

1. `evidence.ch` 与 `first_ch` 不一致（`证据章 220 与 first_ch 144 不一致`）。
2. 层内 direction+distance 约束数为 1–2（`该层仅 N 条方向/距离约束，M2 会回退`）。
3. 书目录下有 `chapters/` 时，`evidence.quote` 在 `evidence.ch` 那章原文里找不到（去空白后不包含）。

### spatial.json（书目录下的可选输入文件）

每本书目录下可有 `spatial.json`，结构含 `meta` / `places` / `spatial_relations`，以及可选的 `map_layout`：

```json
{ "meta": { "note": "人工证据化整理" },
  "places": [ { "id": "p_yuanwuguo", "name": "元武国", "parent": null, "desc": "...", "first_ch": 144, "attrs": {} } ],
  "spatial_relations": [ ... ],
  "map_layout": { ... } }
```

merge 行为：

- `places` 里 data.json 没有的 id 追加进 `places`（已存在则报冲突并跳过）；
- `spatial_relations` 原样挂到 data.json 顶层（并校验两端 id）；
- `map_layout` 原样挂到 data.json 顶层（并校验其中引用的 `places` id）；
- 没有 `spatial.json` 时，data.json 的 `spatial_relations` 为 `[]`；`map_layout` 缺失时 2D 回退拓扑，不算错误。

### 禁忌

- 不把自动布局或示意坐标写回 `places`，也不把它们当成事实坐标展示。
- 不把「旁边」「不远处」「一天路程」折算成里数或像素距离。
- 不给 `spatial_relations` 编方位；没有原文句子就不写、不进证据方位。示意 2D 可以随机摆放无证据地点，但随机坐标不是证据。
- 不把 `map_layout` 示意坐标当证据坐标；不显示比例尺/经纬网，罗盘只作装饰。空图上不存在任何地形，不得补成原文没有的山脉、河流、海岸轮廓；`terrain` 是装饰性示意，只在数据显式给出时绘制，不得按原文没有的地形补骨架或把它当原文地理。
