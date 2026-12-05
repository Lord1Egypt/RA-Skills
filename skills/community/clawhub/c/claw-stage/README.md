# 施工工期编排 · gongqi-bianpai

给一个开工日期、一份合同工期、一张图纸（或一堆工程量），排出**能考核、能交底、能对外报**的四级进度计划，并出图、出表、出网络图。

反过来也能用：把任何一张见过的计划表（Excel 横道、品茗 `.spt`、MS Project、Word 周计划、图片扫描件）读进来，转成你要的类型。

---

## 一、它能干什么

| 你要的 | 它给的 |
|---|---|
| 排总进度计划 | 按合同工期倒排 / 按开工日正排，自动卡节假日、卡规范间歇、卡资源上限 |
| 出横道图 | Excel 原生横道（条件格式 / 堆积条形 / 字符条三种做法）、Word 表格版 |
| 出网络图 | 双代号时标网络图（斑马式）、单代号、前锋线、资源直方图；六参数与关键线路自动算 |
| 四级计划 | 总 / 年 / 月 / 周 + 日报，`--format` 一键切换 |
| 计划体检 | 逻辑断裂、日期越界、资源超载、预警分级（1/2/3 级） |
| 剩余工程收尾 | 销项跟踪表、剩余工作量台账、按验收区段切分 |
| 换格式 | 横道↔网络↔表格↔MSPDI XML↔CSV，跨格式一致性校核 |
| 任意起点 | 主体已封顶、只排剩下的、从二次结构开始——`--from` 指定工序即可 |

覆盖 13 类业态（办公、住宅、医疗、厂房、文化、超高层、会展、酒店、商业、体育、学校、场馆等）的节点模块。

---

## 二、安装

```bash
# SkillHub
skillhub install gongqi-bianpai --namespace <你的命名空间>

# ClawHub
clawhub install gongqi-bianpai

# 或手动放进技能目录
git clone <本仓库> ~/.workbuddy/skills/gongqi-bianpai
```

依赖：Python 3.9+。核心功能零第三方依赖；生成 Excel 需 `openpyxl`，生成 Word 需 `python-docx`，图片横道图 OCR 需 `Pillow` + `numpy`。见 `requirements.txt`。

---

## 三、三条命令上手

```bash
# 1) 从配置排出总计划，出 Excel + 网络图
python3 scripts/plan_engine.py 项目配置.json -o 总计划.xlsx --svg 网络图.svg

# 2) 把别人给的 Excel 横道读进来
python3 scripts/import_plan.py 别人给的.xlsx -o 台账.json --preview

# 3) 计划体检：按竣工日倒推，看越界与逻辑
python3 scripts/check_plan.py 台账.xlsx --finish-date 2027-06-30 -o 体检.xlsx
```

配置怎么写、字段含义、最小可用示例，见 `references/自定义骨架与任意输入.md`。

---

## 四、目录结构

```
SKILL.md              技能主文档（触发词、路由表、红线）
CHANGELOG.md          变更记录
KNOWN-ISSUES.md       已知缺口（19 条，逐条写明"不做什么"）
VERSION               版本号
scripts/              40 个脚本
references/           28 份方法文档（算法、口径、表式、规范）
assets/               13 类业态节点模块 + 工效/日历/参数
```

---

## 五、边界（它明确不做的事）

1. **`.mpp` 不硬扒**——MS Project 二进制结构不公开，只给体检报告与三条可行路径（另存 XML / ProjectLibre / MPXJ），不产出假任务表。
2. **`.spt` 不猜字段**——品茗工程文件能读出项目名、起止、任务名，读不出每条任务的工期与逻辑关系；只输出确证部分，未解字段逐条列出。
3. **扫描件不编数**——图片横道图 OCR 认不准的，如实说认不准，不填一个"看起来合理"的日期。
4. **无数据不填 0**——缺工程量、缺工期、缺资源，标【待补充】，不默认按 0 计算。

---

## 六、版本 1.3.4 说明

1.3.4 只改 frontmatter 简介，不动代码：`description` 从 538 字压到 177 字（-70%），
`summary` 从 132 字压到 100 字。原因是这段字符串随每次请求常驻注入，而技能目录展示
在 300 字符左右截断——原来尾部三成触发词别人根本看不到。67 个触发词已全量搬到
`references/触发词.md`（按 8 个场景分组，逐词比对 0 丢失），能力一点没少。

1.3.3 只改文档结构，不动代码：SKILL.md 从 886 行 / 68 KB 压到 767 行 / 56 KB（-17.8%），
已进 56 KB 注入闸门。命令参数表、脚本索引搬进 `references/命令速查.md` 与
`references/脚本索引.md`，一条参数都没删（79 个参数、39 个脚本名逐项比对 0 缺失）。
回归仍 51/51。

以下修复自 1.3.1 起生效。

本版只修缺陷与口径，**不新增能力**；命令行参数、数据结构、输出文件名均未变，旧配置与旧调用照旧可用。

修复的四个真实缺陷：

1. `modules.py --audit` 不给 `--ledger` 时因缺 `tid` 字段直接崩（报"配置里缺少必填项"误导排查方向）；
2. `ledger.py -o x.json` 输出成 `x.json.json`；
3. `xlsx_preview.py -o x.png` 实际写的是 HTML，后缀不符；
4. 版式预览不渲染 `number_format` / `textRotation` / 条件格式——现按格式渲染，条件格式编译求值（仅支持 expression 子集：AND/OR/NOT/ROUND/WEEKDAY/TODAY/ABS/MIN/MAX；colorScale/dataBar/iconSet 打印跳过条数，不假装渲染）。

另修 Python 3.9 兼容：`network_diagram.py` 曾把 `font-weight="600"` 写进 f-string 表达式内（PEP 701，3.12 才允许），3.9 下导入即 `SyntaxError`。现全仓 40 个脚本在 3.9 下均可编译。

回归：51 个用例全通过。

完整变更见 `CHANGELOG.md`。

---

## 七、许可

CC-BY-NC-SA-4.0。作者本人及作者授权的官方渠道除外：作者在任何机器使用不受限；商用授权仅经作者的官方渠道提供。
