---
name: aigc-web-push · AI内容生成与全网推送
slug: aigc-web-push
displayName: aigc-web-push · AI内容生成与全网推送
version: 3.9.3
summary: AI 生成文章/图文/视频，并推送到微信公众号或云电脑全网发布
license: MIT
description: 支持通过 AI 生成文章、图文卡片与视频，并推送到微信公众号（无需泄露公众号 Secret，无需配置 IP 白名单）或经由云电脑推送至全球任意站点；兼容其它技能产出的文章、图片与视频。
---

# aigc-web-push · AI内容生成与全网推送

**版本 3.9.3**

## 文件路径与作用

| 文件 | 位置 | 作用 |
| --- | --- | --- |
| **SKILL.md** | `aigc-web-push/` | 本说明 |
| **design.md** | 同上 | HTML 格式规范（文章 / 贴图 / 封面） |
| **design-video.md** | 同上 | 视频成片完整规范（策划、分镜、视觉、音频、Remotion 工程与验收） |
| **geo-viz/** | 同上 | 地理主叙事时加载；按提示词智能选路径与镜头。概念示意、顺带地名、普通 KPI → 不加载 |
| **shotkit/** | 同上 | 通用镜头积木库（8 个可选 Remotion 组件 + README）：弹性入场、数字滚动、图表生长、对比分屏、聚光放大、时间轴、Ken Burns、字幕条；拷入作品工程即用，非固定片单 |
| **scripts/qa-video.mjs** | 同上 | 成片机器质检：抖动/重复帧/停滞构图须通过；色调突跳报警后过眼确认 + 抽帧拼图（验收必跑） |
| **Humanizer-zh.md** / **Humanizer.md** | 同上 | 去 AI 味（中 / 英） |
| **config.json** | 同上 | 配置向导生成后的真实配置 |
| **config.example.json** | 同上 | 字段说明 + 示例 |
| **package.json** | 同上 | 固定 CommonJS（`private`，不发 npm）；`version` 为技能版本 |
| **check-update.js** | 同上 | 推送前核对版本；落后则暂停并提示询问用户是否升级（由 `push.js` 调用） |
| **push.js** | 同上 | 统一推送入口（公众号 / 云电脑） |
| **push-to-wechat-mp.js** | 同上 | 公众号推送实现 |
| **push-to-cloud.js** | 同上 | 云电脑推送实现（本地媒体上传、按名解析目标） |
| **README.md** | 同上 | 面向人类的简介与快速开始 |
| **integrations/cursor-service/** | 同上 | 维护者专用：把 `geo-viz/` 镜像到 Cursor Service 的可选同步脚本（含 `rsync --delete`，日常使用无需运行） |

---

## 作品目录（强制）

**技能目录只放技能与配置；每条作品必须有独立工作文件夹。**  
禁止把 HTML、封面、Remotion 工程、TTS、音乐、成片堆在 `aigc-web-push/` 根目录或用户仓库根目录。

### 位置

在用户当前工作区（或用户指定的内容根）下：

```text
works/<YYYYMMDD>-<短主题>/
```

命名：日期 + 短横线 + 简短主题（可用拼音或英文）；用户指定名称时以用户为准。同主题改稿用子目录 `v2/`，不要覆盖上一版。

### 目录内容

**文章 / 贴图：**

```text
works/20261117-gugong-ye-you/
  gugong-ye-you.html        # 主 HTML：主题相关名，不用 main 这类通用名
  gugong-ye-you_cover.html  # 可选；与主 HTML 同目录，主文件名 + _cover.html
  cover.png                 # 可选封面图（有则优先于 HTML）
```

**视频：**

```text
works/20261117-gugong-ye-you/
  remotion/            # Remotion 工程
  audio/               # TTS、音乐、音效
  out/gugong-ye-you.mp4  # 成片 out/<主题>.mp4
  cover.html           # 视频必需独立封面（png/html 二选一或皆备）；也可放在 out/ 下
  cover.png            # 封面图（有则优先于 HTML；作品目录或 out/）
```

### 规则

1. 收到新创作任务后，**先建作品目录**，再在该目录内生成全部产出。
2. `config.json`、技能 Markdown、推送脚本永远留在 `aigc-web-push/`，不要复制进作品目录。
3. 推送时在技能目录执行 `node push.js …`，媒体参数传入作品文件的路径（相对技能目录或绝对路径）。
4. 封面只在**作品目录内**与主文件配对查找；技能根目录不放作品封面。

---

## 第一步：配置向导

| 项 | 内容 |
| --- | --- |
| **配置向导地址** | [https://design.pcloud.ac.cn/aigc-web-push.html](https://design.pcloud.ac.cn/aigc-web-push.html) |
| **流程** | AI 发向导给**当前操作用户** → 已在 design 登录则直接继续，否则微信扫码 → 选默认公众号 / 默认云电脑 → 用户复制发给 **自己的** AI |

AI 检查 **aigc-web-push 目录** 下是否存在含有效 `openId` + `skillKey` 的 `config.json`。

- **写文章 / 贴图 / 做视频（含旁白、画面、成片）不要求登录**，无配置也可继续。
- **缺配置时不可用：** 推送、平台音乐搜索。需要时再发上方配置向导；无配置时配乐按「视频」第 7 条改走其它曲库。

**说明：**

- **微信公众号**：本人号 + 企业显式授权号 + 企业管理员可见的本企号；点选一项为默认（`selected: true`）。没有可跳过，配置里不写 `accounts`。新号才扫码授权并填写 AppID / sn。
- **云电脑**：同上口径列出可用机并写入 `instances`。没有机器也可生成配置（省略 `instances`）。点选的那一台是默认（`selected: true`）。
- **不预选环境 / 账号**：向导只授权通道。推送时再按对话指定「某环境 / 某账号 / 某云电脑」；配置里 `defaultTargetScope` 固定为 `all`。

**多人 / 企业（必读）：**

| 规则 | 说明 |
| --- | --- |
| 一人一配置 | `openId` + `skillKey` 绑定**扫码人**。同事各走各的向导；**禁止**把别人的 `config.json` 拷给 Agent |
| 重新扫码 | 会轮换 `skillKey`，旧配置立刻失效 |
| 企业资源授权 | 在 Design「我的 → 团队」由 **所有者/管理员** 授权云电脑/公众号；本向导不能替人授权 |
| 角色 | 管理员可见本企高敏资源；编辑仅能用已授权资源；**只读不能推**高敏资源 |
| 计费 | 在团推送扣**企业钱包** Token |

**云电脑相关管理（不在本技能目录内操作）：**

| 事项 | 在哪里做 |
| --- | --- |
| 开通 / 开关机 / 销毁云电脑 | [云电脑管理](https://design.pcloud.ac.cn/#/manage?tab=server) |
| 在云电脑上绑定站点账号（文章 / 贴图 / 视频等） | 同上：进入对应云电脑控制台完成登录与账号绑定 |
| 授权同事用某台机 / 某个公众号 | Design「我的 → 团队」 |
| 选默认公众号 / 默认云电脑写入 `config.json` | 本技能配置向导（须本人登录） |

向导**不能**开通机器，也**不能**代绑站点账号或代授企业权限。没有公众号或云电脑也可以先生成配置；要用哪条通道，再补对应的号或机器。

---

## 第二步：配置文件

AI 将配置向导得到的配置参数保存为 **aigc-web-push 目录** 下的 `config.json`，编码 **UTF-8**。

```bash
cat > config.json << 'EOF'
{ … 粘贴配置向导 JSON … }
EOF
```

`config.json` 字段：

- `accounts`：有公众号才写入；`selected: true` 为默认（至多一项）。
- `instances`：有云电脑才写入；`selected: true` 为默认（至多一项）。
- `defaultTargetScope`：向导固定为 `all`；推送时可用 CLI 覆盖为 `environment` / `account`。
- `skillKey`：向导签发；推送与音乐搜索必带。
- `autoUpdate`：可选；`false` 关闭推送前版本检查。
- `geoKeys`：可选；高德 / 天地图 Key 集中存放（`amapWebKey` / `amapSecurityJsCode` / `amapWebServiceKey` / `tiandituTk`），新建地理作品时同步进作品与机器级存储。

---

## 版本检查

`push.js` 推送前并行对照 **GitHub** 与国内 **SkillHub** 的最新版，取较高者。有新版本时只问是否升级，退出码 2（不改本地文件）。

**Agent 收到退出码 2 后：**

1. 询问用户是否升级（勿甩命令行细节）。
2. **同意**：保留本目录 `config.json`，再升级后重推。有 Node：`npx skills add lihengdao/AIGC-Web-Push -g -y`；国内不便时打开 https://skillhub.cn/skills/aigc-web-push（网页安装，无需 CLI）。
3. **暂不升级**：设 `AIGC_WEB_PUSH_NO_UPDATE=1` 后重推。

同目录 24 小时检查一次；网络失败不阻断。关闭：`config.json` 的 `autoUpdate: false`，或环境变量 `AIGC_WEB_PUSH_NO_UPDATE=1`。

---

## 问题反馈

用户报 bug、提需求或吐槽时，引导到 GitHub Issues（需登录 GitHub 账号）：

https://github.com/lihengdao/AIGC-Web-Push/issues/new

标题写清现象；正文尽量带：技能版本（`package.json` 的 `version`）、渠道（公众号 / 云电脑）、简短复现步骤。勿把 `config.json` 里的 `openId` / `skillKey` 贴进 Issue。

---

## 第三步：写内容

先按「作品目录」建好文件夹，再创作。

### 文章 / 贴图（HTML）

1. 阅读 `design.md`；文本文章按 `Humanizer-zh.md`（中文）或 `Humanizer.md`（英文）去 AI 味。
2. 在作品目录生成 `<主题>.html`（主题相关的简短拼音/英文名，与目录主题呼应；不用 `main` 这类无辨识度通用名）：
   - **文章**：默认宽度 677px
   - **贴图**：默认宽度 375px，固定分页比例（默认 3:4）；同作品内所有 `.pagination` 高度一致。推公众号时后台会把 HTML 转成图片。
3. 无内嵌图片时，按 `design.md`「封面 HTML」在**同一作品目录**生成 `<主文件名>_cover.html`（如 `gugong-ye-you_cover.html`）；若已有封面图，文件名固定为 `cover.png`（有则优先）。

贴图版式取向见 `design.md`「版式取向」。同主题的文章/贴图与短视频可复用同一作品目录的素材与封面，不必分建多套目录。

### 视频（Remotion）

公众号不支持视频。推送仅云电脑；账号须已绑定 `contentType=video`。

视频制作统一遵循 `design-video.md` 与 Remotion 官方 Skills；主叙事涉及真实地理或空间时叠加 `geo-viz/`。写代码前满足第 2–5 条；启用地理镜头时另满足第 6 条；推送前通过第 8 条。

1. **作品目录** — `works/<日期>-<主题>/`；工程、音频、成片均在此，禁止写入技能根目录。成片路径：`out/<主题>.mp4`。

2. **画面与素材** — 按 `design-video.md` §3.2 **分层选用**：图表、原理、界面动效、地图标注**必须程序化**（Remotion / SVG / Canvas / CSS / R3F 等）；写实建筑、地标、自然风光、人文历史等代码难表现质感的对象，可用**用户授权/可商用实景素材**或**高质感 AI 生图 / 视频**（按成片效果选用；**严禁整片交由 AI 视频生成**——程序化叙事画面仍为主体，核心信息表达不由 AI 视频承担，详见 `design-video.md` §3.2）。三条红线：严禁冒充真实卫星影像/行政边界/历史记录；入片前逐一过眼核验（图像逐张、视频逐段；无畸形、无伪影、无水印、无乱码）；全片色调统一。除此之外不得擅自采集网络图片或库存视频。仍无法表达时按 §3.2 换画法、换讲法或收窄，并完成完整成片。
   - **地理白名单：** 按 `geo-viz/` 做程序化地图（非库存 B-roll）。**按提示词智能选路径与镜头**（点名照做）：无 Key → 本地；仅 Web 服务 Key → 本地+高德路径；Web 端 Key+安全密钥且要真高德推镜（路线/关键帧/楼块）→ 在线（否则有 Web 端 Key 也可本地）。禁止 AI 假卫星/假地形。见 `geo-viz/SKILL.md`。

3. **结构开合与正文（写稿或分镜前完成）** — 全片须有 **建立 → 展开 → 收束**（有旁白落在文案；无旁白落在画面段落）。建立给出观看理由或主题锚定；展开递进，禁止开场即散点罗列；收束闭合，禁止突然中断。有旁白时：先完成完整文案再配音；按 `design-video.md` §2.2 **依内容**选定主叙事结构，不得为套模型而硬套；旁白速率固定 **1.0**，禁止为卡点或时长变速（§5.3）。旁白与字幕只写主题内容，遵守 §6.5（禁止制作元话术）。事实不足则降低断言强度，不得编造。用户未要求逐步确认时自主推进到成片。

4. **镜头叙事（分镜与成片均须满足）** — 遵守 `design-video.md` §3.1 与 §6.5：核心信息点呈现「对象 → 可见变化 → 结果」；主段以连续状态变化推动观看，开场数秒内有可感知运动；按内容选型（界面 / 过程 / 结构 / 数据 / 地理 / 空间 / 情绪），不强制三维或预设配色；一镜一主表达，段落有承接；不以信息卡、要点列表轮播或节点流程图为主段；旁白、字幕与画面文字无制作元话术。
   - **视觉与镜头秩序：** 开工前定好全片统一的视觉基准；构图主次分明、疏密得当、主体饱满且小屏清晰易读（竖屏工程约束见 `design-video.md` §3.4）；单节拍单主角（说完让位），同一种强动效全片只当一次主角；按表达需要从 `design-video.md` §3.1 / §4.2 选型（地理主叙事叠加 `geo-viz/`）。常用基础动效可直接拷 `shotkit/` 组件组合（可选积木，非固定片单；强表达可自由二改或自创）。

5. **工程与规范（写代码前）** — 安装 Remotion 官方 Skills（有 `@remotion/cli`：`npx remotion skills add`；否则 `npx skills add remotion-dev/skills`），加载 `remotion-best-practices`（场景 `remotion-markup`，API `remotion-docs` 或官网），完整执行 `design-video.md`。无法安装则告知用户并查阅官方文档，禁止凭记忆硬写。CPU-only 机器可成片但 WebGL / 三维镜头慢；渲染时间阻塞交付时按 `design-video.md` §9.3 评估远程 GPU 机与远端 AI 操作方式。

6. **地理镜头** — 提示词主叙事是真实地点/线网/地形/地球/区位/地理数据等时启用；经济转型、产业园区、交通枢纽、流域分布、文旅路线等空间题材默认命中；顺带地名、概念示意、普通 KPI 则跳过。
   - **地图 Key 同步：** 用户的高德/天地图 Key 集中存放在本技能 `config.json` 的 `geoKeys` 节或机器级 `~/.cache/geo-viz/credentials.json`；新建地理作品时把两处已有的 Key 写进作品 `credentials.json`（作品级优先），用户改配新 Key 时同步更新机器级存储，后续作品自动生效。启用后完整读 `geo-viz/SKILL.md`：**先按提示词判定路径与镜头**（点名照做；未点名智能选；无 Key 默认本地，勿推销在线），再落工程到 `out/<主题>.mp4` 并过 checklist。

7. **配乐与音效** — 遵守 `design-video.md` §7。配乐：用户指定 → 有配置则按 §7.1 下载到作品 `audio/` → 否则用其它曲库；接入时间线并按 §7.5 混音与机器判据验收（对白段音乐相对旁白工作电平低约 12～18 dB，停顿段恢复；侧链压低非静音）。音效：分镜列出动作点，按 §7.4 音源顺序取材（音效用 Remotion 官方音效库按名下载（见 §7.4），优先用户素材）落本地文件；geo 工程写进 `film.json` 的 `sfx`（组件内 `<Audio>` 会被静音渲染剥掉），其它工程按 §7.4 接入。除用户明确静音外，成片须有可感知配乐；有动作点须有同步音效。禁止为对齐配乐而变速旁白。同系列跨集选曲先查内容根 `.bgm-history.json` 避开近期已用曲目。

8. **发布收口** — 唯一成片：`out/<主题>.mp4`；`push.js`（标题 + 描述，面向读者）。剪映工程、工作台、本地 preview 不替代本通道。
   - **封面（硬门槛）：** 作品目录或 `out/` 必须有独立封面：`cover.png`（可用 AI 图，仅作封面）或 `cover.html`，按主题单独设计，禁止用正片截帧凑数；推送时无封面默认拦截，确要绕过须显式 `--no-cover`。
   - **技术验收：** 可播放、音画同步、无黑屏或缺资源；有旁白则字幕对齐且速率为 1.0；机器质检通过（`node <本技能目录>/scripts/qa-video.mjs out/<主题>.mp4 --contact-sheet=out/sheet.png`：抖动、重复帧、停滞构图必须通过；色调突跳为报警级，报警后须过眼确认，割裂须返修，见 `design-video.md` §11.2），并逐格阅读抽帧拼图过眼核验。
   - **视觉与正文验收：** 对照第 2–4、7–8 条与 `design-video.md` §3.1 / §3.2 / §6.5 / §7 / §11；用时间码标出若干「对象—变化—结果」镜头；确认开合、开场运动、换方案、配乐接入与 §7.5 可感知、动作点音效；旁白、字幕、画面文字无 §6.5 元话术。技术通过不表示画面或声音合格；主段若为信息卡、方块连线、无变化讲解、缺乏可见动态、含元话术，或无静音例外却无配乐 / 配乐不可感知 / 有动作点却无同步音效，须返修重渲。
   - **地理镜头：** 若启用第 6 条，须同时通过 `geo-viz/references/checklist.md`。

---

## 第四步：推送

在 **aigc-web-push 目录**执行 `push.js`；通道为 `wechat` 或 `cloud`。下方路径示例假设作品目录相对技能目录为 `../works/20261117-demo/`（按实际路径调整）。

### 对话路由

| 用户说法 | Agent 行为 |
| --- | --- |
| 未指定目标 | 默认公众号或默认云电脑；云电脑 `targetScope=all` |
| 「发到 xx 公众号」 | `wechat` 首参用公众号 **名称** 或 AppID（`config.accounts`） |
| 「发到 xx 云电脑」 | `cloud` 首参用机名或 id（`config.instances`） |
| 「发到 xx 环境」 | `resolve`（`prefer=environment`）或 `… environment "名称"` |
| 「发到 xx 账号 / 视频账号」 | `resolve`（视频用 `categoryId=video`，`prefer=account`）或 `… account "名称"` |
| 歧义 / 未匹配 | 列出 candidates 或名称冲突列表，禁止擅自推送 |
| 视频 + 公众号 | 说明不支持，改云电脑 |

```bash
cd aigc-web-push
node push.js cloud - list-targets video
node push.js cloud - resolve video "抖音主号" account
node push.js cloud - resolve article "示例环境名" environment
```

`resolve` 唯一命中返回可推送参数；不唯一时退出码 3 并打印候选。

### 推送目标（云电脑）

| `targetScope` | 含义 | 附加参数 |
| --- | --- | --- |
| `all`（默认） | 该机全部匹配且启用的账号 | 无 |
| `environment` | 指定浏览器环境 | id 或名称 |
| `account` | 指定发布账号 | id 或名称 |

多机时仅支持 `all`。

### 命令示例

```bash
cd aigc-web-push

# 公众号 · HTML（- = 默认号；也可用名称或 AppID）
node push.js wechat - html ../works/20261117-demo/demo.html
node push.js wechat "我的订阅号" html ../works/20261117-demo/demo.html

# 公众号 · 图片 URL（第 4 参为描述 / 图说）
node push.js wechat - img '["https://cdn.example.com/1.png"]' "标题" "描述"

# 云电脑 · HTML（标题←title，描述←meta description）
node push.js cloud - html ../works/20261117-demo/demo.html article draft
node push.js cloud - html ../works/20261117-demo/demo.html article draft account "官网账号"

# 云电脑 · 本地图（可选描述）
node push.js cloud - img ../works/20261117-demo/poster.png "标题" "描述" draft

# 云电脑 · 视频（标题 + 描述；封面从作品目录自动配对，缺封面默认拦截）
node push.js cloud - video ../works/20261117-gugong-ye-you/out/gugong-ye-you.mp4 "故宫夜游指南" "三条路线带你逛亮灯后的故宫。" draft
node push.js cloud - video ../works/20261117-gugong-ye-you/out/gugong-ye-you.mp4 "故宫夜游指南" "三条路线带你逛亮灯后的故宫。" draft account "抖音主号"
```

字段对齐 auto-publish / design 前端：`title`、`description`、封面（`cover.png` 优先，否则文章 `*_cover.html` / 视频 `cover.html`）。

### 说明

- 公众号 / 云电脑未指定时用 `-` → 配置里 `selected: true` 项；也可传名称或 id。
- 云电脑指定环境/账号时按名称解析，歧义则失败并打印候选。
- API 基址：`apiBase`（缺省 `https://api.pcloud.ac.cn/openAccessService`）。
- 视频推送无独立封面时默认拒绝执行；确无封面在 video 命令任意位置加 `--no-cover`。
- `skillKey 无效/过期` 类报错：多为本人或其他设备重新扫码导致旧密钥轮换，重走配置向导即可。
- **云电脑入队即完成**：勿轮询、勿因「还没发出」重推。
- **公众号超时**：可视为已受理，勿狂推；请用户看服务通知或草稿箱。

## 其它功能

### 清空草稿箱

POST `https://api.pcloud.ac.cn/openAccessService`：

```json
{
  "action": "cleanupDrafts",
  "openId": "",
  "skillKey": "",
  "appId": ""
}
```

超时可视为已成功；请用户在公众号草稿箱确认。
