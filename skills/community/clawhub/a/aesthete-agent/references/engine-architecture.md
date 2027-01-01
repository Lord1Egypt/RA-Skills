# engine-architecture.md — 视觉世界引擎(0.63)

> 何时读我:要新增一个视觉世界、改引擎流水线、或判断“为什么又长得一样”。
> 最短路径:世界表 → 引擎分层 → 闸门 → Manifest → 路线。
> 回 INDEX:SKILL.md「参考文档(30 秒路由)」。

## 世界表

已建 12 个(全部有成品页):nocturne / herbarium / grid / weave / museum / desk(0.63 手写骨架,manifest 复现)+ cinematic / product / longform / brandbook / docs / event(0.69 渲染器页,内容模型复现)。

每个世界在 `engine/worlds.py` 声明:
- `palette`:bg / ink / accent 三角色 + `arch`(paper-ink / color-field / swiss / duotone / data / cinematic)
- `type_voice`:serif-vertical / serif-editorial / sans-grotesk / sans-ui / serif-display
- `layout`:版式原语(rail / hero-split / plate-strip / index-table / essay-2col / visit-form / kpi-row / chart / gallery-grid …)
- `components`、`motion`、`density`、`hero`、`use_for`、`avoid`

## 引擎分层(自上而下)

1. **Brief**:goal / content / tone / density / hero / avoid → `engine/brief.py` 排序出 ≥3 个候选世界,且强制不同架构。
2. **Concept**:每个候选世界出一张概念卡(色彩世界 + 主视觉方向 + 版式骨架 + 一句话主张),用户选一个。
3. **Asset**:公有领域检索(Met/Wikimedia)、用户素材、可选生成;统一裁切、焦点、比例、署名;从图像提取主色。**已建(0.64)**:`engine/assets.py` PD/CC0 门 + `crop_box` + `palette_from_image` + `credit_line` + `verify_assets`。
4. **Palette**:119 板实证库 + 图像派生色 + 色彩架构;角色化后跑对比度/面积/色盲/禁渐变。
5. **Type**:字体语气 + 字阶 + 行长 + 数字/标点规则 + CJK 回退栈。
6. **Layout**:版式原语拼装(不是模板),响应式规则由原语自带。
7. **Components**:图版/表格/图表/KPI/表单/灯箱/筛选/搜索/时间线/徽标/侧栏/标签页/相关阅读。
8. **Content**:内容模型 JSON(图版、章节、表格行、引文、票务字段),不写死 HTML。
9. **Motion**:揭示/视差/粘性/滚动场景/悬停;一律 reduced-motion 退场。
10. **QA**:L1 渲染不变量(已建)→ L2 语义 diff → L3 成对竞技场校准 → L4 智能体修复。
11. **Manifest**:每个成品页输出 manifest(世界/色/字/版式/组件/素材/内容/动效),可复算、可 diff、可回滚。

## Manifest(0.63 已建)

`engine/manifest.py` 把六个成品页抽成 `engine/manifests/<world>.json`,并在每次
`--check` 时跑四道自检:

1. **builder 复现**:重新调用该世界的 builder,sha256 必须等于 `docs/demo/` 成品页;
2. **registry 一致**:bg/ink/accent 必须在该页调色板里,layout/components 必须是世界声明子集;
3. **素材落地**:manifest 里每张 `<img>` 的路径必须真实存在;
4. **结构下限**:h1 与可定位区块(section id / 仪表盘 panel id)非空,图片世界 ≥3 图。

```bash
python engine/manifest.py --write   # 页面改动后重写六份 manifest
python engine/manifest.py --check   # CI/发版前复算,失败退出 1
```

注意:0.63 的“渲染器”仍是各国 builder——manifest 先锁住“成品页可被源码复现”。
通用渲染器(manifest → 页面)在 0.65,届时 manifest 升级为唯一输入。

## 三道闸门

- **多样性闸**(已建):两两世界比 palette 距离(OKLab)、layout Jaccard、字体语气;过近即违规——防止“版式都一样”。
- **惊艳闸**(待建):每个世界必须有主视觉、签名交互、内容密度下限;三者缺一不算成品。
- **质量闸**:lint 0/0/0 + taste PASS + L1 桌面/手机 PASS(已建);L2/L3 后续接入。

