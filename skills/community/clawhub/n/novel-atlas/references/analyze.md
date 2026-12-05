# 拆书 · 把小说编译成设定地图集

> 本文件是 `novel-atlas` 的「拆书 · 把小说编译成设定地图集」流程，按需读取；公共契约见 `SKILL.md`。

把一本已完结小说编译成一套可查询、可按章截断、可发布的设定地图集：

```text
output/{书名}/data.json         结构化数据
output/{书名}/anomalies.json    疑点索引（规则引擎生成）
output/{书名}/index.html       单文件地图集，双击打开
output/{书名}/project-N/        只看前 N 章的投影副本（project.py 按需生成）
```

核心产物是 `data.json` + 证据链，不是 HTML；HTML 只是投影。

> **长书可考虑用子 agent 并行抽批（需用户明确同意）。** 100 章以上（20+ 批）单线程抽取很慢；用户同意后把批次分组交给 4–8 个子 agent 同时跑，父 agent 只做分派、验收和最终 merge，产物与串行一致。具体做法见「第 3 步」。

***

## 什么时候用

用户给了一个小说文件（.txt / .md / .epub），并且想要：

- 看清人物关系
- 整理设定
- 查询"某人在哪一章出现过"
- 做跨书对比的前置准备

**不适用**：帮用户写小说、续写、改稿、去 AI 味。那些是别的 skill 的事。

***

## 执行流程

按下面的步骤走，**不要跳步，不要自己改流程**。

### 第 0 步 · 前置检查

确认三件事，任何一项不满足就停下来告诉用户：

| 检查项         | 不满足时怎么做              |
| ----------- | -------------------- |
| Python 3.9+ | 提示安装                 |
| 目标文件存在且是文本  | 提示支持的格式              |
| 分析范围明确      | 全书，或指定前 N 章；长书先和用户确认 |

**不需要 API key。** 先跑 `chunk.py` 拿到真实章数与字数，按每批 10 章报告批次数和分析范围；不要估算金额，也不要伪造固定耗时。

### 第 1 步 · 分章

```bash
python "<SKILL_DIR>/scripts/chunk.py" --book "output/{书名}" --src "<文件路径>"
```

纯字符处理，零 LLM 调用。产出 `<书目录>/chapters/ch-0001.txt` … 和 `chunk-meta.json`（四位补零）。

**一本书只有一个目录。** 章节、批次、`data.json`、页面全在 `output/{书名}/` 里，后续每个脚本都只传 `--book "output/{书名}"`，不再拼 `data.json` / `chapters/` / `out/` 的路径：

```
output/{书名}/
├── chapters/ch-0001.txt …   分章原文
├── chunk-meta.json          分章元信息
├── out/batch-01.json …      抽取批次
├── data.json                档案（merge 产出）
└── index.html               单页地图集（build 产出）
```

书目录不存在会自动创建；`--book` 传成文件（如 `data.json`）会直接报错并给出正确写法。

支持 7 种章节模式自动探测：`第X卷 第Y章` / `第X章` / `第X节` / `第X卷` / `一、` / `1.` / `Chapter 1`，全都不中时按字数兜底。

**输入格式**：`.txt`（utf-8 / GBK / Big5 / utf-16 自动探测）、`.md`（`## 第X章` 这类标题也能认）、`.epub`（按 OPF spine 顺序读正文，带 DRM 的会明确报错）。三个都直接给路径即可，不用预转换。

如果识别出的章数、写出章数或字数明显不对（比如整本只切出 1 章，或输出「写出章节 0」），停下来问用户章节格式或确认 `--min-chars`，**不要猜**。

三个已知边界，遇到时如实说明而不是当故障：

- **不足 3 章的文件**会走固定字数兜底（3000 字一块），因为章号递增率无从判断。短篇/单篇属正常情况。
- **全本没有章节标题**（通篇混排）也走兜底，此时 `chapters` 是等长切片，伏笔的章号定位只能精确到切片。
- **低于 `--min-chars`（默认 300）的章会被直接丢弃**：不合并、不补位，章号保留原编号（可能出现 `ch-0001`、`ch-0003`），`chunk-meta.json` 的 `chapters_found` 与 `chapters_written` 会对不上，**退出码仍是 0**。终端会逐条列出被丢的章号与字数，`chunk-meta.json` 的 `skipped_chapters` 存完整清单。短章、样书或短篇加 `--min-chars 0`。

