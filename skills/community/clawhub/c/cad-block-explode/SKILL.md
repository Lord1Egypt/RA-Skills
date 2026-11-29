---
name: cad-block-explode
slug: cad-block-explode
displayName: 图纸炸块 · 拆散指定块输出可编辑副本
version: 0.5.1
platforms: [macos, windows, linux]
author: lis
license: CC-BY-NC-SA-4.0
description: "把图纸里用户指定的块炸开成可编辑图元，其余原样保留；不自行识图，块证据全部来自 cad-file-reader 契约（经 lis-skill-bus）。触发词：炸开块、打散块、explode、块编辑。"
---

# cad-block-explode · 图纸炸块

用户拿来一张图，只想把**某一个块**炸开自己改，其他块、图层、文字、标注一律不动。
本技能就是这个动作的执行器：输出一份可编辑副本，源图不改。

## 识图契约红线（硬规则，禁止绕行）

- **本技能不识字**。块名、实例句柄、插入点、图层、旋转、缩放，全部来自 `cad-file-reader`
  的 `block_geometry` 产物；本技能只做字段搬运，不做任何推断。
- **正式链路固定**：`cad-file-reader 识图 → explode 契约 → lis-skill-bus → 本技能执行`。
  同一张图只解一次；没有契约就停，不存在"我自己扫一遍"的退路。
- **禁止 `import ezdwg`、禁止自行解析 DWG**。DWG 必须先由底座转出 DXF 副本，并对副本重新识图。
- **禁止自带或重新下载 cad-file-reader**；底座缺失时如实报错，不降级。
- **源图指纹必须一致**：契约里的 `source.sha256` 与当前文件不符时直接拒绝执行。
- ezdxf 在本技能里只是"编辑载体"（打开副本、删引用、加图元、另存），不承担语义判断，
  也不产出任何识图结论。
- **不发现目标，只执行目标**：`explode` 会统计"图里有多少块实例不在契约覆盖内"，
  但只用于提示（只报数量），不据此推断块语义，也不把未覆盖实例自动纳入目标。
- 不输出面积、长度、数量、造价；台账固定 `final_quantity=false`。

## 前置依赖

| 依赖 | 作用 | 缺失 / 过期时 |
|---|---|---|
| `cad-file-reader` ≥ 0.42.3 | 唯一解图者，提供 `block_geometry`（0.42.3 起含 `*U` 动态块原名） | 停止，退出码 **20** |
| `lis-skill-bus` ≥ 0.1.11 | 唯一定接线，按源图指纹复用识图结果 | 停止，退出码 **21** |
| `ezdxf`（随底座 vendor 提供） | 编辑载体 | `list` 仍可用，`explode` 停 |

开工前先自检：`scripts/cad_block_explode.sh check`（等价 `--check-deps`），
README 里那套码直接照抄：就绪 **0**、缺底座 **20**、缺总线 **21**。

## 入口闸门（与算量技能同一套）

`scripts/entry_gate.py` 是从 `lis-skill-bus/lib/entry_gate.py` vendored 的只读副本
（canonical SHA-256 `f5c19c3f58bd4c9a…`），与土建、钢结构等算量技能用的是同一份，
不私改行为。链路固定为：

```
cad-file-reader 识图 → explode 契约 → lis-skill-bus → 本技能
```

退出码与对应处理：

| 码 | 含义 | 本技能怎么做 |
|---|---|---|
| `0` | 依赖齐全 | 继续 |
| `20` | 缺 `cad-file-reader` 或 < 0.42.3 | 停止，回显安装命令，**不自行解图** |
| `21` | 缺 `lis-skill-bus` 或 < 0.1.11 | 停止，不建"绕过总线"的旁路 |
| `22` | 契约无效：schema 不对 / 无 `provenance` / 无 `contract_id` / 无源图 sha256 / 与当前图指纹不符 | 停止，回底座重新识图 |
| `23` | 直接给了 `.dwg` / `.dwt` | 停止，给出"底座转 DXF → 重新识图"的具体命令 |

固定提示：`本技能不直接识图，请先安装并调用 cad-file-reader 生成契约，再经 lis-skill-bus 传入；不许 fallback 到内置解析。`

两处要点，都是踩过才知道的：

