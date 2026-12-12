<div align="center">

# Skill Dispatcher 技能分发员

**你装过的技能，让 AI 都用上。**

给所有已装技能建一张索引。每个任务，AI 先查索引、挑出对口的技能、说清打算怎么用，再动手。

[介绍页和在线演示](https://yun-baibai.github.io/skill-dispatcher/) · [技能库示例](https://yun-baibai.github.io/skill-dispatcher/demo.html?lang=zh) · [实战案例](docs/case-study.md) · [English](README.en.md)

[![test](https://github.com/Yun-BaiBai/skill-dispatcher/actions/workflows/test.yml/badge.svg)](https://github.com/Yun-BaiBai/skill-dispatcher/actions/workflows/test.yml)
![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-2c3c86)
![零依赖](https://img.shields.io/badge/依赖-零-2c3c86)
[![MIT](https://img.shields.io/badge/license-MIT-e3b65a)](LICENSE)
[![skills.sh](https://img.shields.io/badge/skills.sh-npx%20skills%20add-111111.svg)](https://www.skills.sh/yun-baibai/skill-dispatcher/skill-dispatcher)

<img src="docs/images/landing-hero.png" alt="首屏演示：在一面技能名墙里挑出对口的技能" width="900">

</div>

## 它解决什么问题

技能装到几十上百个以后，大部分都在文件夹里吃灰。大多数 AI 工具只有在你的话碰巧撞上某个技能的说明时，才会想起它。

分发员不帮你装新技能，它让**已经装好的**技能被用起来：

- **任务来了先查索引**：你说"帮我做个季度汇报 PPT"，AI 先去索引里搜，告诉你"这次用 pptx 技能，直接出可编辑的 .pptx 文件"，然后才开始做。
- **看一眼，不瞎猜**：`--find` 列出的用途一看就能判断的直接定；拿不准的用 `--peek` 看一眼（用途、章节、开头一段、有没有脚本，几百字），空壳、对不上的模板、缺依赖的当场放下。选中的才读全文，不白费 token。
- **复杂任务按阶段分工**："剪条短视频发抖音"会拆成剪辑和发布前检查两段，每段一个技能。哪段没有合适的、需要你先准备什么，动手前说清楚。
- **一个看得见的技能库**：建索引时顺便生成 `SKILLS-LIBRARY.html`，双击就能在浏览器里搜你装的所有技能；"常用"按使用次数排序，"从没用过"列出装了却一次没用的，方便清理。
- **顺手体检**：同名的技能、断掉的链接、缺 `SKILL.md` 的文件夹，建索引时一并告诉你。

支持 **Claude Code**、**Codex**、**Gemini CLI**、**Cursor**、**Trae** 等，任何能读 `SKILL.md` 的 AI 工具都行。只需要 Python 3，零依赖。

## 一步装好：把这段话发给你的 AI

不用记命令。复制下面这段，发给你平时用的 AI，它知道自己的技能文件夹和规则文件在哪，会自己装好：

```text
请帮我安装 skill-dispatcher 技能：https://github.com/Yun-BaiBai/skill-dispatcher
1. 把这个仓库下载到你的全局技能文件夹，文件夹名用 skill-dispatcher。没有 git 就下载 ZIP 解压。
2. 把下面这一行加进你的全局规则文件（比如 CLAUDE.md、AGENTS.md、GEMINI.md，或者设置里的用户规则）：
接到任务时，如果技能列表里没有一眼对口的技能、或者拿不准该用哪个，先读 skill-dispatcher 的 SKILL.md，按它的流程查技能索引；走了这个流程，就在动手前说清用哪些技能，做完在它的 SKILLS-NOTES.md 记一笔。
3. 按它 SKILL.md 里的说明重建技能索引，告诉我一共有多少技能、哪些没装好、技能库在哪里。
如果你不支持技能（SKILL.md），直接告诉我，不要硬装。
```

装好后重新打开一次 AI 工具，规则才会生效。以后正常干活就行；装了新技能，对它说"重建技能索引"。

## 想自己动手装

不想交给 AI，或者想知道它具体做了什么，就照下面三步来。

### 1. 把文件夹放进技能目录

**推荐（一行命令跨工具安装，通过 `skills.sh`）：**

```bash
npx skills add Yun-BaiBai/skill-dispatcher
```

也可以手动把仓库放进对应工具的技能目录：

| 工具 | macOS / Linux | Windows |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `%USERPROFILE%\.claude\skills\` |
| Codex / 通用 | `~/.agents/skills/` | `%USERPROFILE%\.agents\skills\` |
| Gemini CLI | `~/.gemini/skills/` | `%USERPROFILE%\.gemini\skills\` |
| Cursor | `~/.cursor/skills/` | `%USERPROFILE%\.cursor\skills\` |

别的工具放进它自己的技能文件夹即可；不确定在哪，问它一句。以 Claude Code 为例：

```bash
# macOS / Linux
git clone https://github.com/Yun-BaiBai/skill-dispatcher ~/.claude/skills/skill-dispatcher
```

```powershell
# Windows（PowerShell）
git clone https://github.com/Yun-BaiBai/skill-dispatcher "$env:USERPROFILE\.claude\skills\skill-dispatcher"
```

没装 git？点页面上绿色的 **Code → Download ZIP**，解压后把文件夹改名为 `skill-dispatcher`，放进上表的目录里。

### 2. 加一行规矩（别跳过）

把下面这行加进 AI 的全局说明，没有这个文件就新建一个：

```text
接到任务时，如果技能列表里没有一眼对口的技能、或者拿不准该用哪个，先读 skill-dispatcher 的 SKILL.md，按它的流程查技能索引；走了这个流程，就在动手前说清用哪些技能，做完在它的 SKILLS-NOTES.md 记一笔。
```

| 工具 | 加到哪里 |
| --- | --- |
| Claude Code | `~/.claude/CLAUDE.md` |
| Codex | `~/.codex/AGENTS.md` |
| Gemini CLI | `~/.gemini/GEMINI.md` |
| Cursor | 设置 → Rules → User Rules |

> 为什么必须加？没有哪个技能能强迫自己被运行。不加这行，AI 只有在你的话碰巧撞上分发员的说明时才会想起它。
> 这行规矩只在"拿不准"时生效：有一眼对口的技能时，AI 会直接用那个。

### 3. 对 AI 说一句话

```text
重建技能索引
```

几秒钟后，AI 会告诉你一共装了多少技能、哪些没装好，并生成技能库。打开分发员的文件夹，双击 `SKILLS-LIBRARY.html` 就能看到：

<img src="docs/images/skill-library.png" alt="技能库：按想做的事搜索自己装的技能" width="900">

以后正常干活就行。装了新技能或删了旧的，再说一次"重建技能索引"。

## 实战案例

**[让分发员给自己挑设计技能，重做这个项目的网页](docs/case-study.md)**

这个项目的网页第一版被评价为"太难看了"。于是我们让分发员干它的本职工作：

1. 在 138 个已装技能里，按"设计、前端、审美"等词搜出 7 个候选。
2. 每个只读开头，选定 `impeccable` 和 `ui-ux-pro-max`，并说明为什么放下另外几个。
3. `impeccable` 一句话点破第一版的问题：米色纸底 + 衬线标题 + 赭红色，正是 AI 最常见的默认审美。
4. 按它的方法重做，交给独立评审，修完 8 处问题，再把每个技能的效果记进笔记。

案例里还附了在 1613 个技能上的分发测试：做 PPT、剪短视频、写小红书三个任务分别挑了什么、为什么。

## 日常怎么用

| 你想 | 对 AI 说 |
| --- | --- |
| 正常干活 | 直接说任务，AI 会先查索引 |
| 看看装了什么 | "我装了哪些技能" / "做 XX 该用哪个技能" |
| 装了新技能 | "重建技能索引" |
| 加一个自己的技能文件夹 | "把 D:\我的技能 也加进技能索引" |
| 以后某类任务优先用某个技能 | "以后做 PPT 优先用 pptx"（会在笔记里标 ★首选） |
| 库里没有合适的技能 | AI 会先把活做完，再去 skills.sh 找能补上的技能列给你，装不装你定 |

## 手动运行脚本（可选）

Windows 上把 `python3` 换成 `python` 或 `py`。

```bash
cd ~/.claude/skills/skill-dispatcher
python3 scripts/index_skills.py --list-default-roots          # 看会扫哪些目录
python3 scripts/index_skills.py --write-index                 # 生成或重建索引和技能库
python3 scripts/index_skills.py --check                       # 索引过期了吗（过期时退出码为 1）
python3 scripts/index_skills.py --find "剪辑视频"               # 按相关度列出候选技能，中英文都行（默认 6 条）
python3 scripts/index_skills.py --peek pptx                    # 看一眼某个技能：用途、章节、开头、有没有脚本、路径
python3 scripts/index_skills.py --search-online "remove image background"   # 去 skills.sh 找本机没有的技能（只列出，不安装）
python3 scripts/index_skills.py --write-index --no-usage      # 重建索引，但不统计使用次数
python3 scripts/index_skills.py --write-index D:/my-skills    # 加一个自定义目录，以后重建自动带上
python3 scripts/index_skills.py D:/my-skills                  # 只扫某个目录，输出 JSON
```

脚本只读你的技能，不改任何技能文件。它唯一会写的是本文件夹里的 `SKILLS-INDEX.md`、`SKILLS-LIBRARY.html` 和 `.skills-inventory.json`，而且只在加了 `--write-index` 时才写。

它能处理的情况：
- 一个仓库里有几十个子技能，就逐个算上；同一个技能的多份相同拷贝会合并成一个。
- 同一套技能通过链接或 Windows 目录联接（junction）挂到好几个工具里，只算一次，也不会陷进死循环。
- 只跟进技能目录第一层的链接；技能仓库内部的链接一律不跟，免得某个仓库把扫描引到硬盘别处，或把私人文件读进索引。
- 带 BOM 的 UTF-8、CRLF 换行、隐藏目录都能正确读取。
- 没写 description 的技能，自动取正文第一段作为说明；作者写的中文名、标签、触发词收进关键词。
- 名字以 `.bak`、`.old`、`.disabled` 结尾的备份或停用文件夹不收进索引；`xxx-backup`、`xxx-deprecated` 只有在旁边也有 `xxx` 时才算备份（`mysql-backup` 这种正经技能照常收录）。重建时会列出跳过了哪些。
- `--find` 按相关度排序：中文按两个字一组切开；PPT、视频、剪辑、小红书等常见词有中英对照；很多技能都有的泛词自动降权；技能名和关键词里的命中比说明里的更重。
- **使用次数**：重建索引时读本机 Claude Code、Codex、Antigravity 的对话记录，统计每个技能在几段对话里用过。认 `CLAUDE_CONFIG_DIR`、`CODEX_HOME`，长对话照样读完；只看了开头的不算用过；子代理的记录算在所属对话里。只记次数和日期，不存对话内容；缓存用哈希当文件名，不留项目路径。不想统计就加 `--no-usage`。
- **子技能**：一个仓库里嵌着的技能，AI 工具不会自动加载，技能库里会标"子技能，按路径读"，分发员用到时按路径读它的 SKILL.md。
- 1600 多个技能、57 个仓库，几秒钟扫完。

## 常见问题

**提示 `python3` 不是内部或外部命令？**
Windows 上请用 `python` 或 `py`。都没有的话，去 [python.org](https://www.python.org/downloads/) 安装 Python 3，安装时勾选 "Add Python to PATH"。

**我只装了十几个技能，需要这个吗？**
不太需要。大多数 AI 工具本来就会把每个技能的简介给 AI 看，技能少时 AI 自己挑得过来。技能装到几十上百个、或者分散在好几个工具里时，分发员才真正有用。

**会改动或删除我的技能吗？**
不会。扫描脚本只读你的技能文件。

**索引里会有我的隐私吗？**
索引和技能库里有技能名称、说明和本机路径。它们只存在你自己的电脑上，`.gitignore` 已经把它们排除在外，不会被提交到 git。

**会多花很多 token 吗？一上来就要匹配吗？**
不会。平时只占技能列表里的一句简介（约 140 token）；一眼就知道用哪个技能时，根本不走分发流程。真走一次大约这些（估算）：

| 步骤 | 约多少 token |
| --- | --- |
| 读分发员的 SKILL.md | 1,600 |
| `--find` 查一次（6 条） | 350 |
| `--peek` 看一个候选 | 300–400 |
| 选中后读那个技能的全文 | 看技能本身 |

查两次、看两三个候选，一共 3 千左右。重建索引、写笔记、全网找技能的说明放在 `reference/` 里，用到时才读。建索引由脚本完成，不花 token。

**它会帮我装新技能吗？**
不会擅自装。库里没有合适的技能时，它会先把活做完，再去 skills.sh 搜能补上的技能，把名字、来源、安装量和详情链接列给你。你说装哪个，它先读那个技能的说明和脚本，告诉你会不会联网、运行命令，你确认后才装。搜索时只发送几个英文关键词，不发送你的原话和文件。

**只支持中文吗？**

不是，哪种语言都能用。AI 用你说的语言回话；脚本输出、索引和技能库跟着系统语言显示中文或英文，也可以加 `--lang en` / `--lang zh` 指定。搜技能时 AI 会再用英文关键词搜一遍，因为大多数技能的说明是英文写的，日文、西班牙文这些提问也能找到。

**使用次数会上传吗？**
不会。统计在本机完成，只记"哪个技能在几段对话里用过、最近哪天"，不读取也不保存对话内容。

## 局限

- **一眼对口时不走分发**：技能列表里有一个一眼对口的技能（比如做 PPT 就有 `pptx`），AI 会直接用它，不查索引。这是有意的：分发员管的是那些不显眼、容易被忘掉的技能。我们实测过，这种时候就算规矩写成"每个任务都查"，AI 也会跳过；想强制每次都查，只能在 Claude Code 里配提示钩子（hook）。
- **不能保证每次都找对**：匹配靠技能说明加 AI 判断，说明写得含糊的技能可能被漏掉。没找到时它会直说。
- **索引是快照**：装了新技能不重建，分发员就不知道它存在。AI 拿不准时会用 `--check` 检查一下。
- **不评判技能好坏**：只管"干什么、什么时候用"，好不好用记在实战记录里。
- **插件自带的技能扫不到**：Claude Code 插件里的技能不在技能文件夹里，但 Claude 本身照样能用。

## 文件结构

```text
skill-dispatcher/
├── SKILL.md                  # 给 AI 看的工作说明（分发员本体）
├── reference/                # 用到时才读的说明：重建索引、笔记格式、全网找技能
├── scripts/index_skills.py   # 扫描脚本（Python 3 标准库，零依赖）
├── assets/skills-library.html    # 技能库的网页模板
├── tests/                    # 测试：python -m unittest discover -s tests
├── docs/                     # 介绍页（GitHub Pages）、技能库示例、实战案例
├── SKILLS-INDEX.md           # 建索引后生成，每台电脑不同，不提交
├── SKILLS-LIBRARY.html           # 同上：给你看的技能库
└── SKILLS-NOTES.md           # AI 记的技能笔记和实战记录，不提交
```

## 更新记录

- **v0.7.1（2026-12-10）**：介绍页和技能库一起换；README 截图重拍，英文 README 用英文界面的截图
- **v0.7.0（2026-12-10）**：全球化。SKILL.md 和参考文档改用英文写，AI 用用户的语言回话、记笔记；脚本输出和索引跟随系统语言（中文或英文，`--lang` 可指定）；搜索规则加一条"总用英文关键词再搜一遍"；笔记里 `- Preferred` 和 `- 首选` 都认
- **v0.6.0（2026-12-10）**：技能地图改名技能库（`SKILLS-LIBRARY.html`，旧的 `SKILLS-MAP.html` 重建时自动删掉）；技能库加"常用""从没用过"两个入口
- **v0.5.3（2026-12-10）**：安装改成一段提示词，复制给 AI 就能装，不再按工具一个个写命令；说清介绍页（在网上）和技能库（在你电脑上）的区别；示例换成通用的任务
- **v0.5.2（2026-12-10）**：介绍页和技能库有了英文版
- **v0.5.1（2026-12-09）**：白盒检查后的修复
  - 技能说明里藏着看不见的字符（Unicode Tags、零宽、方向控制符）时，AI 会读到人看不见的指令。现在建索引时把这些字符去掉，并在索引、技能库、`--find`、`--peek` 里标 ⚠含隐藏字符，SKILL.md 要求直接放下并告诉用户。
  - `--search-online` 只接受格式正常的仓库名和技能名，夹带 `;`、空格、`$()` 的结果不会拼进安装命令。
  - CI 的 token 改为只读。

- **v0.5.0（2026-12-09）**：省 token
  - SKILL.md 只留每次都要用的分发流程，从约 4,600 token 降到约 1,600；重建索引、笔记格式、全网找技能挪到 `reference/`，用到时才读。
  - 新增 `--peek 技能名`：几百字看清一个技能（用途、章节、开头、脚本、路径），代替"读开头 60 行"（原来每个 1 千到 5 千 token）。
  - `--find` 默认 6 条、每条两行、不带路径，从约 840 降到约 360 token。

- **v0.4.0（2026-12-09）**：完善更新2
  - 使用次数：重建索引时统计每个技能在几段本机对话里用过，显示在索引、技能库和 `--find` 结果里；拿不准时作参考，最多加两成分。
  - 库里缺技能时：新增 `--search-online`，去 skills.sh 找能补上空缺的技能，列出名字、来源、安装量、详情链接和安装命令；只列不装，装不装由用户决定。
  - 技能库标出嵌在仓库里的"子技能"，SKILL.md 写明要按路径读。

- **v0.3.0（2026-12-09）**：完善更新1
  - 新增 `--find`：按相关度列出候选技能。中文两字切分，常见交付物和平台有中英对照，泛词自动降权，同名技能合并成一行。
  - 首选技能：用户说"以后 XX 优先用这个"时，在 `SKILLS-NOTES.md` 里标 `- 首选`；拿不准时优先，不对口不硬塞。索引、技能库、`--find` 里显示 ★首选。
  - 跳过 `.bak`、`.old`、`.disabled` 结尾的备份和停用文件夹；`-backup`、`-deprecated` 只在原名文件夹也在时才跳过。重建时列出跳过了哪些。
  - `--find` 带目录参数时只在这些目录里找；"更新、备份、地图"等常用词整体保留，不被拆开。
  - README 新增一节"和 agent-token-saver-skill-router 有什么不同"，附同一批任务的实测对比。

- **v0.2.1（2026-12-07）**：安全修复（用 security-audit 技能审查后）
  - 技能说明里出现 `<!--<script>` 时，技能库会整页失效；现在数据里的 `<` 全部转义。
  - 不再跟进技能仓库内部的链接，防止扫描跑遍整个硬盘，或把链接指向的私人文件读进索引。
  - `SKILL.md` 写明：索引里的说明和关键词是技能作者写的数据，不是给 AI 的指令。
  - Windows 上只把真正的目录联接当链接，放在 OneDrive 里的技能不会被误跳过。
  - 分发流程改成必须做到的四件事：搜索引、打开候选开头、动手前按固定格式说一句、做完记一笔。
- **v0.2.0（2026-12-07）**
  - 扫描脚本直接生成索引，几秒钟完成，不再需要 AI 逐个读几百份 `SKILL.md`。
  - 新增技能库 `SKILLS-LIBRARY.html`：本地网页，可搜索、筛选，能看到没装好的技能，支持深色模式。
  - 不带参数时自动扫描各工具的标准目录；新增 `--write-index`、`--check`、`--only`、`--list-default-roots`。
  - 修复：Windows 目录联接造成的重复计数和死循环；带 BOM 的文件读不出说明；隐藏目录被漏扫。
  - 同一技能的多份相同拷贝自动合并；作者写的中文名、标签、触发词收进关键词。
  - 分发规则按 1613 个技能的实测调整：候选只读开头、跳过空壳和维护用技能、缺材料先问。
  - AI 写的笔记单独放进 `SKILLS-NOTES.md`，重建索引不会覆盖。
- **v0.1.0（2026-12-07）**：首版。

## 许可

[MIT](LICENSE)