### 第 2 步 · 定境界体系（抽取之前，整本只做一次）

```bash
python "<SKILL_DIR>/scripts/realms.py" --book "output/{书名}" write
```

**必须在分批抽取之前跑。** 10 章一批的视角看不到全书体系，各批各自编号，合并后必然错乱：实测某本书的前 100 章时，10 个批次里 9 个 `realms` 为空，剩下 1 个把「筑基」排成 `order:1`——把筑基排成了最低境界。这是一次个案，不是每本书的预期表现，但它说明逐批编号不可靠。先有权威表，每批的 `power_history` 才有同一个 `realm` id 可用。

`write` 直接写出可用的 `realms.json`（不是需要人再转一手的候选）：

- `order` 按**常见境界序列**排（炼气 → 筑基 → 结丹 → 元婴…），**不按首现章**：多数书的境界词第 1 章就全出现了（「传说中化神期的老怪」），按首现排会把化神排到第一位。
- `id` 自动生成 `r_01` … `r_NN`，抽取时 `power_history.realm` 直接用这些 id。
- 同义写法合并：`炼气`/`练气`、`结丹`/`金丹` 同时出现时只留权重高的一条，不会凭空多出一级。
- `stages` 留空——不同书的分层方式不同，强行填等于给出看似权威的错误。要分层就看 `realms.candidate.json` 的 `layer_max` 手补。扫描会排除「引气入体」「引气入丹田」这类动作短语；如果本书确实把「引气」当境界用（「引气期」「引气三层」），它仍会被收进来。
- `desc` 与 `power_history` 也留空：前者得读原文写，后者要回原文核。

两个文件的分工：`realms.json` 是 merge 读的权威体系；`realms.candidate.json` 是扫描统计（每个境界词的出现次数、首现章、命中句、功法层数上限），用来核对自动排序对不对。

**总述点名的境界都要留下。** `realms.py write` 会把扫描到的境界词全部写进 `realms.json`；人工核对时不要因为「前 N 章没有具名修士」删掉其中几级——境界体系是世界设定，`power_history` 里暂时没人引用不代表它不存在。只有同义写法（炼气/练气、结丹/金丹）才合并。`write` 写出的 `stages` 为空；人工核对时只在原文写出分层时填，没写就留空：给元婴硬填「初期 / 中期 / 后期」，评测会记成臆造。

**已存在 `realms.json` 时不覆盖**（人工改过的不能被扫描结果盖掉），要按本次扫描重建加 `--force`。

**没命中境界词的书写「未生成」，不产出文件**——都市 / 悬疑 / 短篇常见，直接往下抽，不要为凑结构硬造境界，`realms` 保持空数组即可。

只想看扫描结果不写文件用 `scan`（不带子命令等同 `scan`）；写好之后要校验结构与 order 用 `check realms.json`（相对路径先在书目录里找）。

### 第 3 步 · 原生分批抽取

由当前执行 agent 直接抽取，不调用外部模型 API。