- **契约必须能追溯**：`provenance=reader`、`contract_id`、`source.sha256` 缺一不可，
  手工拼一份 JSON 塞块名会在 `list` 阶段就 22 拦下（不是等到炸完才发现）。
- **两处底座并存时钉住新版**：本机可能同时有 `$HOME/.codex/skills/cad-file-reader`（旧）
  和 `$HOME/.workbuddy/skills/cad-file-reader`（新）。`entry_gate` 默认先搜 `$HOME/.codex`，
  会命中旧版——要么误报 20，要么更糟：静默用旧底座识图。所以入口先按本技能自己的
  发现结果填 `CAD_FILE_READER_HOME` / `SKILLBUS_HOME`，用户显式设过则不覆盖。

刻意**不**复用算量的 `contract_guard`：它强制 `coordinate_unit=mm` 与
`final_quantity=false` 口径，而炸块不产出量、坐标单位不影响几何编辑。
用它的单位检查只会逼人选一个假的单位值，反而更不可信。

## 用法

```bash
# 0) 环境自检：底座 / 总线 / 编辑载体
scripts/cad_block_explode.sh check

# 1) 底座识图（唯一一次解图；DWG 先转 DXF 副本再扫）
cad-file-reader/scripts/cad_scan.sh 图.dxf --with-geom --with-block-expand \
  --detail-json 详情.json --format json -o 扫描

# 2) 搬成 explode 契约，并推给总线
scripts/cad_block_explode.sh ingest --detail 详情.json --source 图.dxf \
  --push --project 慧儒储能

# 3) 看这张图有哪些块、各几个实例、能不能直接炸
scripts/cad_block_explode.sh list --contract <契约.json>

#    块太多时先筛：只看出现 5 次以上的，或只看某一类
scripts/cad_block_explode.sh list --contract <契约.json> --min-instances 5
scripts/cad_block_explode.sh list --contract <契约.json> --type 具名块

#    认不出块名时按位置认：列出该块每个实例的句柄与坐标，再拿句柄去炸
scripts/cad_block_explode.sh list --contract <契约.json> --refs-for 门窗编号

# 4) 炸开用户点名的块（默认只炸这一层，块内嵌套块保留）
#    默认同时写出 DXF + DWG；DWG 写完会转回 DXF 比对实体数与图层，不一致就删掉不交付
scripts/cad_block_explode.sh explode --project 慧儒储能 --source 图.dxf --block 门窗编号

#    只要 DXF / 指定 DWG 版本 / 跳过回读校验（大图省时间）
scripts/cad_block_explode.sh explode ... --no-dwg
scripts/cad_block_explode.sh explode ... --dwg-version R2007
scripts/cad_block_explode.sh explode ... --no-dwg-verify

#    先干跑：只算会炸几个实例、净增多少实体，不写任何文件
scripts/cad_block_explode.sh explode --project 慧儒储能 --source 图.dxf \
  --block 门窗编号 --dry-run

#    只炸离某个坐标最近的那一个 / 按句柄炸单个实例
scripts/cad_block_explode.sh explode --project 慧儒储能 --source 图.dxf \
  --block 门窗编号 --at 12000,8000 --tol 500
scripts/cad_block_explode.sh explode --project 慧儒储能 --source 图.dxf --handle 2F

#    连嵌套块一起炸到底，并清掉炸完变孤儿的块定义
scripts/cad_block_explode.sh explode --project 慧儒储能 --source 图.dxf \
  --block 详图A --depth 0 --purge-unused

#    输出给低版本 CAD 用（默认跟随源图版本）
scripts/cad_block_explode.sh explode --contract 契约.json --source 图.dxf \
  --block 详图A --dxf-version R2010
```

不给 `--contract` 时按 `--project` 从总线按源图指纹取契约；两样都没有则直接拒绝。

## 输出

- `<原名>_exploded.dxf`：可编辑副本，源图不动。
- `<原名>_exploded.ledger.json`：编辑台账（`cad-ex-ledger/v1`），记录契约来源、
  源图指纹、炸开的块与句柄、实体数变化、继承修正数、失败项（含块名+句柄）、
  几何自检结果、输出指纹；`final_quantity=false`。追溯字段与算量技能台账同名：
  `provenance` / `contract_id` / `source_sha256` / `contract_sha256` / `contract_mode`。
