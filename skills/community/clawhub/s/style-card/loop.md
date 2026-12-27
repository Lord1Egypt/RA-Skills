# Loop · 补卡闭环（每周补一张不重复风格卡）

> 本文件是 style-card 的「自循环」入口。skill 本身没有进程/定时器，不能自我唤醒；
> 「叫醒」由外层负责（WorkBuddy 定时自动化 / 用户一句话 / slash command），
> 本文件保证：**不管谁、何时把它叫起来，都能接上次的茬继续跑，越跑越聪明。**
>
> 触发方式：任何入口只需说「按 style-card 的 loop 补一张卡」，然后从第 1 步开始。

---

## 0. 铁律（每次运行前先读这段）

- **新增卡必须在「线上资料库最新版本」基础上进行**，而非只基于本地 library/。先查线上「待发布」文件夹当前最新 zip，以它为基线。
- **禁止未经确认上传或移动任何文件**。默认只在本地生成 zip；上传、归档、移动旧版本均为独立的外部操作，每次必须说明目标位置与文件清单并取得 Bonnie 明确确认。
- **禁止调用 ImageGen、禁止消耗积分**。imagegen 引擎的卡只产草稿、标 `verified:false`，注明「待人工确认后出图验证」。
- **发布纪律**：本机项目一律不直接 publish/push 到外部仓库（ClawHub/GitHub）；「发/推」必须等 Bonnie 明确说。默认动作 = 本地改动 → 本地打 zip → 展示产物路径并等待确认。
- 不在公开 skill 中硬编码资料库空间或文件夹 ID；实际位置从用户当前配置读取。

## 1. 启动必读（顺序不可乱）

1. 读本文件（loop.md）——就是现在
2. 读 `.workbuddy/memory/loop-memory.md`——历史、永久规则、**下期候选**、坑
3. 读 `library/INDEX.json`——已有卡（去重依据）、当前 version
4. 读 `SKILL.md`——工作流地图与引擎选择规则（已读过可跳过）
5. 查线上「待发布」文件夹最新 zip 版本——确认基线，与本地 INDEX 对齐

## 2. 选卡（每期只补 1 张）

联网搜当前流行、且与库内不重复的「知识卡片 / 信息图 / 海报」视觉风格，按以下判据选 1 个**最有差异价值**的：

- **优先 html / html-anim 引擎候选**：文字密集、可用 CSS 精确复现的风格（错位叠印、网点、颗粒、拟态、规格表等），能零积分自动验证、闭环干净。
- **imagegen 候选只作草稿**：插画/手绘/照片质感、CSS 写不出的风格，标 `verified:false`、不自动出图。
- **去重**：先对 `loop-memory.md` 的「下期候选（仍不重复）」列表，从里面挑；列表耗尽或都不合适当期，再新搜。
- **差异价值**：优先选「与库内现有 28 张的 vibe 明显不同」的，避免同质化。

## 3. 产卡 → 验证 → 入库（Phase A/B/C）

按 SKILL.md 的 Phase A 反推流程产完整 9 段风格卡：

1. 读 `references/reverse-meta-prompt.md`
2. 产出 9 段：一句话描述 / 基础参数 / 配色(hex) / 构图线框(ASCII) / 字体 / 图形元素 / 内容槽位 / 生成prompt(或html生成方式) / 禁止出现
3. **追加第 10 段「✅ 复用自检清单」**：把「禁止出现」段每条禁令转成可勾选的检查点（模板见 `references/checklist-template.md`，勾选语义=打勾即确认未违反）
4. 存为 `library/cards/风格卡_{风格名}.md`

**引擎分叉：**

- **html / html-anim** → 手写 demo HTML 存 `examples/`，用 `scripts/export-png.sh` 截图，`ViewImage` 校验文字零错 + 风格复现 → 标 `verified:true`
- **imagegen** → 只产草稿，标 `verified:false`，注明「待人工确认后出图验证」，**不调用 ImageGen**

## 4. 更新索引

`library/INDEX.json`：追加新卡条目（name / file / reference / vibe / ratio / use_cases / engine / verified / verified_with / **tags**），`version` 末位 +0.1。
- **tags 必填**：风格词 / 场景 / 情绪 / 媒介四类扁平标签，供 `scripts/search-card.py` 检索用。
- 新卡有 demo 图 → 顺手重跑 `python3 scripts/gen-wall.py` 刷新「风格总览墙」。

## 5. 本地打包 + 确认后上传/归档

1. `python3` 用 `zipfile` 打包 `style-card/` 目录为 `style-card/{外层}/style-card-{version}.zip`（排除 `.DS_Store`、`.git`、`.workbuddy`、`node_modules/`、`*.miora`；中文名 UTF-8；zip 放 skill 目录之外以免递归）
2. 展示 zip 路径、版本和包含范围，**停止并等待确认**。未经确认不得上传整个项目、写入资料库或移动任何旧文件。
3. 用户确认上传后，只上传本轮生成的 zip，并再次核对目标文件夹；不得顺手上传其他本地文件。
4. 用户单独确认归档后，才把明确列出的旧版本 zip 移到「旧版本归档/style-card」；未确认时保留原位置。

## 6. 喂回下期（收尾必做，不可跳）

1. 回写 `.workbuddy/memory/loop-memory.md`：
   - 本期简报（新增哪张卡 / 引擎 / 一句话 / verified 状态）
   - 更新「下期候选（仍不重复）」列表
2. 回写坑：跨卡通用的进 `gotchas.md`，卡特有的进该卡「禁止出现」段
3. **草稿兜底**：统计 INDEX 里 `verified:false` 的卡，累计到 3 张 → 在下期简报里主动提醒 Bonnie「有 N 张 imagegen 草稿待人工出图验证」，避免草稿无限堆积

## 7. 汇报

简报一句话说清：本期新增哪张卡（名称 / 引擎 / 一句话风格 / 是否已验证）+ 本地 zip 路径；如已获确认，再单独说明上传与归档结果。