- **写每批之前先取权威目录**：`python "<SKILL_DIR>/scripts/catalog.py" --book "output/{书名}" --before batch-XX --out catalog.md`。它从已写批次做 dry-run merge，给出 merge 将会采用的实体 id / 正名 / 别名、未回收伏笔与境界体系；把输出的三节填进 `batch_template.md` 的 `{{REALMS}}` / `{{CATALOG}}` / `{{OPEN_FORESHADOWS}}`，后续批次必须复用这些 id。长书要并行时，先串行写第 1 批，再冻结目录分派其余批次，不要每个子 agent 各取一份
- 每批 10 章，只读 `chapters/ch-XXXX.txt` 的当前批次（四位补零），按 `<SKILL_DIR>/scripts/batch_template.md` 的模板写成 `out/batch-XX.json`
- 写完立刻自检：`python "<SKILL_DIR>/scripts/lint_batch.py" --book "output/{书名}" --batch batch-XX`（批次名即可，章节目录与 `chunk-meta.json` 由书目录自动找到），错误必须当场修，非零退出码表示不可用；所有批次写完后用 `--all` 代替 `--batch batch-XX` 可一次复查全部批次。证据坐标与 quote 也在这里查（与 `validate.py` 同一套规则），不用等合并后的校验；`merge.py` 合并前会再复查一遍，有 error 直接拒绝合并。失败会自动追加到 `out/failures.jsonl`（`--no-log` 关闭），用 `failures.py --book "output/{书名}" stats` 看错误码分布——同一错误码反复出现在多个批次，说明该改 `batch_template.md` 而不是逐批手修
- 批次的实体 id 先按本批命名，合并阶段统一由 `merge.py` 做正名/别名归并和 id 重映射
- **`places` 必须带 `level`（1–4）与 `branch`（`continent` / `ocean` / `realm`）**，判定口径见 `references/place-taxonomy.md`。这两个字段 merge 不会生成、也不会推导：整批漏写，地点志会退化成平铺、地图分层只剩骨架，而 `validate.py` 只给一条聚合警告。`lint_batch.py` 会为每个缺字段的地点打 warning，当场补
- 已存在且章号完全对得上的批次直接跳过，支持断点续跑
- 写到批次文件后丢弃原文，**不要一次把整本书塞进上下文**
- 不写 `batch-XX.failed.json` 之类的失败留证文件；如果一批反复写不对，标记该批未完成并在最后报告
- 续跑先看 `out/batch-*.json` 实际有哪些批次（文件名即批次号，`lint_batch.py --all` 能一次性报出缺章与坏批）。`progress.json` 由 `merge.py` 写，**首次合并之前没有这个文件**，别拿它当抽取阶段的进度来源

**建议：长书用子 agent 并行抽批（需用户明确同意，主 agent 不得自行委派）**

每批 10 章是**正确性边界**，不是并发边界。章数多时（100 章 / 20 批以上），经用户同意后把批次分给多个子 agent 并行抽取，产物与串行完全一致——merge 会统一 id 和别名。

- **一批只有一个写者。** 每个 `batch-XX.json` 只能由一个子 agent 写，避免并发覆盖；分派前先列出批次表。
- **prompt 必须自包含。** 给子 agent 的指令带上：`<SKILL_DIR>` 绝对路径、批次号与章节范围、`scripts/batch_template.md` 路径、输出路径、JSON 自检要求，以及「只读本批章节、不要读其他批次、不要调用外部 API」。
- **并行度 4–8。** 按机器和额度调，不要一章开一个 agent；子 agent 之间不共享上下文，命名不一致属正常，交给 merge 归并。
- **父 agent 只做四件事。** 拆批次表并分派 → 逐批验收（JSON 可解析、章号齐全）→ 汇总进度并重跑失败批次 → 单点执行第 4 步 merge，不要并行 merge。
- **子 agent 同样受硬性约束。** 只读当前批次的 `chapters/`，写完落盘就丢弃原文；整本塞进子 agent 的上下文等于没拆。

没有子 agent 能力时按原样串行即可，流程和产物不变，只是慢一些。

`merge.py` 会自动固定 `meta.model=manual`、`meta.cost_cny=0`，不需要额外参数。

### 第 4 步 · 合并

```bash
python "<SKILL_DIR>/scripts/merge.py" --book "output/{书名}" --genre 仙侠 --platform 起点
```

**一次就够。** `merge.py` 会自己读第 2 步写的 `<book>/realms.json`，把体系注入并把 `power_history` 应用到实体上。

`merge.py` 做四件事：正名 + 别名归并（别名↔别名共用一个也并簇；被合并掉的正名进 `aliases`）、关系重映射、伏笔去重与 id 唯一化、按派生规则重算 `status`。合并前会逐批复查 lint，有 error 直接拒绝；目录里若有 `mentions.json` / `spatial.json`，提及轨迹、地点和示意坐标也会一并并入。

误并/漏并可写书目录下的 `merge_overrides.json`（merge 先读）：

```json
{"merge":[["e_a","e_b"]],"split":{"e_x":["e_y"]},"canonical":{"e_cluster":"e_wanted"}}
```

主记录默认按「出现频次 > 首现章早」选，`canonical` 可覆盖。每次 merge 还会写 `progress.json`。