## 路线

- 0.63(已建):世界注册表 + 需求排序 + 多样性闸 + 六页 manifest + 渲染复现闸(375 tests)。
- 0.64:素材管线(检索/裁切/取色/署名)已建——PD/CC0 版权门、确定性焦点裁切、主色+OKLCH 强调取色、统一署名、`--verify` 素材校验;manifest 逐图带 credit/license。
- 0.65:版式原语 + 组件库 + 渲染器已建——`engine/kit.py`(hero/plates/table/essay/form/kpi/swatches)+ `engine/render.py`(`aesthete.doc/1` → 页面,确定性字节);样张 `docs/demo/engine-nocturne.html` 桌面/手机 L1 PASS。
- 0.66:概念卡 + 惊艳闸已建——`engine/concept.py`(brief→≥3 卡,架构去重)+ `engine/wow.py`(主视觉/签名交互/密度/模块四闸);对比板 `docs/demo/concepts.html` 桌面/手机 L1 PASS。
- 0.67:L2 语义视觉 diff 已建——`scripts/visual_diff.py` 区块色差+边缘能量、区域分类(整页/配色/字形密度/版式)、尺寸变化单列;真实页面实测:换 accent=minor,删整节=major。
- 0.68:L3 成对竞技场 + 用户校准已建——`engine/arena.py` 盲序 A/B、Elo(1200/K32)、多评委投票、一致率;JSON 库可版本化。
- 0.69:六个新世界已建——cinematic/product/longform/brandbook/docs/event,各一张成品页(w-*.html,1440+390 L1 PASS)+内容模型 JSON;manifest 扩到 12 世界。
- 0.77:动效系统 2.0 已建——`engine/motion.py`(tokens/reveal/滚动驱动 @supports/元素级 VT 能力检测/reduced-motion)+ `audit_motion` 六条;所有渲染器页自动接入并重渲染(manifest/golden 同步);实测锚点跳过后 reveal 不丢(滚动兜底 hidden=0)。
- 0.76:端到端编排已建——`engine/build.py` + `cli build`:brief→选世界(概念卡首名并记理由)→scaffold→render→wow/微文案/L1(可选)→`aesthete.build/1` manifest(sha+闸门);实测 build-product L1 p1/p2=0。修复:`engine/copy.py` 遮蔽标准库 copy → 改名 `engine/microcopy.py`。
- 0.75:内容模型草稿 + 微文案已建——`engine/scaffold.py`(brief→12 世界 `aesthete.doc/1` 草稿,确定性,过 render.validate+wow)与 `engine/microcopy.py`(占位词/泛化 CTA/道歉式错误三条机械规则 + suggest_cta);样张 `scaffold-nocturne.html` 双端 L1 PASS。
- 0.74:竞技场校准已建——静态盲选投票板(手机可投、localStorage、导出 JSON)+ import 回灌 + calibration(评委一致率/争议对);`docs/demo/arena.html` 六对。
- 0.73:L4 修复适配器已建——`engine/repair.py` 七类发现→字面补丁,备份→应用→复检;坏页一轮 5 补丁后 P1/P2 归零;临时文件必须 `.html` 后缀。
- 0.72:手机专门版式已建——渲染器页 ≤600px 重排:图版横滑带(scroll-snap)、表格转「标签:值」行、按钮全宽、hero 4:5 满幅、讲者 2 列、侧注加左线;表格 td 带 data-label。
- 0.71:showcase 收录 12 世界——`#worlds` 十二卡(色带/骨架/入口)+Engine samples;`test_v07100` 覆盖闸:每个世界必须有链接且目标存在、meta 声明全部世界色。
- 0.70:CLI + golden 已建——`engine/cli.py` 七子命令 + `tests/golden/pages.sha`(12 页字节锁)。0.63–0.70 弧线完成:注册表/概念卡/素材/渲染器/概念板/L1-L3/manifest/golden 全链。

## 硬规则

- 任何世界不得复用另一世界的骨架;差异必须体现在 palette + layout + type 三者。
- 成品页必须能由 manifest 复现;手写 HTML 只允许在过渡期。
- 图像必须有来源与署名;公有领域优先。
- 审美标准来自用户成对投票,不来自模型自评。
