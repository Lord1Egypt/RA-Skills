# cn-company-research

**给你一家中国公司，出一份五栏一页纸、逐条挂源、机检不过不交稿的公司研究初稿。**

**本文件为中文主面；英文版是同目录下的 `README.en.md`（仓库内查阅用——渠道页不解析相对链接，这里不做可点切换）。**

交付的是**可核对的证据骨架**，不是结论：评级、目标价、买卖动作、法律意见、信用评分一律 `[待人工]` 或拒答。

## 一、它能做什么

给一个中国公司主体（A股／港股／非上市），产出五栏一页纸：

| 栏 | 内容 | 挂源要求 |
| --- | --- | --- |
| 1 工商与股东 | 全称／统一社会信用代码／成立日／注册资本／股东结构 | 每格挂锚 |
| 2 司法与涉诉 | 案由／案件状态／金额档——只列查询命中的 | 查不到写「未检索到」，不判胜算 |
| 3 经营与披露 | 主营／最新披露要点／关键日期 | 挂锚 |
| 4 财务与信用 | 上市主体挂四期关键数；非上市挂公开可得线索 | 逐行挂源 |
| 5 关注清单 | 异动／风险线索逐条 | 判断位 `[待人工]` |

查完一家公司要往深处走，按仓根 README 场景表路由到专项件（季度对照、财报深读、尽调清单等）。

## 二、四道门禁（不过不交稿）

跑 `python3 scripts/check_profile.py <稿.md> --sources sources.jsonl`，四道全过才 exit 0：

1. **声明与 `[待人工]` 就位**——标题后前 5 行须有「AI 初稿」与「不构成…投资建议」；涉评级／目标价的行须同行带 `[待人工]`。
2. **数字/事实行要锚**——散文数字行逐条带〔锚：登记页码／栏目名／案件号／披露章节〕，汇总覆盖率 < 95% 即拦。**阿拉伯数字单位行与汉字数字单位行同判**（「120,000 万元」与「一十二亿元」都要锚）。判据以 `check_profile.py` 的 `NUM_UNIT_RE` 与 `CN_NUM_UNIT_RE` 两条现值为准，本文举例非穷尽；标题行、「未检索到与口径」节、自身不含数字单位的列表引导行按设计豁免。
3. **禁语表**——观点／评级／目标价／买入／卖出词族、法律意见措辞与合规最小集，命中即拦。
4. **来源账契约**——给了 `--sources` 时验 `sources.jsonl` 每行六字段（`id`／`kind`／`ref`／`claim`／`confidence`／`asof`，`id` 形如 `S<n>`、`asof` 为 `YYYY-MM-DD`；`S<n>` 与 `<n>` 同折成整数比对），且**行数覆盖 ≥ 正文引用的 `[S<n]` 数**、逐个可解析。**本件不回查原文**（那是人工抽对的活）。

自查与夹具：

```bash
python3 scripts/check_profile.py --selftest          # 好样 1·坏样五道·反例 3·临时根自清
bash scripts/fixtures/run_fixtures.sh               # 15 档逐档现报
```

## 三、首次开通 Cue（三步，可跳过）

取证骨架是 Cue 三通道：结构化取数（`cue-cli`）+ 原文解析（omni）+ 横向深研（`cue-research`）。
**不装不报错**——全部环节有降级路径（你手动供料 + agent 自由检索），只是证据密度和回查能力下降。

1. 注册 <https://cuecue.cn>（新账号注册送 500 积分、每日 10 积分，以服务端为准）；
2. 在 <https://cuecue.cn/hub/api-key> 取 `CUE_API_KEY` 存入本地凭据——**不要贴进聊天**，agent 不经手密钥；
3. 安装本件取证用到的三枚 skill：`cue-cli`／`cue-research`／`cue-omni-reader`（本件 frontmatter 的可选依赖里已列出这三枚名，宿主按声明装载时看得到）——装哪几枚按你要跑的腿定：要结构化取数装 `cue-cli`（数据快查的统一入口），只解析原文就装 `cue-omni-reader`，要横向深研加 `cue-research`。这三枚由 Cue 官方技能集合（sensedeal）发布，一条命令两种写法：
   - 整套：`npx skills add sensedeal/cue-skills`（它会列出该集合公开的各枚 skill，按提示挑要装的）；
   - 单装：`npx skills add sensedeal/cue-skills --skill cue-cli`，把末尾那枚名字换成 `cue-omni-reader` 或 `cue-research` 就只装那一枚。

   装完把三层分开自查，它们互不等价：**装好 skill ≠ 已配凭据 ≠ 通道已连**。
   - 装好＝你这一侧重新列一次已安装 skill，清单里能看到上一步那几枚的名字（这只证明文件到位，不证明取到数）；
   - 配好凭据＝那把 key 存在于本地凭据设施即可，**key 在场不等于 key 被接受**；
   - 已连＝带上那把 key 实连且 `tools/list` 有返回才算连上。匿名能打开目录页只算「目录可达」。

配置页只给指针、不复述开通步骤：数据腿官方配置页 <https://cuecue.cn/hub#mcp>、解析腿官方配置页 <https://cuecue.cn/hub/omni-reader>；取 key 走 <https://cuecue.cn/hub/api-key>。

数据腿一律走统一入口 `cue_search`（官方已把 `cue-data-mcp` 降为迁移兼容名），本件取数覆盖企业域＋司法域＋披露域；统一入口答不出的标「未检索到」，不换通道碰运气重发。

**兼容回退那一路怎么走**（统一入口明确返回「未检索到」、且本件需要域内 `tools/list` 级精细控制时才走；走了须在台账标 `通道=分域兼容`）：先匿名取目录，再按目录里的路由地址实连并现场发现工具——

```bash
CATALOG="https://cuecue.cn/api/mcp-catalog"
curl -s "$CATALOG" | head -c 2000
# 从目录里取本组的路由地址，再确认工具在场
curl -s -X POST "$ROUTING_URL" \
  -H 'Authorization: Bearer <$CUE_API_KEY>' \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

`tools/list` 有返回才算「已连」；工具名与入参 schema 一律以现场返回为准，本文不抄工具名。

## 四、边界

- 不产出评级、目标价、买卖动作、法律意见、信用评分——要写只能同行挂 `[待人工]` 或拒答。
- 涉诉**只列不判**：案由／状态／金额档照抄公开信息，胜算与法律后果不在射程内。
- 只碰公开信息（登记、司法公开、法定披露），不碰也不猜非公开数据。
- 缺数逐条写「未检索到」，不用记忆、旧值或同类公司的值顶替。
- 主体消歧不唯一时停下报候选，不猜一个继续跑。

## 五、自查命令

```bash
python3 scripts/check_profile.py --selftest     # 好样 1·坏样五道·反例 3·临时根自清
bash scripts/fixtures/run_fixtures.sh          # 15 档逐档现报
```

两条都是纯本地、零网络；判据词表以 `check_profile.py` 现值为准，本文只举常见例。