**别名撞上他人正名时不并簇。** 某个实体的 `aliases` 里出现另一个独立实体的正名（A 的别名写着 B 的正名）时，merge 不再顺着别名把 A 并进 B。这类归并在长书上会把无关人物整片吸进主角，且被吸掉的角色再也不会单独成条。默认改为记冲突、两条保持独立：终端打印前几条，`merge-log.json` 的 `summary.alias_name_conflicts` 给总数、`alias_conflicts` 给全部明细。确实是同一个人的，在 `merge_overrides.json` 的 `merge` 里显式写一对即可并簇；目标条目本身没有 `desc`、或 `desc` 里点名了 owner（如「外人眼中的韩立」）这类明显的别名桶，仍按原逻辑自动并簇。

**外貌类泛称不进别名索引。** 「巨汉」「黑脸汉子」「锦衣中年修士」这种「修饰 + 人称」的复合写法不该成为把两个人连起来的边：两个无关角色各自都有「巨汉」作别名时，会在别名层串成一条链被一起合并。这类写法默认视为泛称，不参与别名并簇。

书目录下若有可选的 `spatial.json`（`meta` / `places` / `spatial_relations`，及可选 `map_layout`，字段见 `references/schema-spatial.md`），merge 会把其中 data.json 没有的地点 id 追加进 `places`（已存在则报冲突并跳过），`spatial_relations` 与 `map_layout` 原样挂到 data.json 顶层并校验引用的地点 id；没有该文件时，data.json 的 `spatial_relations` 为 `[]`，`map_layout` 缺失则 2D 回退拓扑。

境界体系在这里不需要再处理——第 2 步的 `realms.json` 已经生效。合并输出里会有一行 `境界体系 N 级（来自 realms.json）`，数字对不上就是体系没写进去，先看那一步的提示再重跑。

书名 / 作者 / 题材 / 平台 / 状态写在书目录的 `meta.json`：第一次 merge 传的标注会落盘，之后重跑省略它们也不会被重置。要改就在命令行传一次，值会写回 `meta.json`；`data.json.meta` 每次都按「命令行 > `meta.json` > 默认」重算。合并输出里的「状态 …（来自 meta.json）」标明这次用的是哪来的值。

`--status` 默认「完结」：连载中的书第一次 merge 带 `--status 连载中`（或直接写进 `meta.json`）；都不给时终端会提示这是默认值，页头也会显示「完结」。

### 第 5 步 · 提及追踪（决定超期判得准不准）

```bash
python "<SKILL_DIR>/scripts/mentions.py" --book "output/{书名}" apply
```

这一步补 `last_mention_ch`：回全文找每条伏笔的指纹词最后一次出现在第几章。

**为什么必要**：只按「埋了多少章」判超期会大面积误报。第 7 章埋、第 196 章还在提的主线伏笔不该报警，第 20 章埋、第 73 章后再没提的才该。实测同一本书，只用埋设跨度判出 37 条超期，加上沉默时长后是 23 条，且剩下的是真问题。

指纹词的挑法：`mentions.py` 会从伏笔描述里取**出现的实体名**，按稀有度过滤掉「韩立」这类满篇都有的名字，留 1–3 个只在少数章节出现的（如「抽髓丸」「眨眼剑谱」），并把结果**覆盖写回** `foreshadows[].keywords`。批次里手填的 `keywords` 不会被采用，只当抽取阶段的参考；描述里没有任何实体名时这条伏笔追不到，`last_mention_ch` 不写，判定退回埋设章，偏保守。

`apply` 会直接写回 `data.json` 并重算 `status`，不用再跑一次 merge；只想看统计用 `report`，只反查地点首现章用 `places`。

### 地图视图（交给 `references/map.md`）

地图渲染单独放在 `references/map.md`。拆书阶段只负责生成合法的 `spatial_relations` 与 `map_layout`，不要在这里维护视觉参数、素材清单或标签字号。