- `<原名>_exploded.dwg`：与 DXF 内容一致的 DWG（ODA 写出，回读校验通过才留）。
  版本默认 `ACAD2013`，`--dwg-version R2007` 可降到更老；`--no-dwg` 则只出 DXF。

炸开前后会做两件自检，结果写进台账：**包围盒对比**（防外部参照/ACIS 静默丢图）
和**实体数变化**（与 `--dry-run` 预估对照）。大图想省时间可加 `--no-geometry-check`。

## 动态块

动态块实例指向匿名块（`*U12` 这类）。**底座 0.42.3 起会收录它并给出原名**
（`cad_scan.py` 的 `_dxf_expand_block_geometry` 放行 `*U`、从 XDATA `AcDbBlockRepBTag`
取 `dynamic_of`），所以现在可以直接按用户认识的名字炸：

```bash
scripts/cad_block_explode.sh list --contract c.json     # 显示 "*U1 → 门连窗" 和实例数
scripts/cad_block_explode.sh explode --contract c.json --source 图.dxf --block 门连窗
```

`--block 原名` 会同时选中**直接引用该块的实例**和**它的动态块变体**——用户眼里它们
就是同一个块。`*D`（标注）、`*T`（表格）、`*Model_Space` 等布局块仍然不收，它们不是
可引用的块定义。

底座低于 0.42.3 时不收录匿名块，契约里就没有这些实例，`--block` 会报错并带上底座的
原始跳过记录；此时只能退化为 `--handle` 指定句柄，或升级底座后重新识图。

炸开时 `*U12` 会被翻译成真名，输出与台账都对得上。**图纸空间**的实例底座仍不覆盖
（它只识模型空间），那部分只能用 `--handle`。

## 循环嵌套兜底

`--depth 0` 表示"炸到底"，但坏图可能 A 引 B、B 又引 A，永远到底不了（实测这种图
3 秒能跑近 3 万轮）。所以 `--depth 0` 有 64 层硬上限，触顶会明确告警"疑似循环嵌套，
已强制停止"，剩下的引用原样保留。正常图纸嵌套远达不到 64 层，不受影响。

## 口径与边界

- **只炸用户点名的块**。默认 `--depth 1`：块内嵌套块保持为块引用，用户改完外层还能再喊一次。
- **契约外句柄只在用户显式给出时接受**：图纸空间实例、旧底座未收录的匿名块，可用
  `--handle` 指定图里任意 INSERT 句柄；但本技能绝不主动扫描去"发现"目标——只按用户给的
  句柄执行，并在台账 `action.user_handle_targets` 里单独记，与契约来源分列。
- 按 AutoCAD EXPLODE 语义补继承：块内 0 层实体继承引用层，BYBLOCK 的颜色/线型/线宽解析为引用值；
  `--keep-original-layer` 可关掉图层继承。
- 属性 ATTRIB 转 TEXT（BURST 语义），标注值不丢。
- 外部参照拒绝炸（块内无几何，炸开等于静默丢图），需先在 CAD 里绑定。
- ACIS 实体（3DSOLID/REGION）与代理对象炸不成图元，只进失败计数，不假装成功。
- 非等比缩放下圆会变成椭圆——这是几何正确，不是画错。
- **图纸空间**：底座只识模型空间，图纸空间的块实例同样只能靠 `--handle`；
  未覆盖统计里单独计数（`result.uncovered_paper_space`），不混进模型空间。
- **几何自检跑不成时会明说**（循环引用/ACIS 等导致包围盒算不出来），
  不会静默当作"自检通过"。
- `--purge-unused` 只清本次炸开产生的孤儿块；标注样式箭头块等非 INSERT 引用受保护。
- 不做合规审查、不替代翻样、不出清单计价。

## 这些选择归你

技能只给开关，不替用户做决定：

| 想要的效果 | 加什么 |
|---|---|
| 只要 DXF（下游用不上 DWG） | `--no-dwg` |
| DWG 要给老版本 CAD 打开 | `--dwg-version R2007`（默认 `ACAD2013`） |
| 大图省掉回读校验 | `--no-dwg-verify`（台账 `output.dwg.verification` 记「未做」，不等于校验通过） |
| 本机不装 ODA | 照常跑，只出 DXF 并说明原因；装好后**同一条命令**自动带出 DWG |
| 连块内嵌套一起炸到底 | `--depth 0`（64 层硬上限防循环嵌套） |
| 不继承引用层，保留块内原图层 | `--keep-original-layer` |

