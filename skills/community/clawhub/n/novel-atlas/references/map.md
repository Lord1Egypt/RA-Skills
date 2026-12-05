# 小说地图渲染

> 本文件是 `novel-atlas` 的「小说地图渲染」流程，按需读取；公共契约见 `SKILL.md`。
> **地图编排与 skill 目录同构**：`atlas_map.py` 需要的 `atlas-kit/manifest.json`、
> 平铺素材 `atlas-kit/resource_*.webp` 与 `scripts/build.py`，skill 包里都已内置。
> 不再需要另 clone 仓库；素材路径与数量以 `atlas-kit/manifest.json` 为准。

地图是**数据 + 渲染器 + 一套共用底件**，不是一张提前画好的图。不要用像素生成模型“画”地图；要改的是 `data.json` 里的 `map_layout`，再由 `template/viewer.js` 的 atlas 渲染段画出来（仓库把渲染逻辑平铺在 `template/*.js`，安装包内是合并后的单文件）。

## 先定位项目根

项目根必须同时包含：

```text
atlas-kit/manifest.json
atlas-kit/resource_*.webp（平铺素材）
scripts/build.py
template/viewer.js
```

skill 目录本身就是项目根；不需要额外的 `atlas-kit/resource/` 子目录。

脚本从当前目录向上找项目根，找不到就直接报错退出。**在书目录或任意 cwd 执行时，必须带 `--project-root "<SKILL_DIR>"`**：

```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" info
```

也可以先 `cd "<SKILL_DIR>"`，或设环境变量 `NOVEL_ATLAS_ROOT="<SKILL_DIR>"`，之后省略 `--project-root`。下文所有 `atlas_map.py` 命令都假设项目根已经按这三种方式之一指定。

**路径口径**：`--book` 是书目录（相对当前目录解析），`--out` 也是目录（相对当前目录）。`--project-root` 指 skill 自身（找 `atlas-kit` 资产），与书目录是两回事。拿不准就写绝对路径。

## 地图的三层结构

| 层 | 内容 | 谁负责 |
|---|---|---|
| 世界数据 | `map_layout.regions / nodes / terrain / routes / atlas` | 写 `data.json` |
| 共用底件 | manifest 中 `web: true` 的素材 | atlas-kit 下的平铺素材（清单见 manifest.json） |
| 变量渲染 | 路线、标记、题签、印章、罗盘、海面、标签避让、缩放 LOD | `template/viewer.js` 的 atlas 段 |

清单中的景物素材只作为 `stamps` 摆放，不是整张底图。9 件变量组件全部由 Canvas 画：航线/道路 2 类、题签/印章/罗盘 3 类、地点标记 4 类。**不要把地名、题签、印章、路线文字烘焙进图片。**

## 工作流

### 1. 先读世界数据

读 `data.json` 的 `places` 与 `spatial_relations`，再决定地图层级：

- `places` 是节点来源；每个 `map_layout.nodes[].place` 必须存在。
- `spatial_relations` 只记录原文有证据的方向/距离；没有原文句子就留空，不能反推经纬度。
- `map_layout` 是示意 2D：允许只按 `places.parent` 的包含关系摆放；原文没写方位时可以随机/自动摆放，不必留空。
- 随机摆放必须做碰撞避让，不得压住建筑 stamp、题签或其他节点标签；同一地点每次构建应使用稳定种子，避免刷新跳位。
- 坐标仍是叙事示意，不是地理坐标或原文方位证据；题签免责声明写“示意舆图 · 方位与比例非精确”。

### 2. 写 `map_layout`

最小结构：

```json
{
  "mode": "schematic",
  "canvas": [100, 100],
  "note": "示意坐标、非经纬度、叙事导航用；0–100 归一化画布，原点左上，不代表原文精确方位",
  "regions": [],
  "nodes": [],
  "terrain": {},
  "routes": [],
  "atlas": {}
}
```

上面只是**骨架**：`regions` / `nodes` 全空时审计仍算通过（会提醒 `places` 与 `nodes` 都为空），但页面只有底纸。至少写 1 个区域、给每个主要地点写一条 `nodes`，再跑审计。

顺序建议：

