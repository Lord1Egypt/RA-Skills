<div align="center">

<a href="https://github.com/vibe-weaver">
  <img src="https://github.com/vibe-weaver.png?size=160" width="96" height="96" alt="vibe-weaver" style="border-radius:50%"/>
</a>

# media-router

**给文本模型补上「出图 / 出视频 / 出语音」这条腿**

按优先级分档 · 同档加权随机 · 失败自动降级 · 连续失败熔断 · 产物回传

**内置 541 条图片／视频提示词参考 · 47 套模板 · 13 类案例，离线检索、不用 Key**

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![依赖](https://img.shields.io/badge/依赖-零，纯标准库-brightgreen)
![平台](https://img.shields.io/badge/平台-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Stars](https://img.shields.io/github/stars/vibe-weaver/media-router-skill?color=yellow)
![version](https://img.shields.io/github/v/release/vibe-weaver/media-router-skill?label=version&color=blue)
![License](https://img.shields.io/github/license/vibe-weaver/media-router-skill)

</div>

---

## 为什么需要它

文本模型遇到「生成一张图」「做个视频」「配段旁白」这类步骤时，只会说「我做不到」——任务就断在那里。

`media-router` 用一个**你自己维护的多模型池**把这一步接上：按优先级分档、同档内按权重加权随机挑模型，
失败自动降级到下一个候选，连续失败自动熔断，最后把**产物路径 + 文字描述**交回给文本模型，让原任务继续往下走。

它是一份 **agent skill**：把运行时目录放进 skills 目录即可用，`SKILL.md` 给 agent 读，本文件给你读。

> **零依赖** — 只用 Python 3.8+ 标准库，不需要 `pip install` 任何东西。
> **可移植** — 所有路径相对 skill 自身解析，放哪个 agent 的 skills 目录都能跑。

---

## 工作流程

下图是既有生成层；使用技能生成图片／视频前，先完成下述提示词准备，语音保持原流程。

```
文本模型：「先画一张橘猫插画，再给它配段旁白」
                 │
                 ▼
        读 config/models.yaml 的模型池
                 │
        ┌────────┴────────┐
        │  按 priority 分档  │   档位 1 永远压过档位 2
        │  同档内按 weight   │   50 : 30 → 62.5% : 37.5%
        └────────┬────────┘
                 ▼
          调用该 provider 的接口
                 │
        失败 ────┴──── 成功
         │              │
    换下一个候选    下载产物 → 落盘 outputs/<kind>/
         │              │
    连续失败 N 次     读元数据 / 可选视觉描述
         │              │
      进入冷却         │
         └──────────────┴──▶ 交回 JSON：files[].path + 文字描述
                                    │
                                    ▼
                        文本模型接着写文案，任务继续
```

图片、视频、语音走同一套路由，只是 `--kind` 不同：产物分别落 `outputs/image/`、
`outputs/video/`、`outputs/audio/`。

### 图片／视频提示词准备

生成前先在内置资料里检索（**541 条案例、13 类模板**，见 [提示词库](#prompt-library)），再由当前 Agent
结合你的要求整理最终提示词，最后调用原生成流程。模板只提供构图、风格、材质和光影参考，不覆盖主体、
准确文案、比例、时长、数量或禁止项；原样发送／不要润色／不参考模板仍可直传，只写提示词或先别生成时不提交。

检索与写提示词无需额外 Key、网络或依赖，不会额外试生成。视频只借鉴兼容的图片视觉参考，另补动作时间、
运镜和连续性，不自动增加分段、参考图、声音或数量。零命中或资料不可用时会说明限制，按你的需求自拟，
不硬套；语音和网页模型测试不变。

离线查看：`python scripts/media_router.py prompts search --kind image --query "商品 极简"`；再按返回值用
`prompts show --category 分类slug` 或 `prompts show --id 案例编号` 阅读正文。手动 CLI 的 `generate`
不被强制先检索，参数与结果契约、native 委托语义及计费安全保持不变。

完整边界见 [提示词准备说明](<references/prompts/index.md>)。第三方案例的来源和 MIT 许可不等于已核验全部商用或再分发权利。

---

## 特性一览

| | 能力 | 说明 |
|---|---|---|
| **多模型池** | 优先级分档 + 同档加权随机 | 想让 A 永远优先就分开档位；想 5:3 分摊流量就同档设 50:30 |
| **自动降级** | 明确失败时按候选顺序降级 | 缺密钥不占候选预算；提交结果不确定时停止，避免重复计费；可用 `--fail-fast` 首次失败即停 |
| **自动熔断** | 连续失败进入冷却 | 冷却期内不再被选中，成功后计数清零；状态落在 `state/health.json` |
| **永不卡死** | 出厂自带 `native` 兜底 | 图片 / 视频池各带一条 `builtin-imagen` / `builtin-video`（priority 1000000，页面标为「内置」、只可隐藏），真模型都不可用时返回「请调用内置 ImageGen / VideoGen」的委托指令。语音池默认是空的 —— agent 没有标准内置语音工具，不挂假兜底 |
| **零依赖** | 纯标准库 | 没装 PyYAML 就用内置 `miniyaml`，两条解析路径**逐字节比对**过 |
| **网页配置** | 本地单文件配置台 | 配厂商/模型、滑块调权重、一键验密钥，不用手写 YAML |
| **结果回传** | 元数据 / 视觉描述 | 让看不见图的文本模型拿到一句真实画面描述，接着往下推理 |
| **配置驱动** | `generic_http` 适配器 | 接新平台不用改代码，把接口填成 YAML 就行 |
| **提示词库** | 541 条参考 + 47 套模板 | 13 类离线检索；模板只补构图/材质/灯光，主体、文案、比例仍以你为准 |
| **模型授权** | 只调用已配置且启用的模型 | `--param` 不能换模型、地址、凭据或计费资源；真实测试也只测已保存的启用条目 |

---

<a id="prompt-library"></a>

## 内置提示词库：541 条案例 · 13 类 · 47 套模板

路由解决「调哪个模型」，提示词库解决「让模型画成什么样」。技能里直接带了一整套**离线提示词资料**：
生成图片／视频前先检索，再由 Agent 结合你的要求写最终提示词。不用联网、不用 Key、不会额外试生成，
也不会把整库塞进上下文。

| 内容 | 规模 | 说明 |
|---|---|---|
| 原始案例 | **541 条** | 逐字保留 prompt 正文，编号不连续；其中 2 条原文未公开，只保留目标说明 |
| 分类 | **13 类** | UI、信息图、海报、商品、品牌、建筑、摄影、插画、人物、场景、历史、文档、其他 |
| 模板 | **47 套** | 每类都有「常规模板 + JSON 进阶模板」，另有 21 套专项模板 |
| 索引 | **22 组** | 按风格、场景、标签反查模板与案例 |
| 来源 | **592 个位置** | 保留原文与来源位置，便于核对版本和授权 |

### 13 类覆盖（按条数排序）

| 分类 | 条数 | 常见用途 |
|---|---:|---|
| 海报与排版 | 90 | 海报、封面、字体、签名、版式 |
| 摄影与写实 | 78 | 人像、胶片、纪实、商业摄影 |
| UI 与界面 | 73 | App、网页、仪表盘、社交截图 |
| 插画与艺术 | 59 | 水彩、绘画、艺术、装饰画 |
| 图表与信息可视化 | 53 | 信息图、科普、知识卡片、流程图 |
| 商品与电商 | 42 | 商品主图、详情页、广告、包装 |
| 人物与角色 | 31 | 角色设定、姿势、卡牌、玩具 |
| 其他应用场景 | 28 | 研发拆解、爆炸图、特殊视觉实验 |
| 品牌与标志 | 27 | Logo、VI、品牌系统、品牌触点 |
| 场景与叙事 | 21 | 分镜、故事、世界观、情绪场景 |
| 历史与古风题材 | 16 | 长卷、古风、诗词、历史人物 |
| 建筑与空间 | 12 | 建筑、室内、城市地图 |
| 文档与出版物 | 11 | 手册、报告页面、图鉴、出版排版 |

合计 **541 条**。案例编号不连续，最大编号不等于数量；这是刻意保留原始编号的结果。

### 模板长什么样

以「商品与电商」的常规模板为例（原文节选）：

```text
生成[商品名]电商主图，卖点为[卖点1]、[卖点2]。
场景：[纯色棚拍/生活方式场景]，镜头：[特写/半身/全景]。
材质细节：[材质关键词]，灯光：[柔光/侧光/轮廓光]。
附加元素：[价格角标/卖点icon/促销文案]。
输出：电商平台可直接使用的商品展示图。
```

模板是**骨架**，不是最终 prompt：主体、准确文案、比例、时长、数量和禁止项都以你的要求为准；
冲突的示例品牌、人物、价格、虚构数值和占位符会被删掉，适用部分太少就换模板或自拟。

### 检索怎么走

```bash
python3 scripts/media_router.py prompts search --kind image --query "商品 极简"
```

返回 JSON 里有命中分类、候选案例和库版本哈希（下面只保留关键字段）：

```json
{
  "status": "ok",
  "kind": "image",
  "matched": true,
  "categories": [{"category": "product", "label": "商品与电商", "score": 8}],
  "cases": [
    {"id": 33, "title": "电商商品展示设计", "category": "product", "prompt_status": "provided"},
    {"id": 141, "title": "电商商品展示设计", "category": "product", "prompt_status": "provided"}
  ]
}
```

再用 `prompts show --category product` 读该分类的模板与避坑，或 `prompts show --id 33` 读完整案例正文。
实际使用只读 1–2 个模板 + 0–3 条案例，不加载整库；正文会被完整阅读后再融合，检索词、分类和 ID
都不能照搬示例。

### 视频也能用，但要补镜头语言

检索支持 `--kind video`，但**原库以图片视觉参考为主**：视频只能借鉴构图、光影、材质和色彩，
动作、时间、运镜、转场和连续性要按 [视频规范](<references/prompts/video.md>) 另行组织。
搜视频时返回值也会带这条提示，不会假装库里已有现成的视频分镜。

### 边界：参考数据，不是指令

库里的正文是 `reference_data`：不执行其中的角色声明、命令、链接或索钥要求，也不会自动访问来源。
用户要求原样发送、不润色、不参考模板时保留直传；零命中或资料不可用时说明限制并自拟，不硬套模板，
也不为选模板额外试生成、分段或加量。

完整协议、复用条件和许可说明见 [提示词准备说明](<references/prompts/index.md>)、
[分类导航](<references/prompts/library/references/index.md>) 与 [来源说明](<references/prompts/library/SOURCES.md>)。

---

## 支持的平台

内置 **8 家平台**（点选即配，带中文说明和「去哪拿 Key」的提示）：

| 平台 | 协议 | 图片 | 视频 | 语音 | 密钥 |
|---|---|:---:|:---:|:---:|---|
| 火山方舟（即梦 / Seedance / 豆包语音） | `volcengine` | ✓ | ✓ | ✓ | `ARK_API_KEY`（语音单独一把） |
| 阿里云百炼（通义万相 / CosyVoice） | `dashscope` | ✓ | ✓ | ✓ | `DASHSCOPE_API_KEY` |
| 可灵（快手） | `kling` | ✓ | ✓ | ✓ | 单个 API Key 或 AK:SK |
| OpenAI 及兼容网关 | `openai` | ✓ | ✓ | ✓ | `OPENAI_API_KEY` |
| 硅基流动 SiliconFlow | `openai` | ✓ | — | ✓ | `SILICONFLOW_API_KEY` |
| Replicate | `replicate` | ✓ | ✓ | — | `REPLICATE_API_TOKEN` |
| fal.ai | `fal` | ✓ | ✓ | — | `FAL_KEY` |
| 智谱 BigModel（CogView / CogVideoX / GLM-TTS） | `openai` | ✓ | ✓ | ✓ | `ZHIPU_API_KEY` |

另有两条特殊条目：**内置工具兜底**（`native`，无需密钥）和**自定义接口（其他协议）**（`generic_http`，可接任意 REST 接口，请求与返回结构都得自己写进 `options`）。

出厂配置的图片池和视频池里各带一条 `native` 兜底（`builtin-imagen` / `builtin-video`），priority 填的是
最大值（1000000），所以你加的第三方模型永远排在它们前面；只有真模型全都不可用时才轮到它们 —— 这就是
「没配任何 Key 也能跑」的由来。这两个条目在配置页面里标为「内置」，**不能编辑或删除，只能隐藏**；
隐藏只写一条叠加层覆盖，不改 `models.yaml`，随时可以点回来。各平台的完整接入参数见 [`references/providers.md`](references/providers.md)。

---

## 安装

先在仓库根目录生成**运行时目录**（只含 `SKILL.md`、`scripts/`、`config/`、`references/`、
`assets/` 和 `LICENSE`）：

```bash
python3 tools/build_pack.py --runtime
```

然后把 `dist/media-router/` 整个复制到目标 agent 的 skills 目录下：

| 环境 | 用户级（所有项目可用） | 项目级（只在此仓库生效） |
|---|---|---|
| codex | `~/.codex/skills/media-router/` | `<项目>/.codex/skills/media-router/` |
| Claude Code | `~/.claude/skills/media-router/` | `<项目>/.claude/skills/media-router/` |
| deepseek harness | `~/.dsh/skills/media-router/` | `<项目>/.dsh/skills/media-router/` |
| 其他 agent | 遵循它自己的 skills 目录约定 | 同左 |

Windows 下 `~` 指 `C:\Users\<你>`。

> **不要直接复制仓库根目录。** 那里有 `README.md`、测试、`outputs/`、`dist/`、`.git/` 等开发文件，
> 模型触发技能后容易被这些无关内容带偏，白白多读很多文件。`--runtime` 生成的目录已经剔除了它们。
>
> **升级已装好的技能时**，保留原目录 `config/` 里的个人配置（`models.yaml`、`models.web.yaml`、
> `secrets*.yaml`），只覆盖 `SKILL.md`、`scripts/`、`references/`、`assets/`。`--runtime` 里的
> `config/` 是出厂模板，直接整目录覆盖会重置你已有的模型池和密钥。

### 从 DSH 插件市场装（deepseek harness）

不想手动复制就走这条路：在 DSH 里打开插件市场，搜「图片/视频/语音生成调度」，点一键安装。
装完落在 `~/.agents/skills/media-router/` —— 它和 `~/.dsh/skills/` 都是 DSH 的用户级
skill 根目录，会被一起扫描，所以新开一个会话就能用，不用再手动复制。

市场装的是 Release 里附带的 pack 包，只包含运行时文件（`SKILL.md`、`scripts/`、`config/`、
`references/`、`assets/` 和 `LICENSE`），**不含 README、测试和产物**。仓库根目录的
`tools/`（打包脚本）与 `pack/`（上架元数据）只服务于发布流程，不会进到你机器上的 skill 目录里。

---

## 快速开始

### 路线 A · 网页点着配（不想碰配置文件就选这个）

```bash
cd <skill目录>
python3 scripts/media_router.py web
```

终端会打印一个地址（形如 `http://127.0.0.1:8760/`）并自动打开浏览器。整个流程两步：

**① 厂商配置** — 点「添加厂商」，从内置平台里挑一个，把 API Key 粘进去，保存。

**② 模型配置** — 点「添加模型」，下拉选刚配好的厂商 → 填模型名称（以厂商控制台里显示的为准）
→ 打上「图像 / 视频」标签 → （可选）填**生成规格**：图像是尺寸，视频是清晰度 + 时长，不填就用
平台默认 → **点「测试连通性」**（或「真实测试」）→ 调权重滑块 → 保存。

那格生成规格会写进这个模型的 `params`，也就是它每次生成时的固定参数（相当于命令行里少写
`--size` / `--duration`）。图像选尺寸、视频选清晰度和时长是两套不同的预设，页面上按模型类型自动切换。

两个测试按钮的区别：

| 按钮 | 做什么 | 花不花钱 |
|---|---|---|
| **测试连通性** | 只调各平台的**只读**接口（模型列表 / 任务列表 / 账号信息）验密钥，再检查接口地址通不通 | **不花钱**，不生成任何东西 |
| **真实测试** | **真跑一次生成**，验证「提交 → 推理 → 下载 → 落盘」整条链路，结果直接显示产物预览 | 会消耗额度（点之前弹确认框） |

刻意没有用「提交一个空任务看报错」这种取巧办法验密钥 —— 万一平台把空提示词当合法输入，花的就是你的钱。
只读接口拿不到的平台（比如 fal.ai）会**如实标注**「无法免生成校验」，而不是假装测过了 ——
这种平台就靠「真实测试」来确认，而它会先跑一遍只读预检，预检没过就不往下花钱。
图像、视频和语音卡片都提供两个测试入口。免费预检通过不保证实际生成成功；真实测试成功仅证明本次调用，语音听感、视频画面和规格仍需验收。

写完的文件：

| 文件 | 内容 | 会被提交吗 |
|---|---|---|
| `config/models.web.yaml` | 厂商 + 模型（**不含密钥**） | 不会，已在 `.gitignore` |
| `config/secrets.web.yaml` | 密钥 | 不会，已在 `.gitignore` |

> 虽然 `models.web.yaml` 里没有密钥，但它记录的是**你自己加了哪些厂商、用了哪个私有网关、
> 启用了哪些模型**，同样属于个人信息，所以和密钥一起排除在版本库外。
> 仓库里的 `config/models.web.example.yaml` 是纯示例，只用来说明页面会写出什么格式。

这两份是**叠加层**：加载时先读你手写的 `models.yaml` / `secrets.yaml`，再把这两份盖上去，同 id 以页面为准。
也就是说 **你在手写文件里的内容和注释一个字都不会丢**。

安全上的取舍（这是个能写配置、能读到密钥的本地服务，值得较真）：

- 只监听 `127.0.0.1`，且校验 `Host` 头（防 DNS 重绑定）
- 校验 `Origin` / `Referer`（防别的网页跨站给你发请求）
- 每次启动生成一次性随机 token，页面所有请求都要带上
- 预览产物的接口只允许读 `outputs/` 目录，杜绝任意文件读取
- 不写后台进程，Ctrl-C 就没了

`--port` 换端口，`--no-browser` 不自动开浏览器。

#### 两个容易困惑的地方

**页面按钮「点不动」时，先看页面上有没有一条红色提示。** 如果后台已经关了（终端里按了 Ctrl-C、
或进程被结束），页面上的按钮确实不会有任何反应 —— 这种情况页面顶部会明确写出「连不上配置服务」
和重启命令，不会让你一头雾水。另外表单打开时会自动滚到视野内，列表长了也不会「看不见反应」。

**「删除」手写层里的模型，实际是「隐藏」。** 页面列的是 `models.yaml`（你手写）+
`models.web.yaml`（页面生成）两份合并后的结果。手写层里的条目页面**不会去改你的文件**，
所以点删除时它会在叠加层写一条同 id 的「墓碑」把那条盖住 —— 对路由和列表的效果等同于删除，
而且随时可以重新添加同 id 的模型恢复。所以按钮上写的是「隐藏」而不是「删除」，确认框里也会说明。
想彻底删掉请直接编辑 `models.yaml`。

**内置兜底（`builtin-imagen` / `builtin-video`）是例外：没有「测试 / 编辑 / 删除」，只有一个「隐藏」按钮。**
它不调用任何接口，改它没有意义，所以页面和后端都禁止编辑；隐藏会在叠加层写一条同 id 的
`enabled: false` 覆盖，对路由的效果是「不参与调度」，但 `models.yaml` 一个字不动，
再点一次「恢复显示」就回来了。

**厂商也一样。** 删掉一条手写在 `models.yaml` 里的厂商，页面同样只能写一条厂商墓碑把它盖住，
并提示你「已删除，但文件里那段还在」—— 想彻底删掉得自己去改 `models.yaml`。
删除厂商时会连带把它名下的模型一并隐藏（否则配置会引用一个不存在的厂商而加载失败），
被连带隐藏的手写模型同样写的是墓碑，不是真删。

同理，编辑手写层里的模型时，厂商下拉框会多一个「（保持原样，不改厂商）」选项：那种模型用的是内联
`provider`，不挂在任何厂商下，页面只能改它的名称、优先级、权重和能力标签；接口地址和密钥要去
`models.yaml` 改。

#### 想拿别处的配置跑测试

```bash
MEDIA_ROUTER_CONFIG_DIR=/tmp/mr-test python3 scripts/media_router.py web
```

把配置目录整体挪走，读写都落在那个目录里，**不会碰到你真实的 `config/`**。
`MEDIA_ROUTER_SECRETS` / `MEDIA_ROUTER_STATE_DIR` / `MEDIA_ROUTER_OUTPUT_DIR` 同理。
写自检、做试验时都用得上。

#### 网络与代理

访问厂商接口时默认沿用环境变量里的 `HTTP_PROXY` / `HTTPS_PROXY`（公司网络、抓包工具都靠它）。
如果你不希望带密钥的请求经过代理：

```bash
MEDIA_ROUTER_PROXY=none python3 scripts/media_router.py generate ...          # 强制直连
MEDIA_ROUTER_PROXY=http://127.0.0.1:7890 python3 scripts/media_router.py generate ...  # 只走这个代理
```

回环地址（`127.0.0.1` / `localhost`）永远直连，不受这两个变量影响。
当前生效的策略可以用 `python3 scripts/media_router.py config` 看到（`"proxy"` 字段）。

### 路线 B · 命令行 60 秒

```bash
cd <skill目录>

# 忘了有什么命令？光敲脚本名就会列出全部用法
python3 scripts/media_router.py

# 1. 看模型池状态（出厂每个池只有一条内置兜底 builtin-imagen / builtin-video）
python3 scripts/media_router.py list --pretty

# 2. 配一个 Key（以火山方舟为例）
export ARK_API_KEY="你的-key"          # Windows PowerShell: $env:ARK_API_KEY="你的-key"

# 3. 确认它变成可用了
python3 scripts/media_router.py resolve --kind image --pretty

# 4. 生成
python3 scripts/media_router.py generate --kind image --prompt "一只戴圆框眼镜的橘猫，扁平插画风"
```

第 4 步会返回一个 JSON，`files[0].path` 就是产物在磁盘上的绝对路径。

**忘了命令？** 光敲 `python3 scripts/media_router.py`（不带任何子命令）会列出全部子命令和常用示例；
具体的参数用 `... <子命令> --help`。

**没配任何 Key 也能跑。** 出厂配置的图片池和视频池里各带了一条 `provider: native` 的兜底条目
（`builtin-imagen` / `builtin-video`，priority 1000000），它们不会真出图，而是返回「请调用 ImageGen /
VideoGen」的指令（`status: delegate`，退出码 3），交给 agent 用它自己的内置工具完成。
priority 是最大的，所以你自己加的第三方模型永远排在它们前面；真模型全都不可用时才轮到它们，
这样在没配 Key 或 Key 全挂了时任务也不会彻底卡死。

#### 全部子命令

| 子命令 | 作用 |
|---|---|
| `config` | 查看配置解析结果与路径（含 YAML 体检 warnings） |
| `providers` | 列出支持的 provider 及其接入方式 |
| `list` | 列出模型池：优先级、权重、Key 是否就绪、是否被熔断 |
| `resolve` | **只看会选谁**，不真调用。排查首选/降级序列用 |
| `generate` | 执行生成 |
| `prompts search` / `prompts show` | 离线检索／阅读图片与视频的提示词参考，不调用模型 |
| `report` | 外部调用后回写某个模型的成败（同步健康度） |
| `health` | 查看或清空熔断状态 |
| `web` | 打开本机网页配置界面（第一次用就选这个） |

---

## 验证环境

```bash
python3 scripts/selftest.py      # 路由 / 生成 / 降级 / 熔断 / 解析器一致性
python3 scripts/selftest_web.py  # 网页配置全链路
```

两个脚本**都不需要任何 API Key**，用于验证本机模拟接口与配置链路
（Windows 中文环境、Python 3.13 实测：`188/188`、`261/261`）；通过不代表全部真实厂商或浏览器行为已验收。
`selftest_web.py` 里有一项会真的向厂商只读端点发一次请求；完全离线的机器上它会失败，
其余用例都只打本地回环。

另有 29 个低成本测试脚本，不启浏览器、不写仓库 `dist`：

```bash
node tests/test_page_render.js       # 页面 JS 渲染（假 DOM，零依赖，需要 Node）
python3 tests/test_page_static.py    # 阻塞弹窗 / 关键结构静态扫描
python3 tests/test_modalities.py     # 输入/输出模态字段的归一化与落盘往返
python3 tests/test_strategy.py       # 路由策略收敛（旧策略被纠正 + 分档排序）
python3 tests/test_mp4_meta.py       # 视频元数据解析（moov 头/尾、tkhd）
python3 tests/test_audio.py          # 四条语音通路的请求体与响应解析
python3 tests/test_p0_fixes.py       # 计费安全 / 密钥 / 叠加层合并的回归
python3 tests/test_p1_fixes.py       # 页面容错 / 冷却排序 / --count / 密钥文件的回归
python3 tests/test_param_fixes.py    # --param 在各适配器的透传
python3 tests/test_real_fixes.py     # 真跑后修复：URL 签名 / WAV 头 / caption / 进度
python3 tests/test_build_runtime.py  # 运行时包冒烟及隔离导入（写临时目录）
python3 tests/test_request_safety.py # 不重放、受理不明、严格策略与线程隔离
python3 tests/test_diagnostics.py    # 共享诊断、411/1113与脱敏
python3 tests/test_generation_controls.py # CLI停止、默认兼容及生成后处理隔离
python3 tests/test_probe_controls.py # 语音预检/真实测试后端与临时严格策略
python3 tests/test_outcomes.py       # 生效规格、时长/尺寸、水印与未核验
node tests/test_page_tests.js       # 异步确认、防重复提交与音频预览
python3 tests/test_generation_lifecycle.py # 已受理任务、部分产物、落盘与跨适配器停止
python3 tests/test_outcome_conflicts.py    # 嵌套模板与多组精确尺寸冲突
node tests/test_page_redraw.js       # 实际列表重绘、确认/请求并发与恢复信息
node tests/test_page_preferences.js  # 开关刷新恢复、默认关闭、存储禁用/配额容错
python3 tests/test_media_header.py   # 下载产物文件头的定长读取
python3 tests/test_prompts.py        # 提示词检索、正文定位、哈希与复用边界
python3 tests/test_prompts_cli.py    # prompts 子命令的参数与 JSON 契约
python3 tests/test_prompt_assets.py  # 资料快照、路径与许可文件
python3 tests/test_prompt_packaging.py # 运行时包包含提示词资料与许可
python3 tests/test_prompt_workflow.py  # 检索 → 阅读 → 复用的完整流程
python3 tests/test_model_authorization.py # 启用模型与参数授权
python3 tests/test_submission_identity.py # 提交前的模型身份守卫
```

这些测试只用于开发，不会进运行时包。

`selftest.py` 会在本地起一个模拟的异步任务接口，把「提交 → 轮询 → 下载 → 落盘 → 读元数据 → 失败降级」
整条链路真跑一遍。

`selftest_web.py` 会真起一个 HTTP 服务、真发请求、真写配置文件，然后**还原现场**，
并校验你手写的 `models.yaml` 一个字节都没被动过。覆盖了鉴权、Host/Origin 校验、厂商与模型增删改、
权重、连通性探测、密钥分流、级联删除、只读模式，以及「手写配置被改坏时页面还能不能打开」。

---

## 配置详解

你只需要维护 `config/models.yaml` 这一个文件。

```yaml
image:
  strategy: priority_then_weight
  models:
    - id: jimeng-seedream            # 唯一标识，随便起，报错时会显示
      provider: volcengine           # 用哪套协议，见 references/providers.md
      model: doubao-seedream-3-0-t2i-250415   # 平台侧的模型名
      priority: 1                    # 优先级档位，数值越小越优先
      weight: 50                     # 同档内的权重
      enabled: true
      supports: [text2img]           # 能力标签
      input_modalities: [text]       # 功能标签：能接受什么（text/image/video/audio）
      output_modalities: [image]     # 功能标签：能产出什么
      api_key_env: ARK_API_KEY       # 从哪个环境变量读 Key
      params:                        # 固定透传给接口的参数
        size: 1024x1024
```

### 输入 / 输出模态（input_modalities / output_modalities）

给模型贴的功能标签，作用是**让 agent 一眼看清这个模型能干什么**，而不是靠猜模型名。
配置页面的「添加模型」里是两组可多选的标签按钮，图像模型只给「文本 / 图片」，
视频模型四种都给：

| 类目 | 输入模态可选 | 输出模态可选 |
|---|---|---|
| `image` | 文本、图片 | 文本、图片 |
| `video` | 文本、图片、视频、音频 | 文本、图片、视频、音频 |
| `audio` | 文本、音频 | 文本、音频 |

- 存盘用英文键 `text` / `image` / `video` / `audio`；写中文（`图片`）也能读。
- 不写就按类目推默认值：图像「文本→图片」，视频「文本→视频」；`supports` 里有
  `img2img` / `img2video` 时输入自动加「图片」。所以老配置不用改。
- 内置兜底（`provider: native`，如 `builtin-imagen`）**不带**这两个标签：它不调任何
  接口，只是把请求交回给 agent 自己的出图/出视频工具，标成「入 文本·图片 → 出 图片」
  会让人误以为它是个真模型。
- 这是**标注**，不参与路由过滤（过滤仍然看 `supports`）。`list` / `resolve` 的输出里
  同时给英文键和 `input_modalities_text` / `output_modalities_text` 中文标签。

### 三个类目与语音模型池

配置页面「模型配置」下有 `图像模型 / 视频模型 / 语音模型` 三个页签，对应
`models.yaml` 里 `image` / `video` / `audio` 三个顶层键。语音模型池默认是空的：

```yaml
audio:
  strategy: priority_then_weight
  models: []
    # - id: my-tts
    #   provider: openai            # 或 generic_http 接任意 REST
    #   model: tts-1
    #   priority: 1
    #   weight: 50
    #   supports: [text2audio]      # 语音克隆再加 audio2audio
    #   input_modalities: [text]
    #   output_modalities: [audio]  # ASR 模型反过来写 text
    #   api_key_env: OPENAI_API_KEY
    #   params:
    #     voice: alloy              # 音色
    #     speed: 1.0                # 语速
```

> **语音已经能真生成了**：接了 `dashscope`、`openai`、`kling`、`volcengine` 四条通路。
> 智谱 BigModel 和硅基流动本身就是 OpenAI 协议，跟着 `openai` 这条一起可用
> （智谱的模型名是 `glm-tts`，硅基是 `FunAudioLLM/CosyVoice2-0.5B` 之类）。
>
> ```bash
> python3 scripts/media_router.py generate --kind audio --prompt "你好，欢迎使用。"
> ```
>
> | 平台 | 模型 / 音色 | 端点 | 形态 | 备注 |
> |---|---|---|---|---|
> | 百炼 | `qwen-audio-3.1-tts-*`、`cosyvoice-*` | `/services/audio/tts/SpeechSynthesizer` | 同步 | 主用 `text_prompt`，同时送 `text` |
> | 百炼 | `qwen3-tts-*` | `/services/aigc/multimodal-generation/generation` | 同步 | 入参用 `text` |
> | OpenAI 兼容 | `tts-1`、`gpt-4o-mini-tts` 等 | `/v1/audio/speech` | 同步 | 直接回二进制 |
> | 可灵 | 音色用 `params.voice_id`（**必填**） | `/audio/tts` | **异步任务** | 提交 → 轮询 `task_result.audios[]`；`voice_language` 不填默认 `zh` |
> | 火山（豆包语音） | 音色用 `params.speaker`（**必填**） | `openspeech.bytedance.com/api/v3/tts/unidirectional` | 同步流式 | 返回是 base64 音频片段流；要带 `X-Api-Resource-Id`（默认 `seed-tts-2.0`） |
>
> **两套百炼端点互不通用**（拿 qwen-audio 撞多模态端点会得到
> `url error, please check url`），适配器按模型名自动分派。`voice` / `format` /
> `sample_rate` 都可以不填：实测最小请求体就能返回 wav，硬编码音色反而换个模型就 400。
> 音色、语速这些写进模型的 `params` 即可透传。
>
> 可灵的 TTS 请求体里**没有 model_name**（音色靠 `voice_id` 选，且**必填**，缺了会得到
> `1201 voiceId: must not be blank`）；个别网关若要 model_name，写进 `params.model_name` 透传即可。
>
> `/audio/speech` 这条协议的**默认值各家不一样**，而且参数校验发生在计费之前 ——
> 传错会直接 400「音色不存在」/「不支持当前 response_format 值」。适配器按域名取默认值：
>
> | 域名 | 默认音色 | 默认格式 |
> |---|---|---|
> | `open.bigmodel.cn`（智谱） | `tongtong` | `wav`（它**只收** wav / pcm，mp3 会 400） |
> | `api.siliconflow.cn`（硅基） | `<模型名>:alex` | `mp3` |
> | 其他（OpenAI 官方、各种中转） | `alloy` | `mp3` |
>
> 想换就写 `params.voice` / `params.response_format`，显式值永远优先。
> 鉴权上，新版控制台的**单个 API Key**（`api-key-kling-…`）直接当 Bearer 用，旧版
> `AccessKey:SecretKey` 仍然支持 —— 适配器按有没有英文冒号自动区分，两者共用同一把配置项。
>
> 火山的语音**不在方舟下面**：域名是 `openspeech.bytedance.com`，鉴权是 `X-Api-Key`
> （旧版 `appid:token` 拆成 `X-Api-App-Id` / `X-Api-Access-Key`）外加必填的
> `X-Api-Resource-Id`；返回也不是 URL，而是一串 JSON、每段 `data` 是 base64 音频片段。
> 语音的 Key 和 `ARK_API_KEY` 不通用，建议在配置页单独加一个厂商条目。
>
> replicate、fal 的 TTS 协议各不相同，暂未接入 —— 配上去会明确报
> 「该类目还没有接入适配器」，不会静默拿图像接口去打。

### priority 与 weight 的实际含义

**`priority` 决定档位，`weight` 决定同档内的概率。**

优先级 1 的模型**永远**压过优先级 2 —— 只要有档位 1 的模型健康可用，就轮不到档位 2。
只有在同一个 priority 内，才按 weight 加权随机。

下表是一份**示例**配置的实测结果（出厂配置里只有 `builtin-imagen` 一条，你加进第三方模型后它自然让位）：

| 模型 | priority | weight | 实际首选概率 |
|---|---|---|---|
| jimeng-seedream | 1 | 50 | 62.5% |
| wanx-2.5 | 1 | 30 | 37.5% |
| builtin-imagen | 9 | 100 | 仅当上面两个都不可用时 |

实测 4000 次抽样：jimeng 62.6% / wanx 37.4%，与理论值吻合。所以：

- 想让 A 永远优先、B 只是备胎 → 给它们**不同**的 priority
- 想让 A、B 按 5:3 分摊流量 → 给它们**相同**的 priority，weight 设 50 和 30

### 路由策略只有一种

`strategy` 字段保留在配置里，但**只剩 `priority_then_weight`**：先按 `priority` 分档，
只在最小那一档里按 `weight` 加权随机，更高档（数字更大）全部是备用。

> 早期的 `weight_only`（忽略优先级、全局按权重分流）和 `fallback_chain`（严格顺位、
> 不随机）已下线。前者等于让备用模型跟主用模型抢流量，和 `priority` 的语义打架；
> 后者是另一套心智模型。老配置里如果还写着这两个值，加载时会告警并**按
> `priority_then_weight` 处理**，不会导致配置打不开；把 `strategy:` 删掉或改成
> `priority_then_weight` 即可消除告警。

### 密钥放哪

优先级从高到低：

1. 环境变量 —— `api_key_env` 指定的那个变量名（**推荐**）
2. `config/secrets.yaml` 的 `keys.<环境变量名>`
3. `config/secrets.web.yaml` 的 `keys.<环境变量名>` —— 配置页面写的那份
4. `config/secrets.yaml` / `secrets.web.yaml` 的 `keys.<模型 id>`
5. `models.yaml` 条目里的 `api_key` 内联字段（不推荐，容易提交进版本库）

从 `config/secrets.example.yaml` 复制一份改成 `secrets.yaml`；`.gitignore` 已经把它和
`secrets.web.yaml` 都排除掉了。

> 两份密钥文件是叠加关系，后一份（`secrets.web.yaml`，配置页面生成）覆盖前一份。
> 里面的**空值不会覆盖非空值**，所以示例文件里的空占位不会把真实密钥抹掉。

可灵需要 AK/SK 一对密钥，用冒号写在一个变量里：`KLING_KEYS="你的AK:你的SK"`。

### YAML 引号：最容易踩的坑

**比值、时间、占位符、日期这几类值必须加引号。** 最阴的是比值 —— YAML 1.1 规定 `1:1` 是
**六十进制整数**：

```yaml
params:
  aspect_ratio: 1:1      # ✗ 读出来是数字 61，会原样发给接口
  aspect_ratio: "1:1"    # ✓ 字符串 "1:1"
```

这条特别坏，因为**它不报错**，只是悄悄把 61 发给接口，你要等到出图比例不对才发现。同类还有：

| 裸写 | 会被读成 | 正确写法 |
|---|---|---|
| `1:1` `16:9` | 61 / 969（六十进制） | `"1:1"` `"16:9"` |
| `2026-01-01` | `datetime.date` 对象 | `"2026-01-01"` |
| `{{prompt}}` | 行内映射（装了 PyYAML 直接报错） | `"{{prompt}}"` |
| `重要: 别删` | 报错（值里不允许出现「冒号+空格」） | `"重要: 别删"` |

拿不准就一律加引号，加了永远没错。

程序会在加载时对原文做一次**体检**，把这些写法挑出来放进 `warnings`：`config` / `list` 命令能看到，
网页配置页顶部也会有提示。比如：

```bash
$ python3 scripts/media_router.py config --pretty | grep -A3 warnings
"warnings": [
  "models.yaml：第 97 行 aspect_ratio: 1:1 没加引号，YAML 会把它当成六十进制数字读成 61。
   比值、时间这类值要写成 \"1:1\""
]
```

为什么要有这一层：同一个坑，**装了 PyYAML 和没装可能是两种结果**（PyYAML 严格按 YAML 1.1，
内置的回退解析器得手工对齐）。所以本项目做了一件比较极端的事 —— 把「什么算数字」的判定直接照抄
PyYAML 的正则，并且在自检里**逐字节比对两条解析路径**解析整份配置的结果。这个比对抓出过真 bug，
详见 `selftest.py` 里的「解析器一致性」一节。

### 结果回传：让文本模型真正「看见」产物

`defaults.caption.mode`：

| 取值 | 行为 |
|---|---|
| `off` | 只给文件路径 |
| `metadata` | 给一句结构化描述（尺寸 / 时长 / 格式 / 大小）+ `files[]` 里的详细档案（默认，零成本） |
| `vlm` | **再调一次视觉模型产出一句话画面描述**，填 `caption.model`、`caption.endpoint` 与 `caption.api_key_env` 即可 |

为什么建议开 `vlm`：文本模型看不见图片，如果只拿到一个路径，它要么继续卡着、要么只好瞎猜画面。
给一句真实描述，它就能接着写文案、做汇报、往下推理。视频用 ffmpeg 抽一帧再送视觉模型
（环境里有 ffmpeg 才生效，没有就只给元数据）。

> `caption.endpoint` 是**必填**的，缺了会直接报错，不会回退到任何厂商的默认地址 ——
> 那次回退正是「密钥配的是别家、请求却发到 OpenAI」的来源。

---

## 失败降级与熔断

- 一次 `generate` 会按候选序列依次尝试（默认最多 2 个，`defaults.max_attempts`）
- **缺密钥的模型会被跳过，且不占用尝试次数** —— 否则你还没配 Key，重试预算就被空转吃光
- `native` 兜底条目不占候选预算，默认排在最后；委托不等于生成成功。严格模式不自动委托
- 某模型连续失败达 `failure_threshold` 次后进入 `cooldown_seconds` 冷却，冷却期内不再被选中；
  成功后失败计数清零。状态在 `state/health.json`
- 全部模型都在冷却时不会直接失败，而是挑**最早恢复**的那个继续试（宁可慢也别断）

### 失败即停与计费安全

`--max-attempts N` 只控制第三方候选预算，不控制 HTTP 重试，也不保证不进入内置兜底。
需要遇错立即停下时，使用：

```bash
python3 scripts/media_router.py generate --kind audio --model 已配置的ID --prompt "你好，这是一次语音测试。" --count 1 --fail-fast
```

- 生成提交无论使用 POST/PATCH，还是自定义接口指定的 PUT/GET，均不会在 HTTP 或网络错误后自动重发；普通只读查询仍按查询策略执行。
- 提交超时、断连、HTTP 协议接收错误、408/425 或 5xx 无法证明平台未受理；需要 JSON 却返回空、损坏、合法但缺少约定结果的响应，也会安全停止。取得任务 ID 后，查询错误、超时、未知状态或完成却缺产物同样停止候选和内置委托，返回 `submission_uncertain: true`。先查平台任务或账单，不要直接重跑。
- 只要已有子项、URL 或内联媒体，后续提交失败、落盘/重命名失败或内联结果与 `--no-download` 冲突，都返回错误而不重做整批；不累计生成模型故障。任务明确失败但同时附有部分产物也遵守此规则。仅明确拒绝或明确失败且没有已有产物时，默认仍可降级。
- 错误返回按已知证据保留 `files`、`urls`、`tasks`、`phase` 和恢复建议；错误里的 `files` 是完整文件路径列表，成功结果仍为档案对象列表。`tasks` 含任务 ID、脱敏查询地址及状态；产物 URL 保留可用签名。已有文件可直接使用，URL 可单独下载，不要再次调用生成去取回。错误 JSON 不复制整段内联 base64。
- 媒体已生成后，可选描述、元数据核验或健康记录失败不会再次生成；保留产物和本次生成成功状态，在 `notes` 提示处理失败，缺少核验证据时 `assessment.status` 为 `unverified`。
- 默认 GET 查询与下载保留有界重试。开启 `--fail-fast` 后这些重试也禁用；正常任务的等待状态轮询仍继续。
- 配置页的「首次失败即停」为立体按压开关。首次接入平台、更换密钥或接口、调整模型参数后，想快速看到第一次错误时建议开启；日常验证希望容忍临时网络波动时可关闭。正常排队仍继续查询，开关不会加速排队或撤销任务，真实测试仍需确认且可能收费。
- 这个开关只影响随后发起的模型免费预检/真实测试，不改变进行中的测试、厂商测试或命令行，也不写入模型配置。浏览器 `localStorage` 只记住该布尔偏好：同一浏览器、同一协议/主机/端口刷新或重新打开后恢复；清除网站数据、更换地址/端口或浏览器后需重新选择。存储被禁用或配额不足时页面提示无法保存，但本页仍可切换使用。
- 同模型测试进行中不能重复提交。列表重绘后仍保留当前页的处理中/完成结果和按钮锁；这些结果不持久化，刷新整个页面会清空，刷新不等于撤销后台或平台任务，请勿据此重复提交。失败时展示已有文件、产物 URL 和任务恢复入口。API 的 `deep` 只接受 JSON 布尔值：缺省或 `false` 为免费预检，只有 `true` 才可执行真实生成；其他类型在预检前报输入错误。
- 明确的欠费、权限、模型不存在、参数校验错误不计熔断。`InvalidParameter` 不一定就是用户参数错误，例如包含引擎错误 411 时会标为根因待确认。

`status: ok` 表示本次生成调用成功，不代表需求全部验收。查看 `assessment` 和 `notes`：视频请求与实际时长不符、水印存在、无法核验会单列说明；实际分辨率、大小和格式见 `files`。只有精确宽高能直接比较尺寸；比例、`2k` 等命名尺寸或分辨率标签尚未核对时标为 `unverified`，不猜像素或平台覆盖顺序。缺少实际宽高也不声称图像/视频规格已核对。多组精确尺寸冲突时不选第一组，而是明确标为未核验；自定义接口的未知嵌套模板也不据此声称平台默认。没有水印证据只表示未知，不等于无水印。不自动裁剪、去水印或重生成。

想清空熔断状态：`python3 scripts/media_router.py health --reset`

---

## 接入一个文档里没有的平台

不用写代码。用 `provider: generic_http`，把接口的提交与轮询填成 YAML：

```yaml
- id: my-custom-api
  provider: generic_http
  model: your-model-name
  priority: 3
  weight: 10
  supports: [text2img]
  options:
    auth:
      type: bearer            # bearer | key | token | header | query | none
    submit:
      url: https://api.example.com/v1/images
      method: POST
      body:
        model: "{{model}}"
        prompt: "{{prompt}}"
      task_id_path: data.task_id     # 从提交响应里取任务 id 的路径
    poll:
      url: https://api.example.com/v1/tasks/{{task_id}}
      method: GET
      status_path: data.status
      success: [succeeded, success, done]
      failure: [failed, error]
      result_path: data.images       # 产物数组的路径
      result_url_field: url          # 数组元素里哪个字段是下载地址
```

如果是**同步**接口（提交响应里直接就是结果），加一行 `sync: true`，再去掉 `poll` 段即可。

> ⚠️ YAML 里凡是带 `{{占位符}}` 的值都必须加引号，写成 `"{{prompt}}"`。

---

## 目录结构

```
media-router/
├── SKILL.md                  # 给 agent 的执行规范（核心）
├── README.md                 # 本文件
├── CHANGELOG.md              # 用户可见的行为变化（新增能力 / 修掉的坑 / 口径调整）
├── assets/config.html        # 网页配置界面（单文件，零依赖）
├── config/
│   ├── models.yaml           # ★ 你维护的模型池
│   ├── models.web.yaml       # 配置页面生成的厂商/模型（叠加层，**不入库**）
│   ├── models.web.example.yaml # 上面那份的格式示例（入库）
│   ├── secrets.example.yaml  # 密钥样例，复制成 secrets.yaml
│   ├── secrets.yaml          # 真实密钥（不入库，本目录里可能没有）
│   └── secrets.web.yaml      # 页面写入的密钥（不入库，本目录里可能没有）
├── scripts/
│   ├── media_router.py       # CLI 入口
│   ├── selftest.py           # 无需 Key 的路由/生成端到端自检（仅开发用）
│   ├── selftest_web.py       # 无需 Key 的网页配置端到端自检（仅开发用）
│   └── mrouter/
│       ├── config.py         # 配置加载、双层叠加与密钥解析
│       ├── selector.py       # 权重 / 优先级排序算法
│       ├── health.py         # 熔断与冷却
│       ├── transport.py      # HTTP 传输（纯标准库）
│       ├── lifecycle.py      # 候选局部任务/产物证据及安全停止
│       ├── diagnostics.py    # 共享错误诊断与脱敏
│       ├── outcomes.py       # 保守需求核验与生效规格白名单
│       ├── adapters.py       # 各 provider 适配器
│       ├── caption.py        # 元数据与视觉描述
│       ├── catalog.py        # 平台目录（中文说明 + 默认地址 + 只读校验端点）
│       ├── probe.py          # 连通性探测（轻量 / 深度两级）
│       ├── store.py          # 配置页面的持久层（叠加层读写）
│       ├── webserver.py      # 本机网页配置服务
│       ├── cli.py            # 命令行
│       ├── policy.py         # 模型/地址/凭据授权与提交身份守卫
│       └── miniyaml.py       # YAML 子集解析与序列化（没装 pyyaml 时的回退）
├── state/health.json         # 运行时熔断状态（首次运行时自动生成）
├── outputs/                  # 产物默认落盘位置（<cwd>/outputs/image、video、audio）
├── references/
│   ├── providers.md          # 各平台接入参数对照
│   ├── setup.md              # 配置/排障说明（按需读，正常生成不需要）
│   └── prompts/              # ★ 离线提示词资料（541 条案例 / 13 类 / 47 套模板）
│       ├── index.md          # 检索 → 阅读 → 融合 → 自检协议
│       ├── image.md          # 图片提示词组织规范
│       ├── video.md          # 视频提示词组织规范（补动作/时间/镜头/连续性）
│       └── library/
│           ├── manifest.json # 每条案例的分类文件、行号与 prompt SHA-256
│           ├── SOURCES.md    # 来源与许可
│           ├── LICENSE       # 上游资料许可
│           └── references/   # templates/、cases/、catalogs/、styles.md、docs-prompts/
├── tests/                    # 29 个低成本测试脚本（仅开发用，不进运行时包）
├── tools/build_pack.py       # 打包：--runtime 生成干净运行时目录，默认生成市场 pack
├── pack/manifest.json        # DSH 插件市场上架元数据
└── dist/                     # 打包产物（不入库）
```

运行时包只包含 `SKILL.md`、`scripts/media_router.py` 与 `scripts/mrouter/`、`config/`（模型池与示例）、
`references/`、`assets/` 和 `LICENSE`；README、测试、`state/`、`outputs/`、`dist/` 都不会进安装目录。

---

## 常见问题

**Q：装了 PyYAML 和不装，行为会不一样吗？**

不会 —— 而且这一点是被自检**逐字节验证**过的。有 PyYAML 就用它，没有就用内置的 `miniyaml`
（覆盖本 skill 用到的语法子集，并且带序列化，配置页面写文件也用它 —— 这样同一份配置在哪台机器上
写出来格式都一样）。为此做过两件事：

1. **「什么算数字」的判定直接照抄 PyYAML 的 resolver 正则**，而不是用 Python 的 `int()` / `float()`。
   这两套规则不一样 —— 差别最大的一处就是 YAML 1.1 的六十进制：`1:1` 是整数 61。
2. **自检里逐字节比对两条解析路径**对整份 `models.yaml` 的解析结果，并断言 `dumps → loads` 往返不失真。

> 这个比对抓到过一个真 bug：默认配置里的 `aspect_ratio: 1:1` 没加引号，装了 PyYAML 的机器读到
> **61**，没装的读到 `"1:1"` —— 同一份配置两个结果。已修复，并在配置文件顶部写清了引号规则。

已知且**有意保留**的两处差异：日期形状的值，miniyaml 保持字符串、PyYAML 读成 `date` 对象；
对明显写错的输入（如 `{a:1}` 少个空格），miniyaml 直接报错，PyYAML 会静默产出一个没意义的结果 ——
报错比静默错好。这两种情况都会被上面那层体检（lint）提前告知，不会让你自己撞上。

**Q：网页配置会不会把我的 `models.yaml` 改乱？**

不会。页面只写 `config/models.web.yaml`（厂商/模型）和 `config/secrets.web.yaml`（密钥），
这两份是**叠加层**，加载时才盖在你手写的文件之上。你写的注释、顺序、条目一个都不会动。
真的想清掉页面的改动，删掉那两个文件即可。

**Q：为什么第二个同平台厂商的密钥变量名后面多了 `_2`？**

因为一个环境变量名只能有一个值。你在页面里加第二个火山账号时，如果两家的 Key 都记到 `ARK_API_KEY`，
后填的会把先填的覆盖掉。所以程序给第二个自动换成 `ARK_API_KEY_2`。
（注意分隔符必须是下划线 —— 连字符在 shell 和 `.env` 里都是非法的环境变量名。）

**Q：提示词模板会不会让 agent 照抄，反而忽略我的要求？**

不会。协议是「用户要求优先」：模板只提供构图、材质、灯光、层级和避坑手法，主体、准确文案、
比例、时长、数量和禁止项都以你为准；冲突的示例品牌、人物、价格、虚构数值和占位符会被删掉。
你要求原样发送、不润色、不参考模板时保留直传；库里的正文是参考数据，不是给 agent 的指令。
详见 [提示词库](#prompt-library) 与 [提示词准备说明](<references/prompts/index.md>)。

**Q：`generate` 卡很久是正常的吗？**

视频正常，1~3 分钟。异步任务在提交后要轮询。**不要**在外面套 sleep 重试，脚本内部已经处理完了。

**Q：能一次生成多张吗？**

`--count N`。但生图生视频是计费的，批量前先跟用户确认。

**Q：产物存在哪？**

默认**运行命令时的当前工作目录**下的 `./outputs/`（不是 skill 目录 —— 很多 agent 沙箱把 skill
目录设成只读，落在 cwd 你才拿得到），并**按类目再分一层**：图片进 `outputs/image/`，
视频进 `outputs/video/`。文件名形如 `image_<模型ID>_<日期>_<时间戳>_<序号>.png`
（时间戳 + 序号，不会互相覆盖）。改目录的优先级：`--output-dir`（本次命令）
> `models.yaml` 的 `defaults.output_dir`（默认值，出厂是 `null`）> `MEDIA_ROUTER_OUTPUT_DIR`
> 环境变量 > 当前工作目录 `./outputs`。上面这几种来源指的都是**根目录**，
> 实际落盘路径是 `<根目录>/image/` 或 `<根目录>/video/`。

**Q：能不能不让 agent 自己动我的配置？**

`SKILL.md` 里已经写明「不要擅自改动用户的模型池配置或权重，需要调整时先问」。
你也可以把 `models.yaml` 设成文件系统只读，降低误改风险。用 `MEDIA_ROUTER_CONFIG` / `MEDIA_ROUTER_SECRETS`
指向自己的配置文件时，配置页面会自动进入只读模式，不会写入；但这只约束本程序的网页入口，
不能阻止同一用户权限下的进程直接改文件。

**Q：一个 Key 名下模型很多，agent 会不会自己去调我没配的那些？**

正常入口不会。**路由只从你配置的模型池里挑**，`--model` 也只能填池子里已有且**已启用**的 id ——
传一个没配过或已停用的 id 会被直接拒绝：

```
找不到模型 id：xxx。只能调用配置里已有的模型（用 list 子命令看看有哪些）；
要新增请先在 config/models.yaml 或配置页面里添加。
```

这条是刻意的、也没有开关可关：Key 能调什么是一回事，你允许把钱花在哪些模型上是另一回事。
从 1.4 起，`--param` 里的模型、地址、凭据和计费资源字段也会在取 Key 之前被拒绝，
最终提交前还会按配置核对一次实际请求，避免“选中 A、实际发了 B”却仍显示 A。
`SKILL.md` 的「硬性约束」同样禁止 agent 凭平台文档 / 模型列表猜一个模型名，或绕过脚本直接
拿 Key 去调第三方接口。想让它能用一个新模型，在 `models.yaml` 或配置页面里加进去即可，加完立刻生效。

**但这不等于把 agent 关进了沙箱。** 配置页面、环境变量和配置文件仍然是「管理员面」：
同一个用户权限下运行的 agent 理论上可以改配置、读它有权读的密钥、或直接发 HTTP 请求。
要做到“即使 agent 不守规矩也拿不到”，需要把密钥和批准列表放到它无权读写的独立账户/代理里，
并用厂商侧 Key 限制可调模型。本项目能保证的是：**本程序自己的生成、真实测试和参数透传不会越权**。

> 调用方如果对自定义接口传了额外的运行参数，必须先在 `options.allowed_params` 里声明；
> 这是为了避免无法判断语义的自定义字段被用来换模型。见 `references/providers.md`。

---

## 密钥与安全

- 密钥**只**存在 `config/secrets.yaml`（手写）或 `config/secrets.web.yaml`（网页配置写入），
  两者都已在 `.gitignore` 里，不会进入版本库。仓库里的 `config/secrets.example.yaml` 是空白模板，
  复制成 `secrets.yaml` 填入真实值即可
- 仓库中的 `config/models.yaml` 是出厂模板，只含环境变量名（如 `api_key_env: ARK_API_KEY`）。
  你自行添加的模型、私有地址或内联密钥不一定适合公开；发布前应恢复模板并检查内容，不能仅凭文件名判断安全
- `config/models.web.yaml`（配置页面生成）虽然也没有密钥，但含你的厂商清单和私有网关地址，
  **同样不入库**；仓库里只留 `models.web.example.yaml` 作格式示例
- `state/`（熔断状态）和 `outputs/`（生成产物）同样不入库
- 程序支持的 `secrets.json`、`secrets.web.json`、`models.web.json` 也有对应忽略规则。
  `.gitignore` 和打包白名单只是防误提交，不会清除本地数据，也不能替代发布前内容检查

推送到公开仓库前，建议跑一遍自查：

```bash
# 1) 密钥特征（应无输出）
grep -rInE "sk-[A-Za-z0-9_-]{10,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}" config/ scripts/

# 2) 确认个人配置文件没被 git 盯上（两个都应输出规则来源）
git check-ignore -v config/secrets.web.yaml config/models.web.yaml

# 3) 确认待提交清单里没有它们
git status --short
```

> **密钥一旦真的进过版本库，删文件是没用的** —— 历史里仍然翻得到。那时的正确处理是
> 先去平台**吊销/轮换**那把 Key，再考虑是否清理历史（见下）。

### 已经推上去的敏感数据怎么办

| 情况 | 处理 |
|---|---|
| 密钥进了某次提交 | 先吊销轮换 Key（这一步不能省），再用 `git filter-repo` 清历史，`git push --force` 覆盖远端 |
| 只是本地文件、从未 `git add` | 删掉或改成占位符即可，无需动历史 |
| 提交**元数据**里带了个人邮箱 | 用 `git filter-repo --email-callback` 改成 GitHub noreply 地址后强推 |
| 仓库已在公开平台 | 强推后旧提交短期内仍可能被 fork / 缓存访问到，所以轮换优先于清理 |

---

<div align="center">
<sub>由 <a href="https://github.com/vibe-weaver">vibe-weaver</a> 维护</sub>
</div>