ODA File Converter 不随本技能分发：装不装、装哪个版本、用哪个版本号写出，
都由使用者自己定。本技能只调用本机已装的 ODA，不打包、不代下、不转售；
它按自身许可条款提供，商用场景请按其条款自行确认。

## 已知限制（真实图纸实测）

拿 6 张真实图跑过完整链路（65127–536597 实体，覆盖园林管综、场布总平、钢结构预埋、
装配式结构、内装排版、建筑总图），下面几条是链路本身的边界，不是待修 bug，用之前要知道：

- **DWG 转 DXF 后动态块原名丢失**：转换不写 XDATA，`*U121` 这类实例读不出原名
  （0.54.1 复验：r3 转换后 20 个 `*U` 记录，`dynamic_of` 全为空）。
  `list` 只能显示 `*U121`，`--block 原名` 命中不了，此时改用 `--at` 或 `--handle`。
- **转换损耗因图而异，丢文字影响最大**：同一脚本在不同图上丢的东西不一样——建筑总图丢
  HATCH/SPLINE（142 个），钢结构预埋图丢 **443 个 TEXT**，内装排版图丢 8 个 HATCH。
  炸块本身不受影响（块内多是 LINE/LWPOLYLINE/ARC），但副本会缺这些实体；
  要原件保真就在 CAD 里另存 DXF。
- **块名可能整体乱码**：DWG 转换偶发编码问题，实测一张结构图有 4 个块名含 `\x01`
  控制字符。`list` 会标"名称乱码"，这类只能按句柄或坐标炸。
- **有些图根本没有业务块**：实测一张园林管综图 930 个块引用里 464 个是填充符号
  `_CLOSEDFILLED`、1 个图框，没有可炸对象。`list` 的汇总行会直接体现。
- **块几何展开有上限**：底座单张图最多展开 20 万段（`cad-file-reader` 0.54.1 实测仍如此），
  r4 装配式图实际 345417 段被截断（`truncated=true`，只收 20 万段）。不影响炸块
  （包围盒由 ezdxf 实算），但按 `segments` 统计的下游会少算。
- **图纸空间实例不覆盖**：底座只识模型空间，图纸空间的块只能用 `--handle`。
- **块名不可读时只能按位置选**：真实图里大量 `A$C…`、GUID、纯数字块名，
  用 `--refs-for <块名>` 列出全部实例坐标与句柄，或配合 `--at x,y`。
- **包围盒自检不等于局部精确**：图里有远离原点的杂点时，包围盒会跨上亿单位，
  相对容差被放粗。它只证明"没炸丢东西"。
- **DWG 输出要装 ODA**：默认同时写出 DWG，用的是 ODA File Converter（官方 DXF↔DWG 转换器）。
  没装就只出 DXF 并明确提示，不会拿坏文件充数——实测 libredwg 的 `dxf2dwg` 在真实图上
  写出的是损坏位流（`dwgread` 报 buffer overflow、图层读不出），所以不拿它兜底。
  装上后同一命令自动带出 DWG，版本默认 `ACAD2013`（`--dwg-version` 可改）。
  检测顺序：`ODA_FILE_CONVERTER` 环境变量 → `/Applications/ODAFileConverter*.app`
  → `~/Applications/`，所以装在自定义路径时用环境变量指过去即可。

## 目录

- `scripts/cad_block_explode.py` — 主程序（check / ingest / list / explode）
- `scripts/cad_block_explode.sh` — 薄转发入口
- `scripts/entry_gate.py` — vendored 自 `lis-skill-bus/lib/entry_gate.py` 的只读副本（依赖闸门，勿私改）
- `scripts/self_test.py` / `.sh` — 端到端回归（造图 → 底座识图 → 契约 → 总线 → 炸开 → 校验）
- `docs/contract-and-workflow.md` — 契约字段、链路图、异常处理与排障
- `schemas/explode-contract-v1.schema.json` — 契约结构说明
- `VERIFICATION.md` — 真实图纸实测记录与复跑命令
- `CHANGELOG.md` — 版本变更
- `manifest.json` — 发布元数据（依赖 / 边界 / 平台）