- `spatial_relations` 的方向/距离/包含必须有原文证据，不得编造；没有原文句子就留空。
- `map_layout` 的字段规则（`mode` / `canvas` / `regions` / `nodes` / `terrain` / `routes` / `time_slices` / `atlas` / `stamps`）见 `references/schema-spatial.md`。
- 示意 2D 的坐标可以随机/自动摆放，但只要求尊重 `places.parent` 包含关系；不写回 `places`、不当证据展示、不显示比例尺/经纬度，「旁边」「一天路程」不得折算成里数或像素。
- 地图的 atlas 配置、清单资产 + 9 类代码/SVG 分工、层筛选、缩放 LOD、构建与浏览器验收，一律读 `references/map.md`；渲染规则以 `references/web-contract.md` 为准。

### 第 6 步 · 校验

```bash
python "<SKILL_DIR>/scripts/validate.py" --book "output/{书名}"
python "<SKILL_DIR>/scripts/validate.py" --book "output/{书名}" --first-ch   # 有 chapters/ 时
```

校验失败只报告具体哪条不合法，**不要自行"修一下"**。空间关系与地图的校验规则见 `references/schema-spatial.md` 的「validate 空间规则」「validate 地图规则」。

`--first-ch` 用 `chapters/` 原文反查每个地点的实际首现章，与 `first_ch` 不一致的进「首现」警告（实测一本 800 章的书能翻出几十条，多数是把「建立条目章」当成了首现章）。逐条核对后回写 `first_ch`，不要整批替换。

「证据」类错误/警告说明证据不可用：坐标写法不是 `chN` / `chN:pM`、章号越界、段落号超过该章段数、`quote` 为空/超 120 字/含换行，或 `quote` 在该章原文里找不到。关系与伏笔的证据都必须是 `{coordinate, quote}`（伏笔可为 `null`）；只写坐标会被直接判错。这些要回原文修，不能改校验规则绕过。

### 第 7 步 · 地点层级审计（agent 主导）

`validate` 只能判 `parent` 结构是否合法，判不了地理关系对不对。这一步由 agent 读简介和原文来判断，脚本只负责把事实和线索摊开：

```bash
python "<SKILL_DIR>/scripts/place_levels.py" --book "output/{书名}" audit --report "output/{书名}/place-audit.md"
python "<SKILL_DIR>/scripts/place_levels.py" --book "output/{书名}" check
```

`audit` 给三样东西：

- **根节点**：只有大陆 / 海域 / 界面 / 独立异空间可以当 L1。国家、岛屿、坊市、宗门、洞府、石室出现在根上，基本就是缺父级。
- **结构问题**：断链、缺层级、跳级、层级倒挂、分支不一致、L4 结构当根。
- **简介线索**：脚本扫 `desc`，把提到的其他地点、语气（包含 / 邻近）和当前父级一起列出来。「包含」语气是较可能线索，「邻接 / 方向参考」通常不是父级。脚本不判定、不写回。

逐条判断要回原文，不要只信简介：

1. 简介写「X 内 / X 中 / X 上 / 位于 X / 属于 X」→ X 可能是地理父级。
2. 简介写「X 附近 / 与 X 交界 / 相邻 / 隔 X / 通往 X」→ 邻居、方向或连接关系，不是父级。
3. 父级 `level` 必须 ≤ 子级，且最多差 1；同级嵌套要有明确包含关系（宗门下堂口、岛上城池、秘境分区）。
4. `attrs.所属` 是政治 / 势力归属，不是地理父级；势力有驻地地点时挂驻地，不挂实体 id。
5. 简介里提到但原文没写的，以原文为准；简介可能只是在说邻国、邻接或势力范围。
6. 首现倒挂（父级 `first_ch` 晚于子级）多数是父级地名出现得晚，回原文确认，不要为了让顺序好看改错章。

确认后改**批次 JSON** 的 `parent` / `level` / `branch`（不是只改 `data.json`，`merge` 会从批次重建），再按 `merge → place_levels write → audit → validate` 重跑。拿不准的保持现状，在 `place-audit.md` 里记一句为什么不动。

`audit` 的退出码只反映结构问题；简介线索是给 agent 判断的，不会因为没改而失败。`place_levels.py ... check` 才是出图前的硬门槛：退出码 1 表示有地点定不了级（缺父级容器、父级自己也缺，或把宗门 / 洞府 / 殿阁写成了 L1 根）。要一次补掉能确定的部分就把子命令换成 `write`（只写结构上无争议的推导，拿不准的留空并列进 `--report` 的清单），别为了让校验通过给地点硬凑深度。缺 `parent` 但 `attrs` 写了所属势力时，`write` 会查该势力在 `entities` 里的驻地（`驻地` / `山门` / `所在地`），驻地在 `places` 里就把父级回挂过去——势力可以同时是组织和地点，但 `parent` 只写地点 id。不带子命令时默认 `check`，只读。

