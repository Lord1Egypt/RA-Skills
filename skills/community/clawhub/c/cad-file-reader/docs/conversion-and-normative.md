# cad-file-reader 转换与规范辅助命令

> 从 `SKILL.md` 外移，内容保持原样。触发条件：需要 DWG→DXF 转换、批量转换，或要做说明/构件规则/规范图集初解时读取本文件。

## DWG 转 DXF

```python3 scripts/run_cad.py convert_dwg 图纸.dwg --out 图纸.dxf
python3 scripts/run_cad.py convert_dwg 图纸目录 --recursive --out 输出目录
```

默认输出已存在不覆盖；大文件有 200MB 入口闸和内存看门狗，必要时才显式放开。

## 天正(TCH)图纸

天正把墙、门窗、房间面积、坐标、标高、图框存成自定义对象（`TCH_*` / `TDb*`），落到 DWG 里是
`ACAD_PROXY_ENTITY`。**普通解析器（含内置 ezdwg 直读）会不报错地整类丢弃它们**：图层数、文字数
看着正常，图上几百个标高/坐标标注却像不存在。所以天正图要单独判、单独读。

```bash
# 判定 + 类清单 + 代理段标注（DWG 会自动在副本上用 ODA 转 DXF）
python3 scripts/run_cad.py cad_tch 图纸.dwg --out 输出目录

# 只要判定，不转换（毫秒级）
python3 scripts/run_cad.py cad_tch 图纸.dwg --probe-only

# 图纸本来就是 DXF（例如出图方已图形导出过）
python3 scripts/run_cad.py cad_tch 图纸.dxf --no-convert
```

### 怎么判

| 输入 | 判据 | 成本 |
|---|---|---|
| DWG | `doc.graph().objects` 里 `type_name` 以 `TCH` 开头的对象数（`entities` 里根本没有它们） | 一次全量解码 |
| DXF | `CLASSES` 段注册的 `TCH_*` 类 + `ACAD_PROXY_ENTITY` 个数 | 一次流式扫描 |

`cad_scan` 里再套一道便宜闸门：图层出现 `PUB_TEXT` / `DIM_COOR` / `DIM_ELEV` / `DIM_SYMB` /
`tk-*` 这类天正默认图层才做上面那步，普通图不额外付成本。命中后**强制走 ODA**——
LibreDWG(`dwg2dxf`) 会丢代理对象，天正图不能用它。

### 能读到什么

- **数字型标注**：标高（`0.00&164.35` 是天正相对&绝对双行）、坡度/比例（`i=1.35`、`1:1000`）、
  尺寸数字。来自代理图形(311)与代理数据(310)里的 UTF-16LE 串。
- **部分中文长句**：如 `地下车库范围线`、`可规划建设用地范围线`、`河道蓝线`。真伪靠「本图普通
  文字词表」判别——错位解码会把随机字节解成生僻字（`乄识`/`仩捁鷩`），词表重合度不足 60% 就不报。

### 读不到什么（不推算、不脑补）

| 缺什么 | 为什么 | 怎么办 |
|---|---|---|
| 房间面积、建筑面积 | 天正算的属性，代理段无明文 | 出图方「图形导出」或给指标表 |
| 坐标标注的 `X=` `Y=` | 由标注点实时算出，代理段无值 | 同上；或用 `cad_coords` 读图上另画的坐标表 |
| 墙厚、门窗型号、构件轮廓 | 是天正参数 + 代理图形，无构件语义 | 必须「图形导出」成 T3/纯 CAD DXF |
| 中文说明段落 | 长文字多在代理段之外（实测 577 个代理对象里中文命中集中在 `DIM_LEAD`） | 「图形导出」 |

### ODA 是不是必须的？（实测回答）

不是"必须"，但要分清哪一步真的只能靠它。在同一张天正总平面图（577 个天正对象）上逐条验证：

| 能力 | 不用 ODA | 说明 |
|---|---|---|
| 判定是不是天正图 | ✅ 可以 | ezdwg 读 DWG 对象表，`graph().objects` 的 `type_name` 就是真类名，一次全量解码 6 秒 |
| 清点各类对象数量 | ✅ 可以 | 同上，578 个对象 / 11 类 |
| 坡度类标注（`i=3.64%`） | ⚠️ 部分可以 | LibreDWG `dwgread -O JSON` 会把天正对象输出成 `UNKNOWN_ENT` 并保留 `unknown_bits` 原始位；位解码后能取出 23 条（22 条坡度 + 1 条比例） |
| 标高 / 中文标注（103 条） | ❌ 不行 | 主力标注存在 DWG 的 proxy graphics 里，LibreDWG 根本没读出来（它只给"对象专有位"，不给代理图形段）；DWG 里中文虽是明文 UTF-16（`地下车库范围线` 能搜到），但**取不到"哪条文字属于哪个对象、哪个图层"** |
| 墙厚 / 门窗型号 / 房间面积 | ❌ 不行 | 且 ODA 也不行——那是天正的 TDb 语义，要先做完整反序列化，且随版本变 |