1. **区域**：先画 1–3 个 `shape` 为 `land / sea / void` 的区域；每个区域**必填** `id`（`r_` 开头）、`name`、`shape`、`polygon`，`layer` 指向入口地点 id，`label_at` 可选。漏写 `name` 时审计会直接报 `regions[0].name 不能为空`。海域和秘境要成为明显主体；陆地不要只画一个带粗边的多边形。**一级地区就是区域面本身**：区域 `layer` 指向的入口节点不再单独画小点；区域名自动落在区域底边中点内侧，碰撞时退到底边外侧，不压建筑。
2. **节点**：按叙事重要性给 `rank: 1/2/3`；`label: false` 用于纯装饰或不想出字的地点。`layer` 指向一个可见的层节点（通常是区域入口）；区域入口不重复画点。
3. **地形**：`terrain.ridges / rivers / lakes / islets` 只做水洗与氛围，不承担精确地理。`islets` 必须是 `{x,y,r}` 对象，不能写成数组。
4. **路线**：`routes[].s/t` 必须是 `places` id；`kind` 只能是 `portal / travel_path / road / river`；`curve` 是 0–100 的控制点，渲染时平滑，不表示可测量距离；可选 `routes[].id` 供 `time_slices[].routes` 引用。
5. **atlas**：题签、印章、罗盘、免责声明、标记类型、stamps、配色。L1 底形按 `regions[].shape` 或 `regions[].base` 从 manifest 的 `role/type` 选取；景物通过 `atlas.stamps[].asset` 引用 asset id，不写文件路径。

详细字段与 `stamps` 规则见 [web-contract.md](web-contract.md)，可用资产 id 以 `atlas-kit/manifest.json` 为准。

### 2.5 地图成熟度 M0–M4

地图等级表示**证据能力**，不是视觉好坏。先跑：

```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" levels --book "<书目录>"
```

只关心分级、不想指定项目根时，也可以用 `python "<SKILL_DIR>/scripts/map_levels.py" --book "<书目录>"`。

| 等级 | 条件 | 渲染行为 |
|---|---|---|
| **M0** | 没有地点，或只有地点索引、没有坐标/层级 | 只给地点列表；不画假地图 |
| **M1** | `places.parent` 拓扑 或 有 `map_layout` 但方向/距离证据 <3 | 拓扑/示意图；节点可按包含关系随机摆放，只表达归属；标注“节点位置为示意/叙事导航” |
| **M2** | 某一根层有 ≥3 条 `direction` / `distance` 证据 | 证据方位；不足 3 条自动回退 M1 |
| **M3** | ≥2 个显式 `layer`（位面/父地图下钻/星域） | 多层地图；层筛选，不把不同层硬塞进一张平面 |
| **M4** | `map_layout.time_slices` 非空且切片带章号 | 时态地图；读者版按 cutoff 隐藏未来切片 |

规则：

- 没有数据就不升级：不要为了“看起来高级”硬造 z 轴、时间切片或方向证据。
- M2 的约束数按根层统计；同一对地点的重复描述去重后计数。
- 每个层要在选择器里显示 `· M2` 之类等级；全局等级写在页脚/免责条。
- `time_slices` 字段契约见 `schema-spatial.md` 的「time_slices（时态地图）」；`map_layout` 其余字段同在该文件。
- 示意坐标永远不写回 `places`，不显示比例尺/经纬网；罗盘只作装饰，不能解读为真实方位。

### 2.6 势力面（可选）

势力不进 `places.parent`，但可以在地图上叠一层政治面：

```json
"political_regions": [
  {
    "id": "pr_qixuanmen",
    "org": "e_qixuanmen",
    "name": "七玄门",
    "layer": "p_yueguo",
    "places": ["p_caixiashan", "p_shenshougu", "p_luorifeng"],
    "polygon": [[17,48],[27,46],[31,52],[30,60],[23,63],[16,57]],
    "color": "#8A6A4A",
    "opacity": 0.16,
    "label_at": [23,55]
  }
]
```

- `org` 是 `entities` 里的势力；`layer` / `layers` 挂到已有地理层，**不新增层**。
- 没有手写 `polygon` 时，用 `places` 对应节点的坐标算凸包；一个地点都没有就画不出来。
- 势力面画在地理区域之上、建筑/路线/文字之下；地图工具栏的「势力范围」开关控制显隐，切到某个地理层时只画挂在该层的势力面。
- 点击色块打开势力档案；仍然不要把 `e_` 实体 id 写进 `places.parent`。
- 势力名默认取多边形中心。中心会压住区域名/地点名时，代码只沿同一条中轴线上下找最近空位（横向仍居中）；位置在模型构建时一次算定，缩放不跳位。手工 `label_at` 优先。
- `org.attrs.领地` 可以写一段可读文本（如「彩霞山、神手谷、落日峰」），用于势力面板展示；几何范围以 `political_regions` 为准。
- 写完势力面要回扫 L1/L2 地点的 `attrs`：`所属/归属/阵营/势力/领地/控制/占据/占领/治下` 里点名了某个 org，就应有 `political_regions` 覆盖它。只写几家宗门、漏掉联盟或控制国，`atlas_map.py audit` 会逐条提示「归属线索…没有 political_regions 覆盖」。

### 2.7 从 places 补节点（seed）