### 第 8 步 · 构建视图

```bash
python "<SKILL_DIR>/scripts/build.py" --book "output/{书名}"
```

把 `data.json` 内嵌进 `template/viewer.html`，再内联 `template/viewer.js` 与样式，产出单文件 `index.html`（名字固定，不传 `--name`）。仓库把渲染模块平铺在 `template/*.js`，构建时按文件名拼成 `template/viewer.js`；安装包里是合并后的单文件。
构建前会自动跑一次 `validate.py`，有错误会拒绝出图；确实需要临时预览才加 `--skip-validate`。
默认就是单文件（数据与素材都内嵌）。要站点形态用 `--delivery assets`（素材走 `assets/`）或 `--delivery link`（数据另存 `data.js`）。
同目录若残留旧的 `atlas.html`，构建只提示不删除——确认新页面没问题后自行删掉即可。
`merge.py` 会同时生成 `merge-log.json`，记录实体归并簇、别名依据、输入/输出数量，便于回查。

### 第 9 步 · 疑点索引与截断副本

```bash
python "<SKILL_DIR>/scripts/anomalies.py" --book "output/{书名}"
python "<SKILL_DIR>/scripts/project.py" --book "output/{书名}" --cutoff 50
```

- `anomalies.json` 只产疑点，不给改稿建议；每条必须有 `evidence`，没有证据不进入索引；`rule_error` 这类规则自身报错可例外。
- **只看前 N 章的一等入口**：`project.py --cutoff 50`（默认产出 `output/{书名}/project-50/`）。它一次完成文本安全投影、地点祖先闭包、`coverage` 重算和 `validate`；`--text strict` 会隐藏全书视角简介。产物是 `data.json`，可直接喂给 `build.py` 出单页地图集。不要再手写 build-50.py。
- 页面自带的进度条只是浏览器内投影，完整数据仍在文件里；要真正只发布前 N 章，必须用 `project.py` 生成冻结副本再分发。
- 疑点报告在已分析 < 100 章时会写 `disabled_reason`（阈值 50 章 > 最长沉默），首页横幅会提示「0 条不等于没问题」。
- 疑点复核交给 `references/audit.md`，不要在 analyze 里做“已修/误报”工作流。

***

## 参数（以脚本实际支持为准）

所有脚本用同一个 `--book "<书目录>"` 指书；`--out` 一律是**目录**，默认由书目录推导。

- `chunk.py --book "<书目录>" --src <原文>`：`--limit N`（`--range ch1-chN` 的简写）、`--range ch1-ch50`（两者不能同时用）、`--min-chars 300`、`--mode <模式名>`、`--quiet`。
- `lint_batch.py --book "<书目录>" --batch <批次名|路径>`：单批校验，输出 error/warning，退出码 1 表示必须修；失败会记进 `out/failures.jsonl`。
- `failures.py --book "<书目录>" stats|list|export`：读失败台账，按错误码给出「记录数 / 不同问题数」，并列出低置信断言（`export` 产出按码分组的 markdown 清单）。
- `merge.py --book "<书目录>"`：`--title`、`--author`、`--genre`、`--platform`、`--status`、`--elapsed`、`--allow-lint-errors`（批次自检有 error 也强行合并，不推荐）。前五项可省略，默认读 `<book>/meta.json`；命令行传了就覆盖并写回。
- `realms.py --book "<书目录>" [scan|write|check]`：不写子命令 = `scan` 只打印报告；`write` 写出可用的 `realms.json`（已存在则跳过，`--force` 按本次扫描重建）与 `realms.candidate.json` 扫描统计；`check <体系文件>` 校验结构与 order（缺 `data.json` 时只校验体系文件）。
- `mentions.py --book "<书目录>" [scan|report|apply|places]`：默认 `scan`；`report` 加打印统计（`--min-silent` 默认 50）；`apply` 写回 `last_mention_ch`；`places` 反查地点首现章。
- `place_levels.py --book "<书目录>" [check|write|audit]`：默认 `check`（有地点定不了级退出码 1）、`write`（写回可确定的推导）、`audit`（只读辅助审计：导出根节点、结构问题与简介线索，交 agent 判断）；前两者通用 `--report <md>`（逐条推导清单，供复核）、`--quiet`，`audit` 也接受 `--report <md>` / `--quiet`。
- `anomalies.py --book "<书目录>"`：`--out <目录>`（默认书目录）、`--live`、`--cutoff`、`--list`。
- `project.py --book "<书目录>" --cutoff N`：`--out <目录>`（默认 `<book>/project-N`）、`--text safe|strict|raw`（默认 safe）、`--name`、`--skip-validate`。
- `build.py --book "<书目录>"`：`--out <目录>`（默认书目录）、`--delivery single|assets|link`（默认 single）、`--template`、`--with-anomalies`、`--strict`、`--skip-validate`。`--name` 仅用于另存副本；发布入口固定 `index.html`，不要用它改入口名。