所以自研的边界是"**能认、能数、能读一小部分**"，差在代理图形段的完整解码。那条路等于重写半个 ODA（DWG R2010 对象数据页解压 + 位流解码 + AcGi 流解释），收益却只覆盖"把标注取出来"这一件事，因此没做。

**结论**：需要读图上标注/坐标时用 ODA（本技能会自动装）；只想知道"这是不是天正图、各类有多少"时完全不需要它。

### 两个实测坑

1. **ODA 审计**：天正图常有「块记录名为空」，关审计时 ODA 会在写文件阶段中止，留下一个几十 MB
   却没有 `EOF` 的 DXF（`Empty Record name: <AcDbBlockReference> (295)`）。本技能改为「关审计
   快跑 → 写不完再开审计重来」，并在 note 里标出可能多出的 `$TD_AUDIT_GENERATED_*` 假图层。
2. **半个字节错位**：代理段二进制开头常错半个字节，直接按 UTF-16LE 解全是乱码。要 4 个偏移各解
   一次：纯数字按 ASCII 打分选偏移，含中文时把词表重合度加权计入。

## 说明、规范与图集辅助

```bash
# 1. 抽取说明文字、标注和图纸参数
python3 scripts/run_cad.py cad_scan 图纸.dwg --with-mtext --with-geom \
  --detail-json 图纸详情.json --format json -o 图纸扫描

# 2. 解读构件规则、引用目录和缺失输入
python3 scripts/run_cad.py cad_interpret --scan 图纸扫描.json --detail 图纸详情.json \
  --rules rules --format all -o 图纸解读

# 3. 定位规范/图集元数据、版本风险、参数冲突和资料入口
python3 scripts/run_cad.py cad_normative --scan 图纸扫描.json --detail 图纸详情.json \
  --rules rules --format all -o 规范辅助
```

规范辅助输出：已索引/未索引编号、现行/旧版/待确认状态、知识库相对路径或在线入口、缺少的设计输入、多参数冲突。`rules/standards.json`只保存编号、名称、专业、状态和资料入口元数据；条文适用性以图纸指定版本和授权全文为准。

### 参数级合规核对（2026-12-17 新增）

`cad_normative` 只做元数据定位、不出结论；`cad_compliance_check` 才做**参数与限值的机器核对**（用户已授权可以判定）。二者边界不同，别混用。

```bash
# 输入 JSON：context=判定上下文，measured=图面读到的参数候选（带 evidence）
python3 scripts/run_cad.py cad_compliance_check --input 参数.json \
  --rules rules --format all -o 合规核对
```

输入 JSON 结构：
```json
{
  "context": {"建筑类别A": "高层(一、二级)", "建筑类别B": "高层(一、二级)"},
  "measured": {"fire_separation": [{"value_m": 12,
    "evidence": [{"text": "1#与2#间距12000", "page": 1, "x": 120.5, "y": 88.0}]}]}
}
```

四种判定（`cad-compliance-check/v1`，`final_compliance=false`）：
- `pass` / `fail_candidate`：上下文齐备，图面值与限值表比对的结果。`fail_candidate` 是疑似不符，不是审定不合格。
- `needs_input`：缺判定上下文（耐火等级、建筑高度、环境类别、构件类型等）或缺图面值时输出，**不硬判**——这是防止"没输入却给结论"的诚实闸门。
- `needs_source`：限值条目缺可核实出处时，**禁止参与判定**。

限值库 `rules/compliance_limits.json`：每条限值带 `standard`/`clause`/`source_url`/`retrieved`，无出处不得入库。当前种子（2026-12-17 公开检索、政府站点交叉核对）：
- GB 50016-2014(2018版) 表5.2.2 民用建筑防火间距（强条）；
- GB 55037-2022 3.3.1 建筑高度>100m 通用规范底线；
- GB 50010-2010(2015版) 表8.2.1 混凝土保护层最小厚度。

**边界**：图面间距常需按外墙构造、耐火等级、折减条件修正，工具不自动折减；电池舱防火间距等未在公开检索取得可核对条文的，`needs_source_examples` 已列明，不得拿 `clearance.json` 的参考值当合规限值。本结果不替代施工图审查/消防设计审查/审图机构结论。