`map_layout.nodes` 不是从 `places` 自动生成的。首次搭图或补漏时，可以先用 seed 把某层缺失的 L2 节点铺上：

```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" seed --book "<书目录>" --levels 2
```

- 默认只预览；确认后加 `--apply` 写入 `spatial.json` 与 `data.json`。
- 只补 `map_layout.nodes` 里还没有的地点，**不覆盖手工坐标**。
- 默认只补 L2（国家/州/大岛）；`--levels 2,3` 可补更深层。
- 层归属按 `map_layer` / L1 祖先确定；坐标优先围绕父级节点，其次用层区域多边形内的自由网格，并避开已有节点。
- `--layer <id>` 只补某一层。没有 `regions` 多边形时用同层节点当锚点；两者都没有就跳过并提示。

### 3. 摆放景物

只从 `atlas-kit/manifest.json` 中 `web: true` 的资产里选，景物素材作为 `stamps`，支撑素材由渲染器自动取用。

摆放规则：

- 建筑优先 `attach` 到地点节点，`markerOffset` 控制与标记的距离；节点被层筛选隐藏时，建筑自动不画。
- 无方位证据的节点可以随机/自动摆放：先按 `places.parent` 放进父区域，再做碰撞检测；节点标记、标签、建筑 stamp 与题签之间至少留一个标记半径的间距。随机数用固定种子，保证同一数据每次构建位置一致。
- 一级地区不靠入口点标记表达：区域面负责轮廓；区域名固定在面的视觉中心（有 `label_at` 用 `label_at`），地点名固定在建筑/标记底边中轴线下方。两者都只保留一个固定位，被占用时隐藏，不在缩放或避让时换到上方/左右侧。
- 山体/云雾/植被用 `x/y` 自由摆放，`w` 是画布宽度百分比；山不要大到压住全部节点。
- 海面默认 `seaTexture: false`，由代码画渐变、椭圆水彩斑、横向波纹和模糊海岸；只有确实需要纹理时才开 `water_sea_01`。
- 陆地区域只保留极淡暖色水洗，不画明显多边形边界；海/虚空才是主体。
- 题签 `seal.x/y` 省略时自动落在题签正下方；不要手写一个会压住末字的坐标。

视觉与验收规则见 [style-and-qa.md](style-and-qa.md)。

### 4. 审计

```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" audit --book "<书目录>"
```

审计会检查：

- `mode/canvas/note`
- 区域、节点、地形、路线引用
- `atlas.markers` 类型
- `atlas.stamps.asset` 是否属于 manifest 的 web 资产
- `attach` 是否有对应节点
- 题签/印章/罗盘/免责声明的必填项
- L1/L2 地点的归属线索（`attrs` 点名 org）是否有势力面覆盖；漏了会提示「地图不会显示这块势力」

数据里没有 `map_layout` 时，审计只给一条 warning（`没有 map_layout：跳过地图规则…页面会回退拓扑视图`），退出码仍是 0，不算失败；要画地图先按第 2 步写 `map_layout`。`places` 有地点但 `nodes` 为空时也会给一条 warning（页面只有底纸），不算失败。`build` 在没有 `map_layout` 时仍会出页，但那是拓扑回退页，终端会再提示一次。

有 `x` 错误就停下来修数据，不要先构建。审计通过后再跑项目全量校验：

```bash
python "<SKILL_DIR>/scripts/validate.py" --book "<书目录>"
```

### 4.1 地图层级审计（agent 主导）

结构审计通过不等于层级合理。先跑 `levels` 看层数与每层 M 级，再由 agent 判断：

- **层数不是越多越好**。一本书通常只有「主大陆 / 海外 / 秘境」几类地图层；邻国、单个城池、单座岛屿各自成层，多半是把上下文节点误当成了独立地图。
- **层根看 `places.level` 与 `map_layer`**：地图覆盖整块主大陆时，直接用 L1（如 `天南`）当层根；只画其中一国时才把 L2 的 `越国` 标 `"map_layer": true`（`虚天殿` 同理）。没标的 L2 层根会被 `map_levels` 继续上溯，方向/距离证据记到上级层，当前层永远停在 M1。
- **区域名与层根同名**：`regions[].name` 应等于 `layer` 指向地点的原名，不加大陆/海域/秘境等后缀。
- **单点层要复核**：只有一个 `nodes[]` 且没有 `regions[]` 的层，默认并回上一层；确属独立地图（例如一个只有入口的秘境）才保留。
- **邻国可以放在主大陆层里当上下文**，但不要各自建层；归属仍按 `places.parent` 与 `spatial_relations` 判断。
- 结论回 `spatial_relations` 与原文核对；`atlas_map.py audit` 的 warning 只是线索，不替 agent 决定层结构。

`atlas_map.py audit` 现在会提示三类层级问题：区域名与层根不一致、L2+ 层根未标 `map_layer`、单节点且无区域的层。