**批次边界与续跑不是脚本参数**：每批约 10 章、已完成批次跳过，属于执行 agent 的工作方式——读 `progress.json`（由 merge 生成）决定从哪批继续。不要把不存在的 `--batch-size` / `--resume` 传给脚本，会报 `unrecognized arguments`。

***

## 硬性约束

1. **不要把整本原文塞进上下文。** 抽取由执行 agent 按批（约 10 章）读取 `chapters/` 下的单章文件，写完批次 JSON 就丢弃原文。哪怕用户要求“你先读一遍整本”，也拒绝并解释：百万字读不进上下文，分批才可靠。
2. **不要内嵌原文到产物。** `index.html` 只含结构化数据，原文用坐标引用（`ch03:p12`）。
3. **不要跳过校验。** 数据不合法时 viewer 会崩，用户只会看到白屏。
4. **不要自己编造人物关系。** 抽取不到就留空，宁可图谱稀疏，也不要幻觉。
5. **证据方位不编造；示意 2D 可随机摆放。** `spatial_relations` 只吃带原文证据的 `direction` / `distance` / `contain` / `adjacent`；没有原文句子就留空，证据不足的层留在拓扑。`map_layout` 只表达 `places.parent` 包含关系，原文没写方位时可以随机/自动摆放，但必须避开建筑 stamp、题签和其他节点标签；示意坐标不写回 `places`，也不当成证据坐标展示。

***

## 失败处理

| 情况          | 处理                            |
| ----------- | ----------------------------- |
| 分章数明显错误     | 停下问用户章节格式                     |
| 有短章被丢弃      | 看终端列出的章号，确认是否为原文真有短章；是就 `--min-chars 0` 重跑 |
| 单批 JSON 不合法 | 重写该批；连续失败则标记未完成，最后报告"共 N 批失败" |
| 别名消解召回率低    | 报告给用户，人工补 aliases 后重跑 merge   |
| 两个角色被并成一条   | 查两侧是否共用职务/外貌/姓氏描述别名（大长老、老怪物、冷艳女子、文姓青年等）：这类别名已不参与并簇；同批次共现的记录也不会被别名连起来。若仍被并，多为正名完全相同，`split` 拆不开，需改名或用限定名区分。重跑后看 `merge-log.json` 的 `realm_conflicts` 是否还剩两套修为值 |
| 境界顺序不对      | 对照 `realms.candidate.json` 的权重与命中句改 `realms.json` 的 order（必须从 1 连续递增），改完重跑 merge |
| 中途中断        | 已完成批次保留，重跑只补缺失/未完成批次          |
| 校验失败        | 报告具体字段，不自行修改                  |

***

## 已知限制（要主动告知用户）

- 超长篇的耗时取决于执行 agent、机器和章节长度，不提供固定分钟数
- 别名消解在人物超过 500 个时准确率会下降
- 古文 / 半文言作品的实体抽取质量明显低于现代白话
- 第一版不支持 epub 里的图片和注释
- 只拆部分章节时，超期阈值按已拆章数算（不是全书），沉默时长也只统计到已拆章为止
- 约 20% 的伏笔描述匹配不到实体名，退化成按埋设章判定，会偏保守

***