### 4.5 网页编排器 / 发布

`template/viewer.html` 的地图页内置轻量编排器：

1. 切到「示意 2D」，点工具栏「编排」进入编辑；点节点选中，拖拽改 `x/y`。
2. 选中节点后，下方检查器可改 `layer`、从清单资产里选一件 `attach` 到该节点，或移除该节点的底件。
3. 「导出」下载 `<书名>-map-layout.json`，包含节点、区域、路线、地形、atlas、time_slices。这是示意坐标，不是证据坐标；合并回 `data.json` 前先跑 `atlas_map.py audit`。
4. 「PNG / SVG」导出当前视图；SVG 当前是位图封装，不是矢量重绘。
5. M3 用层筛选下钻；M4 数据出现 `时间切片` 下拉（全部 / 第 N 章），选中后按切片过滤。读者版地图受 `cutoff_ch` 约束，未来层/节点/路线/切片不画。

**发布边界**：地图 PNG/SVG 是传播物；`map_layout` 仍是唯一可编辑源。不要把导出图当数据源反向 OCR。

### 5. 构建页面


```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" build --book "<书目录>" --out "demo"
```

`build` 会自动：审计 → 调 `scripts/build.py` 内联页面。产物名固定为 `index.html`，正式书页只把 `--out` 换成书目录即可：

```bash
python "<SKILL_DIR>/scripts/atlas_map.py" --project-root "<SKILL_DIR>" build --book "<书目录>"
```

一本书只留一份单页地图集，产物固定叫 `index.html`，不要用 `--name` 另起名字，否则同一份内容会有两个入口。

`build.py` 在出图前还会跑一遍完整 `validate.py`（不只地图规则）；地点层级跳级、境界引用这类非地图错误也会让构建停下，先按报错修 `data.json`。

数据很大或要反复改时用 `--delivery link`，页面只引用同目录 `data.js`，不把数据塞进 HTML。

### 6. 浏览器验收

至少看四种画面：

1. 1440×900 默认全图
2. 1920×1080 默认全图
3. 390×844 移动端
4. 切到每个 `layer` 的单层视图

再检查：

- 100% 复位能回到 fit，不是回到 `k=1`
- 桌面右键拖拽、移动端单指拖拽都能平移；百分比读数随缩放变化
- 1.25× 时 rank2 开始出现
- 1.95× 时只剩中心附近标签，且无重叠
- 题签/印章/罗盘/免责声明不压地图内容
- 建筑不会因为层切换掉到画布中心
- 控制台无 JS 报错

## 不要做

- 不要用图片生成模型产出一张“看起来像地图”的 PNG 当交付；文字、路线、标记会不可维护。
- 不要把某一本小说的专名写进渲染代码或底件；多本书共用同一套清单资产 + 9 类代码变量。
- 不要编造原文没有的地点或海岸线；`spatial_relations` 不编造方向/距离。示意 2D 可以随机摆放无方位证据的节点，但不能把随机坐标当证据，也不能压住建筑/题签。
- 不要把 `spatial_relations` 的方向/距离直接换算成像素；示意图不承担测量。
- 不要在地图渲染模块里硬编码“越国/乱星海/虚天殿/黄枫谷”；这类内容只放在 `data.json` 和 `titleByLayer`。

## 常见故障

最常见的四个：

- **打开页面一片空白，只剩顶栏**：先开浏览器控制台，看有没有 `ReferenceError` / `TypeError`——脚本在启动时抛错会让所有视图都不渲染，构建却照样退出码 0。用 `index.html?view=home` 和 `?view=map` 各开一次，两个视图都出内容才算页面正常；改过 `template/*.js` 就重新构建，别拿旧页面验收。
- **层切换后建筑全跑到画布中心**：`attach` 的节点被当前层过滤了，或 `attach` 根本不是节点。给 stamp 加正确的 `layer`，并确认 attach 的 place 有 `map_layout.nodes`。
- **1920 题签末字被印章压住**：不要给 `seal` 写固定 `x/y`，省略后让它自动落在题签下方；同时注意题签字号公式是 `min(size/100 × 画布宽, 画布高 × 0.053)`——`size` 写画布宽百分比（示例 3.1），`0.053` 只是高度方向的封顶系数，不是 `size` 的取值。
- **海面出现贴图接缝**：先关 `seaTexture`，用代码海面；只有确实需要纹理时才开，且确保 `water_sea_01` 走 cover 绘制而不是普通 draw。

## 资源

- 契约与字段：[web-contract.md](web-contract.md)
- 视觉、构图、验收：[style-and-qa.md](style-and-qa.md)
- 命令行：[../scripts/atlas_map.py](../scripts/atlas_map.py)
