# Blender Workbench Skill（MCP + 美术生产管线）

An OpenClaw Agent Skill for connecting to and controlling Blender via the official [Blender MCP Server](https://www.blender.org/lab/mcp-server/) — **and** for running a spec-driven art production pipeline (modeling → UV → lookdev → lighting → rig → GN/FX → export → QA) on top of it.

用于连接和控制 Blender 的 OpenClaw Agent 技能，通过官方 [Blender MCP Server](https://www.blender.org/lab/mcp-server/) 实现；**并在同一技能里**按硬规格做可交付美术资产（建模 → UV → 材质 → 灯光 → 绑定 → GN/FX → 导出 → QA）。

**Version: 4.3.0** — Blender 5.1+（官方硬性要求）/ **生产基准 = 5.3，现行补丁 `5.3.1`（2026-12-09 发布；基础版 5.3.0 = 2026-11-10）** / **兼容下限 = 5.2 LTS，现行补丁 `5.2.6`（2026-12-15~16 落地）** / 4.5 LTS 现行 `4.5.18` / 5.4 仍 Alpha（until 2027-02-03），change_log 已 **106 条**（12-31 107 → 106：`PreferencesEdit.render_keep_previous` / `template_render_slots` 新增、旧 Scene 属性与 `show_render_snapshot` 删；含 🔴 Render Viewer 重构：Render Result / Viewer 移出 `bpy.data.images`；只做 `hasattr` 兜底、不基于它开发）

> ⚠️ **平台前提**（2026-10-25 核验）：官方 add-on 要求 Blender ≥ 5.1，而 **Blender 5.0 起 macOS 只出 Apple Silicon 构建** → **Intel Mac 上没有可用的「5.1+ × 官方 MCP」组合**（4.5 LTS 是最后一个支持 Intel 的版本）。Windows / Linux 不受影响（Windows 需 4 核 SSE4.2 + OpenGL 4.3 或 Vulkan 1.3、8 GB RAM）。来源：<https://www.blender.org/download/requirements/>

---

## ⚠️ Security Warning / 安全警告

**English:**
This skill provides full access to Blender's Python API (`bpy`) through the MCP channel. Code executed via `execute_blender_code` can:
- Read, modify, or delete files on your system
- Execute arbitrary Python code (including network requests)
- Alter or corrupt your Blender project data

**Always review code before execution. Keep backups of important `.blend` files.**

**中文：**
此技能通过 MCP 通道提供对 Blender Python API (`bpy`) 的完全访问。通过 `execute_blender_code` 执行的代码可以：
- 读取、修改或删除系统上的文件
- 执行任意 Python 代码（包括网络请求）
- 更改或损坏 Blender 项目数据

**执行前请始终审查代码。保持重要 `.blend` 文件的备份。**

---

## What's New in v4.2.1 / 更新内容

### v4.3.0 (2026-12-31) — MCP 新 PR #86（SDK ≥2.4.0 迁移）+ issue #84/#85 + 5.4 API 面修订至 106 条（MINOR）

- 🔧 **官方 MCP 新 PR #86**（12-27，`mergeable=True` **未合并**）：`mcp[cli]` 改 `>=2.4.0`、`requires-python` 改 `>=3.11`、`FastMCP` → `MCPServer`，取代因冲突无法合并的 #43/#47。**现行发布 v1.0.3 仍是 `mcp<2` → 不要手动把扩展环境 `mcp` 升 2.x**；未来 Python 下限升 3.11 方向明确（`3.13/3.14` 仍是避开 3.15 pywin32 坑的甜点位）。open PR 5 → 6、open issues 38 → 40（#85 日企问遥测官方未答 / #84 无日志）；stars 49 / forks 65，releases 仍 v1.0.3。
- 📝 **5.4 change_log 107 → 106**（commit `20b33f526089` / PR #167602）：新增 `PreferencesEdit.render_keep_previous`（全局偏好取代 `Scene.render_keep_previous`）与 `UILayout.template_render_slots()`（C++ TreeView，仅 Render Viewer 绘制）；删除 `SpaceImageEditor.show_render_snapshot`（无替代）与 Python `IMAGE_UL_render_slots` 类（`draw_item` 条目撤下）；`template_render_status()` 改 menu。`references/api.md` 守卫代码已更新。
- ✅ **补丁线零变化**：5.3.1 / 5.2.6 / 4.5.18；探针 `5.3.2` / `5.2.7` / `4.5.19` 全 404。

### v4.2.1 (2026-12-24) — 运行态事实订正：5.4 API 面 107 条（Animation Output 渲染槽）

- 📌 **5.4 API 面快照**：dev change_log **105 → 107 条**（+2）：`RenderSlot.has_result`（纯计算 getter，「槽有渲染结果 / animation 槽有输出文件可查」）+ `RenderSlot.is_animation`（Animation Output 槽标志），commit `ce57101c3152` / PR #168426（2026-12-19）。**动画渲染完成后 Render Viewer 自动切到 Animation Output 槽（读写盘文件）** → 自动截图/存图脚本在动画渲染后取「最新结果」拿到的是写盘文件回读。`references/api.md` 守卫段已补遍历过滤写法。
- ✅ **补丁线零变化**：5.3.1 / 5.2.6 / 4.5.18；`v5.3.2` / `v5.2.7` / `v4.5.19` 探针 tag+`.msi` 全 404、`Blender5.4/` 404。
- ⚪ **MCP 仓库无新 issue/PR/release**（stars 45→47 / forks 60→62 元信息；#83 comments 1→3、#78 comments 5→6 均无新根因；#83 的「Claude Desktop debug 按钮自动重建环境」修复线索待独立复现再入排障表）。
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.2.1**

### v4.2.0 (2026-12-20) — #78/#83 Windows 变体定版（pywin32）+ 双 LTS 补丁推进 + 5.4 API 面 105 条

- 🟡 **#83**（`Aural-EdgeYT`，2026-12-14，Win + Claude Desktop 19.9903.1.0 + Blender 5.3.1 + 系统 Python 3.13 + uv 0.9.7）：`pywin32==311` 只有 cp310–cp314 wheel 且**无 sdist**，uv 拉 CPython 3.15 → `Distribution pywin32==311 can't be installed…` → server 启动即退 —— **#78 同族的 Windows 变体，坏点从 rpds-py 换成 pywin32**。
- 🛠 **#78 第 5 条评论**（`Manuel-103`，2026-12-14，自证 + AI 协助声明）：① lock 刷新要**同时升级 pywin32**：`uv lock --upgrade-package rpds-py --upgrade-package pywin32`；② **用户级 workaround（实测有效）**：扩展目录 `.python-version` 写 `3.14` + 删 `.venv`。`references/troubleshooting.md` 该行已更新。
- 📌 **运行态事实推进**：5.2 LTS 现行 **`5.2.6`**、4.5 LTS 现行 **`4.5.18`**（四证：镜像 42/133 pkgs、`.msi` 200、tag `7ff2de0bb2c1` / `4b433dc91dcc`、daily Stable 12-19）；5.3 线仍 `5.3.1`（`v5.3.2` 双 404）。
- 📌 **5.4 API 面快照**：dev change_log **78 → 105 条**（本周 +27）。最大项 = 🔴 **Render Viewer 重构 ×16**：Render Result / Viewer 移出 `bpy.data.images` → `scene.render_image` / `scene.viewer_image`（按名索引仅剩当前场景 shim，遍历落空）→ `references/api.md` 已加守卫口径；另有 `ArmatureEditBones.clear` / Closure 接口 + `always_expanded` / Outliner 过滤 + `wireframe_threshold`。
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.2.0**

### v4.1.0 (2026-12-14) — 新增第 5 条可溯源排障项：无头 `--command blender_mcp` 必须 `--online-mode`
- 🟡 **官方 issue #82（2026-12-14T01:42+01:00，`George-Levi`，Win11 Pro + Blender 5.2.3 LTS + `blender-mcp` **1.0.2 main** + Python 3.13 + Claude Code stdio，0 评论）** 带来两条可执行知识：
  1. **`*_for_cli` Windows stdio 挂死（#58/#60 族）在 `1.0.2 main` 上仍未修**：同一 `run_blender_cli()` **直接调 ≈1.5 s 返回**、**经 MCP server 调恒 120 s 超时**；根因 = `mcp/blmcp/tools_helpers/blender_cli.py` 的 `subprocess.run()` **未传 `stdin=`**，子进程继承 server 正在读的 stdio 管道。**验证过的补丁**：`stdin=subprocess.DEVNULL`（必需）+ `creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)`（可选，免 Windows 控制台闪窗；非 Windows 为 0）。
  2. **无头起服务必须 `--online-mode`**：background 下 `blender --background --command blender_mcp` 报 `Error: Online access must be enabled in the system preferences`，随后**不启动 server**。
     - 🔬 **我方独立核实（源码层）**：本机 5.3 扩展 `lab_blender_org/mcp/__init__.py` 的 `_State.startup_online_ok_or_error()` = `if bpy.app.online_access: return True`，否则 `print("Error: …")` + `print("  Use --online-mode …")` + `return False`，4 个调用点据此跳过启动 → **结论成立**，正解 `blender --background --online-mode --command blender_mcp`。
     - ⚠️ `--online-mode` 同时放行 Blender 其它联网行为，跑不可信脚本别顺手加。
- 🧪 **#81「Instruction might be outdated」（2026-12-13）不采信**：只一句「9876 端口也许变了、我连不上」，无日志无环境；已核本机 `mcp_to_blender_server.py` 的 `DEFAULT_HOST = "localhost"` / `DEFAULT_PORT = 9876` → **端口事实未变**。
- 📌 MCP 仓库快照（2026-12-14 10:0x）：stars **44**（43→44）/ forks **55**（54→55）/ watchers **16** / `open_issues_count` **37**（35→37）/ open PR **5**（全未合并，#48·#66·#68 mergeable）/ releases **6**（最新仍 v1.0.3，无 v1.0.4）/ `updated_at` 2026-09-29 / `licenses ['GPL-3.0']`。
- 📌 **Blender 侧本轮零变化**：现行仍 `5.3.1` / `5.2.5` LTS / `4.5.17` LTS；5.4 仍 Alpha（until 2027-02-03）、change_log 仍 **78 条**。
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.1.0**

### v4.0.4 (2026-12-10) — 运行态事实订正（**无新增 MCP 知识**）：Blender 补丁线 + 5.4 API 面快照
- 🔧 **订正过期事实（2 处）**：技能里长期写「生产基准 = 5.3.0 / 兼容下限 = 5.2.4」——实际已推进：**`5.3.1` 于 2026-12-09 正式发布**（四证：镜像 `Blender5.3/` 12 pkgs 含 6 个 `blender-5.3.1-*` @ 08-Dec 10:04–10:11、`.msi` **200 / 383,569,920 B**、tag `v5.3.1` **200 `sha=6dba84d904e6`**、daily `Stable` 同 hash）；**`5.2.5` LTS（2026-11-24）** 与 **`4.5.17` LTS（2026-11-24）** 为现行补丁。
- 📌 **5.4 API 面快照更新到 78 条**（dev `## 5.3 to 5.4`，2026-12-10 核验）：新增 **§3.28 Dynamic Overrides 第 1 阶段** —— **新 ID 类型 `ID_OV`** + 7 条属性（`PreferencesExperimental.use_dynamic_overrides` 总开关 / `BlendData.dynamic_overrides` / `Scene.dynamic_override` / `UILayout.template_dynamic_override_tree()` / `AssetShelf`·`FileSelectIDFilter`·`FileAssetSelectIDFilter` 三条 `filter_dynamic_override`），commit `9457dff4b162` / PR #155204。
- ⚠️ **三条必须记住的口径**：① **默认关闭**（官方原文 "Currently disabled in the UI & Depsgraph evaluation"）；② `override_values` / `original_values` 是**运行时生成的 RNA**（属性标识符带 hash 后缀，如 `modifiers__..._c15b8691`）→ 只能按 `property_identifier` 访问；③ 属性级 `is_muted` 官方测试标 **`FIXME: Does not work???`**、**无操作符入口**、Stage 2/3 未实现 → 只做属性探测。
- 🧪 **MCP 仓库本周逐字段零实质增量**：`#48`（`*_for_cli` stdio 修复）**未合并**、**无 v1.0.4 / 新 bundle**、`#78` comments 仍 **4**、open PR 5 条全未合并 → **排障结论与处置全部保持 v4.0.3 口径**，本轮不改任何根因判定。
- 📌 MCP 仓库快照（2026-12-10 10:0x）：stars **43** / forks **54** / watchers **15** / `open_issues_count` **35** / open PR **5**（全未合并）/ releases **6**（v1.0.3）/ `updated_at` 2026-09-29 / `licenses ['GPL-3.0']`。
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.0.4**

### v4.0.3 (2026-12-04) — 修正 #78 处置：3.15 有**两种来源**，「删残留目录」不是万能
- 🟡 **第三方根因（`Jason-Hulbert`，2026-12-03T18:54 +01:00，issue #78；与维护者同机同版本 Claude Desktop 7.37095.0 / macOS 27.2.1 仍复现）**：bundle 的 `requires-python` 是 `>=3.10` **无上界** → 系统里没有更老 Python 时，uv 直接下载最新 **CPython 3.15.2**（其 `uv-runtime/python` 里**只有 3.15.2、创建于安装时**）；lock 里的 `rpds-py==0.30.0` wheel 仅 **cp310–cp314** → 3.15 走 sdist 现编 → **PyO3 0.27.2 报 `the configured Python version (3.15) is newer than PyO3's maximum supported version (3.14)`**
- 🧠 **归因再修正**：v4.0.2 把 3.15 收窄成「只是**残留** `uv-runtime`」——不完整。**两种形态并存**：① 残留（旧安装遗留）② **全新安装也会被 uv 拉到最新 3.15.2**。维护者的「复现不了 + 干净安装可用」只证明「干净环境可用」，**不能反证「干净环境不会出 3.15」**
- 🛠 **排障表该行改写**：先**定性**（看 `uv-runtime/python` 里是哪个 `cpython-*`；删了也可能被重新拉下来）→ ① 用户侧让 uv 用 **3.13/3.14**（`.python-version`=`3.13` 或 `UV_PYTHON=3.13`）② **打包侧根治 `uv lock --upgrade-package rpds-py`**（uv 按 Python 版本拆条目：3.10 留 0.30.0、3.11+ 用 `2026.9.1` 带 cp315 wheel）③ `requires-python < 3.15` + `manifest.json compatibility.runtimes.python` ④ 核对 bundle 版本 ≥ 1.0.2；**复现命令 `uv sync --python 3.15`**
- 🧾 **另一份第三方证词**：`Oleksandr-Bondarchuk`（2026-12-03T16:07）—— 同问题，**只有 Python 3.13 能用**，*"Delete all and reinstall not working too"*（Claude 18.19841.1 / macOS 26.7.3 / M3 2024 / Blender 5.3.0）
- ⚠️ **仍无官方修复版本**：issue 仍 open（comments 4）、`releases` 仍 6 条（最新 **v1.0.3**）、open PR 5 条全未合并 → 措辞保持「社区定位」，分发渠道与推荐安装方式不变
- 📌 MCP 仓库快照（2026-12-04 10:0x）：stars **41** / forks **46** / watchers **14** / `open_issues_count` **33** / open PR **5**（全未合并）/ releases **6**（v1.0.3）/ `updated_at` 2026-09-29 —— **逐字段与 12-03 相同**
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.0.3**

### v4.0.2 (2026-12-02) — 修正 #78 归因：不是「客户端必带 3.15」，而是连接器目录里**残留的 `uv-runtime`**
- 🟡 **官方维护者回帖**（`dfelinto`，2026-12-01T15:49 / 15:56 +01:00，issue #78）：在 **Claude Desktop 7.37095.0 / macOS 27.2.1** 上，**MCP 1.0.3（手动装）**与 **1.0.1（经连接器目录）都复现不了**；他那台机器的 `~/Library/Application Support/Claude/uv-runtime/python` 是 **`cpython-3.14.3`**；**全新安装一次也正常，且全新安装后这个 `uv-runtime` 目录根本不存在**
- 🧠 **归因修正**：3.15 是**残留目录**（旧安装遗留的解释器被复用），不是新装客户端的默认行为 → 判别 = 看 `uv-runtime/python` 是否存在、里面是哪个 `cpython-*`
- 🛠 **排障表该行重写**：第一步改为「**先查/删残留 `uv-runtime`（macOS `~/Library/Application Support/Claude/uv-runtime/python`；Windows `%APPDATA%\Claude\uv-runtime`，⚠️ Win 路径未实测）→ 重装扩展**」，`.python-version` / `requires-python < 3.15` / 选有 cp315 wheel 的 `rpds-py` 降为兜底
- ⚠️ **仍无官方修复版本**：issue 仍 open、`releases` 仍 6 条（最新 **v1.0.3**）、open PR 5 条全未合并 → 分发渠道与推荐安装方式不变
- 📌 MCP 仓库快照（2026-12-02）：`open_issues_count` **33**（无新增）/ stars 41 / forks 46 / watchers 14
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.0.2**

### v4.0.1 (2026-12-01) — 第五套「装不上」根因：客户端 Python 3.15 + `rpds-py` 无 cp315 wheel（官方 issue #78）
- 🟡 **官方 issue #78**（2026-11-30，macOS 27 / Blender 5.2.2 / add-on 1.0.3）：从 **Claude Desktop 连接器目录**装 Blender 扩展时 `uv exited with code 1: Failed to build rpds-py==0.30.0` —— 该版**没有 cp315 wheel** → uv 拉 Rust 现场编译 → **PyO3 0.27.2 报 `the configured Python version (3.15) is newer than PyO3's maximum supported version (3.14)`**。链路：`blender-mcp → mcp → jsonschema → rpds-py`
- 🛠 **排障表新增一行**（`references/troubleshooting.md`，紧跟 #67 的 TLS 条目）：判据 = 日志搜 `Failed to build rpds-py` / `newer than PyO3's maximum supported version`；处置优先序 = 放 `.python-version`(`3.13`) → `requires-python < 3.15` + `manifest.json compatibility.runtimes.python` → 选有 cp315 wheel 的 `rpds-py`（如 2026.9.1）→ 核对连接器目录里的包 ≥ 1.0.2（报告者看到的是 v1.0.0 旧 bundle）；成功标志 = `blender-mcp --help` 能退出
- 📌 **五套根因已明确区分**：#58/#60（`stdin` 未传 → 死锁）/ #69（Store 版 launcher 丢 stdout）/ #72（background 抢 9876 + 非守护线程）/ #67（TLS 拦**下载**）/ **#78（下载成功但**编译期** Python 太新）** —— 别再混判
- 📌 MCP 仓库快照（2026-12-01）：`open_issues_count` **33**（+1 = #78）/ stars 41 / forks 46 / watchers 14 / open PR 5 全未合并 / releases 6 条最新仍 **v1.0.3**
- ✅ 版本号三处一致：`SKILL.md` frontmatter / README 版本行 / `references/changelog.md` = **4.0.1**

### v4.0.0 (2026-11-18) — 合并美术生产管线：一个技能覆盖「连上 Blender」到「交付资产」
- 🟢 **原独立技能 `blender-art-pipeline` 整体并入本技能**（用户要求，不再维护两个技能）。15 篇美术章节落成 `references/art-*.md`：
  `art-standards` `art-pipeline` `art-modeling` `art-uv-texture` `art-materials-lookdev` `art-lighting-render` `art-rig-anim` `art-gn-vfx-sim` `art-optimize-export` `art-qa` `art-reference-match` `art-style-recipes` `art-mcp-execution` `art-coverage-map` `art-NOTICE`
- 🟢 `SKILL.md` **只加「两条主线」路由表 + 三条硬口径**（主文件 ~19 KB，压在扫描器单文件预算内；历史 v3.6.2 的 `SKILL.md (partial)` 就是体量超预算引起的）
- 🛠 **两个可执行工具**：`generated/tools/asset_qa.py`（13 类检查 / 12 档阈值 / `--export-gate` / `--json`）、`generated/tools/style_presets.py`（12 套 look：世界色 + 体积雾 + 三点光色温 + 相机 + AgX）
- ✅ **实测**：两工具在 **5.3.0 / 5.2.4 双构建**无头跑通；12 套 look 在 **EEVEE / Cycles** 各 12/12（判据：无黑屏 `mean<0.03`、无过曝 `mean>0.85`、无灰平 `p95−p05<0.15`）；「材质骨架」「先清选择再导集合」两段文档片段由断言式探针双构建复现（FBX/GLB 字节内不含集合外对象）
- 📌 **破坏性变化：无 API 变动**；但技能定位从「MCP 连接」扩为「Blender 工作台」，`name` 仍为 `blender-mcp`（保持仓库与 ClawHub slug 不变）
- ⚠️ 三个不能踩的坑（写进 SKILL.md 与 `art-lighting-render` / `art-optimize-export`）：① 雾别挂 World Volume（EEVEE 下背景全黑，实测亮度 0.0003）② 导出前先取消集合外选择，只 `use_selection=True` 会带出上次选中的对象 ③ `view_settings.look` 写不存在的名字会静默失效

## What's New in v3.7.3 / 更新内容

### v3.7.3 (2026-11-12) — 基线切换：生产基准 5.2 LTS → **5.3**，5.2.4 = 兼容下限
- 🟢 用户拍板「全面更新到 5.3 然后兼容 5.2」→ **生产基准 = 5.3（5.3.0，2026-11-10 发布）**、**兼容下限 = 5.2 LTS（5.2.4）**
- 📝 口径改了 5 处：`SKILL.md` 版本支持行 + API 兼容段、`references/api.md` 头部（en）+ 5.3 / 5.2 两个兼容段标题与说明、本 README 版本行 / 特性行 / Requirements / 版本支持表
- ✅ 发布事实（2026-11-11 复扫三件套全绿）：镜像 `Blender5.3/` 200、Gitea tag `v5.3.0` 200、`.msi` HEAD 200；同日 5.2.4 / 4.5.16 也发布
- 📌 MCP 生态零增量（issues 27 / PR 5 全未合并 / releases 6 · v1.0.3 / stars 37 / forks 38）→ 本次是**口径对齐版**，不是新发现版
- ⚠️ 历史条目（≤ v3.7.2）里「以 5.2.3 LTS 为基准」是当时的正确结论，**不改写**

## What's New in v3.6.2 / 更新内容

### v3.6.2 (2026-10-26) — ClawHub 安全扫描口径修正 / Security-scan remediations
- 🔴 **ClawHub 把已上线的 v3.5.1 重新判为 `suspicious`**（`decision: fail`、skillspector `CRITICAL` / `DO_NOT_INSTALL`、`max_issue_severity: HIGH`，2026-10-23T02:37Z 扫描）→ **3.6.0 / 3.6.1 的提交因此一直 pending**，`latest` 停在 3.5.1
- 🟢 修掉 4×HIGH：历史 Changelog 里描述「已移除」的那句话仍带着 curl-pipe-shell 字面量 → 改为 `curl-pipe-to-shell` 表述
- 🟡 仍存 6×HIGH：`SKILL.md (partial)` —— SKILL.md ~64 KB 超出扫描器单文件预算，只做部分分析即计罚 → 需拆 `references/`，另立任务
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.6.2**）

## What's New in v3.6.1 / 更新内容

### "MCP Can't Connect" — the Outermost Cause Is uv Dependency Download / 「连不上」的最外层根因（v3.6.1 · 2026-10-25）
- 🟢 **排障表新增一条**：日志里出现 `Failed to download <pkg>` ＋ **`invalid peer certificate: UnknownIssuer`**（`files.pythonhosted.org` 的 wheel，如 `rpds-py` / `pydantic-core` / `pyyaml`）→ **uv 建不起 venv**，最终表现仍是 "MCP Blender: Server disconnected"。来源 = 官方 issue **#67**（2026-10-25，正文含完整 Claude Desktop 日志）
- 🔴 **与 SAC 拦截严格分层**：#56 / #65 = **进程启动**被 Windows Smart App Control 拦签名；#67 = **依赖下载**（更早一层）被 TLS 中间人拦证书 → **命中 #67 时按 SAC 路径排查纯属白折腾**
- 🟢 处置三条路径：`UV_NATIVE_TLS=1`（uv 走系统信任库）／`SSL_CERT_FILE=<ca.pem>`（企业根证书）／代理或杀软对该域名关闭 HTTPS 解密；修完用 `uvx blender-mcp==1.0.3` 复验依赖可下载
- 📌 **MCP 生态增量**（2026-10-25 10:00 Gitea API）：open issues **22 → 23（仅 #67）**｜open PR **4**（#66 / #48 `mergeable: true` 未合并，#47 / #43 `mergeable: false`）｜releases **6 条 / v1.0.3**｜stars 33 / forks 33 / watchers 12 / `licenses` GPL-3.0｜assets `.mcpb` **39531** / `.zip` **344916**（自然增长）
- 📌 版本面：5.2.3 LTS 现行｜5.3 Beta（RC 11-04 → 发布 11-10，daily `32f5c9c48bca` 含 GSplat 修复）｜5.4 Alpha 至 **2027-02-03**；镜像仍无 `Blender5.3/`、`Blender5.4/` → 基线不前移
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.6.1**）

## What's New in v3.6.0 / 更新内容

### Platform Prerequisite: Intel Mac Has No Valid Combo / 平台前提：Intel Mac 无可用组合（v3.6.0 · 2026-10-25）
- 🟢 **新增平台前提**：官方 add-on 硬性要求 **Blender ≥ 5.1**，而 **Blender 5.0 起 macOS 只有 Apple Silicon 构建**（需 Apple Silicon + macOS 13 Ventura 起；`4.5 LTS` 是最后一个支持 Intel Mac 的版本）→ **Intel Mac 上「Blender 5.1+ × 官方 MCP」这个组合根本不存在**。此前技能只写「Blender 5.1+」，Intel Mac 用户会照着试到怀疑人生
- 🟢 Windows / Linux 不受影响，但 Windows 有硬门槛：**4 核 SSE4.2 + OpenGL 4.3 或 Vulkan 1.3、8 GB RAM、2 GB VRAM**（来源 <https://www.blender.org/download/requirements/>，2026-10-25 核验）
- 📌 **MCP 生态零增量**（2026-10-25 Gitea API，与 10-24 逐字段一致）：open issues **22**｜open PR **4**（#66 / #48 / #47 / #43 均未合并）｜releases **6 条 / v1.0.3**｜stars 33 / forks 33 / watchers 12 / `licenses` GPL-3.0｜assets 自然增长（`.mcpb` **39193** / `.zip` **341649**）
- 📌 版本面：5.2.3 LTS 现行（10-22 发布、未撤回）｜5.3 Beta "until November 4, 2026"（RC 11-04 → 发布 11-10）｜**5.4 Alpha "until February 3, 2027"**（官方首次给结束日期）→ 基线不前移
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.6.0**）

## What's New in v3.5.1 / 更新内容

### Version Baseline Corrected + Thumbnail Root Cause / 版本基准更正 + 缩略图根因（v3.5.1 · 2026-10-23）
- 🔴 **Blender 5.2.3 LTS 已于 2026-10-22 正式发布**（与 4.5.15 同日）：镜像 `blender-5.2.3-*` 全平台包 ＋ `.msi` HTTP 200 ＋ Gitea tag `v5.2.3`，官网首页 "LATEST RELEASE … Released October 22, 2026"。本 README 原写「5.2.3 仍是 RC、未发布」**已过期**，版本口径统一改为 **5.2.x LTS（当前 5.2.3）**
- 🟢 **缩略图全分辨率坑补根因**（官方 PR **#66**，2026-10-22，未合并）：上下文管理器在 `INVOKE_DEFAULT` job **返回时**就恢复渲染设置，job 真正执行在后面 → 读到的是用户原设置；另 EEVEE 引擎标识需匹配 `BLENDER_EEVEE`。作者实测 1920×1080/1.6 MB/~9 s → 320×180/50 KB/0.8~1.3 s
- 🟢 **PR #48 获第三方复现**（未合并）：`execute_blender_code_for_cli` 在 main `dbbf836` 上 120 s 超时 → 打补丁 **2.8 s**（2026-10-22）→ 本地 `stdin=subprocess.DEVNULL` 补丁的处置继续有效
- 📌 MCP 快照（2026-10-23）：发布仍 **v1.0.3**（无 v1.0.4）｜落地页链接**第 14 次一致**｜open issues **22 未变**｜**open PR 3 → 4**（新增 #66）｜stars/forks **33**
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.5.1**）

## What's New in v3.5.0 / 更新内容

### SAC Troubleshooting Corrected / 排障表 SAC 条目重写（v3.5.0 · 2026-10-20）
- 🔴 **旧建议被官方 issue 证伪**：v3.3.0 起排障表写「`blender-mcp.exe` 被 Smart App Control 拦 → 改用官方 add-on 通道」。**官方 issue #65（2026-10-19）**：用户在**官方 MCPB 扩展**里同样被拦 —— 扩展自带 `.venv\Scripts\blender-mcp.exe` `NotSigned`，Claude Desktop 报 "MCP Blender: Server disconnected"，Code Integrity **event 3077**（与 #56 的 uv 路径同因）
- 🟢 条目改为机制 + 判据：SAC enforcement 只放行「被应用智能服务识别」或「受信任 CA 签名」的二进制（Microsoft Learn）→ 未签名 launcher 必被拦；处置 = 先验签名 → 决策（是否关闭 SAC）交还用户，企业域策略不动
- ⚠️ 留待核验：SAC 是否支持单应用白名单（未查到官方入口，不写死）
- 📌 MCP 仓库快照（2026-10-20）：最新发布仍 **v1.0.3**（无 v1.0.4）｜落地页链接**连续 11 次一致**｜Open issues **21 → 22**（新增 #65）｜Open PR **#48 / #47 / #43 仍未合并**｜stars 28 → 30
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.5.0**）；**已双平台发布（2026-10-20 13:21）**：GitHub tag `v3.5.0` ＋ ClawHub latest=3.5.0

## What's New in v3.4.0 / 更新内容

### Two New Official Tool-Behavior Gotchas / 两条新官方工具行为坑（v3.4.0 · 2026-10-16）
- 🟢 **issue #63（Windows 多开陷阱）**：`mcp_to_blender_server.py` 在 `bind()` 前设 `SO_REUSEADDR`，Windows 语义允许**第二个 Blender 静默绑定已占用端口** → 服务按钮显示 "Server is started"，但客户端始终连**第一个**实例（现象：改了没反应 / 操作落到另一个窗口）。创建者 Win11 + Blender 5.2.2 LTS + blender_mcp 1.0.2 实测 **20/20 复现** → 技能处置：只开一个实例 / 先关旧实例再 Start / `netstat -ano | findstr 9876` 查占用
- 🟢 **issue #64（返回值类型）**：`execute_blender_code` 的 `result` **必须为 dict**，官方 `prompts.yml` L48 说可返回 "dicts, lists" 是**文案与实现不一致**（报错：`The result variable must be a dict, not list. Wrap your return value: result = {"key": value}`）→ 技能处置：返回值**一律包成 dict**
- 📌 MCP 仓库快照：最新发布仍 **v1.0.3**（无 v1.0.4）｜落地页链接**连续 8 次一致**｜Open issues **18 → 21**｜Open PR **#48 / #47 / #43 仍未合并**
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.4.0**）；**已双平台发布（2026-10-16 10:41）**：GitHub `taosiuman/blender-skill` tag/Release **v3.4.0**（= Latest）＋ ClawHub `@taosiuman/blender-mcp` **latest=3.4.0**（安全扫描 Moderate CLEAN）→ 三方一致

### Official Issue/PR Evidence + Tool-Behavior Troubleshooting / 官方 issue 实证取证 + 工具行为排障（v3.3.0 · 2026-10-13）
- 🟢 **取证渠道**：`projects.blender.org` 网页长期 403 → 改走 **Gitea REST API**（`/api/v1/repos/lab/blender_mcp/{releases,issues,pulls}`），issue/PR 状态首次拿到**官方实证**
- 🟢 **add-on 版本**：最新发布仍 **v1.0.3（2026-09-11）**，无 v1.0.4；Open PR = **#48 / #47 / #43**（均未合并）
- 🟢 排障表新增 7 条可溯源行为坑（`*_for_cli` Windows stdio 挂死 / `execute_blender_code` 新命名空间 / `get_objects_summary` 上下文爆炸 / 缩略图分辨率与临时目录 / `get_python_api_docs` 需重复类名 / macOS `.mcpb` / Windows SAC）
- ⚠️ 作废不存在的 **#344 / #345 / #348**（官方 API 实测 404）；新增「不得用搜索摘要代替官方源」规则
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.3.0**）

### 5.3 Beta Alignment + Install & Troubleshooting Fixes / 5.3 Beta 口径 + 安装与排障修正（v3.2.0 · 2026-10-11）
- 🟢 5.3 兼容章节由「dev — 前瞻」改为「**Beta — API 已稳定**」：官方 release notes 首页原文 *"currently in Beta until November 4, 2026"*（RC 节点）→ 发布 **2026-11-10**
- 🟢 安装步骤改用官方 **add-on v1.0.3** 链接（原写 v1.0.0 已过期），补 **Blender ≥ 5.1** 硬性要求与「拖拽安装要拖两次」
- 🟢 排障表新增 4 条真实高频坑：Auto Start 只在启动时触发 / 两个 MCP add-on 抢 9876 端口 / Allow Online Access / 拖拽要拖两次
- 🟢 澄清两个版本号：**add-on v1.0.3**（Blender 侧）≠ **MCP Server 包 1.0.0**（PyPI `blender-mcp`，`uvx` 侧）
- ✅ 版本号三处一致（SKILL.md frontmatter / 本 README 版本行 / 两处 Changelog = **3.2.0**）

### Docs Consistency Fix / 文档一致性修复（v3.1.1 · 2026-10-08）
- ✅ README 变更日志补齐 v3.0.0 / v3.1.0 / v3.1.1 —— 修复「版本行写 3.1.0、正文却停在 v2.5.9」的版本漂移
- ✅ README changelog caught up with the actual version (no more v2.5.9 drift)
- ✅ 核验日期更新至 2026-10-07（10-06 / 10-07 每日快扫均无 API 增量）
- ✅ 无 API 内容变更，纯文档版本 / Docs-only release, no API content change

### Blender 5.3 API Verification / 5.3 API 全量核验（v3.1.0 · 2026-10-05）
- 🔴 **函数签名变更**（按位置传参会静默出错或 TypeError）：`ObjectConstraints.new` / `PoseBoneConstraints.new` 由 `(type)` → `(type, name)`；`UILayout.textbox` / `textbox_with_state` 位置参数重排；`WindowManager.popover*` 新增 `auto_keymap` → **一律改用关键字传参**
- 🟢 新增 API：`BlendFileColorspace` OCIO 诊断三项、`MaterialGPencilStyle.gradient`、`SpaceOutliner.show_users_column` / `sort_method`、`UILayout.label_markdown`
- 📌 完整清单见工作区 `references/api.md`
- 📌 版本状态：最新稳定版 **5.2.2 LTS**（2026-09-15）；5.3 官方 API 文档已生成但未发布 → 按前瞻兼容处理

### Workspace Rebuild / 工作区重建（v3.0.0 · 2026-10-05）
- 🏗 技能元数据 `metadata.openclaw` → `metadata.octop`（现由 octop agent **B 哥** 维护）
- 🏗 知识库拆分：API 变更明细移入工作区 `knowledge/`，技能保留「速览 + 兼容模板 + 排障」
- 🏗 修复版本号漂移：`version` / README 版本行 / Changelog 三处强制一致

### Previous Updates / 之前的更新

**v2.5.9 (2026-09-23):** Security release — removed dangerous **curl-pipe-to-shell** pattern, added explicit bpy-execution warnings, pinned dependency versions, bilingual (EN/CN) docs

**v2.5.8:** 8 new APIs + 2 breaking changes documented
- CollectionChild.sort_index, ColorManagedInputColorspaceSettings.interop_id, etc.

**v2.5.7:** BrushGpencilSettings.use_cyclic_stroke (Grease Pencil cyclic stroke)

**v2.5.6:** PointCloud.type (point cloud data access)

---

## Features / 功能

- **20 built-in tools** — scene analysis, screenshots, rendering, navigation, doc search
- **Arbitrary bpy code execution** — full Python API access through the MCP channel
- **3 connection modes** — mcporter (recommended), direct TCP socket, background/headless
- **Geometry Nodes MCP integration** — data relationship queries, scene debugging, node tree inspection
- **Auto Start** — enable in addon preferences to auto-start MCP Server on Blender launch
- **Blender 5.1 / 5.2 LTS (floor) / 5.3 (baseline) compatible** — includes workarounds for all breaking API changes

- **20 个内置工具** — 场景分析、截图、渲染、导航、文档搜索
- **任意 bpy 代码执行** — 通过 MCP 通道访问完整的 Python API
- **3 种连接模式** — mcporter（推荐）、直接 TCP 套接字、后台/无头
- **几何节点 MCP 集成** — 数据关系查询、场景调试、节点树检查
- **自动启动** — 在插件首选项中启用，Blender 启动时自动启动 MCP Server
- **兼容 Blender 5.1 / 5.2 LTS（兼容下限）/ 5.3（生产基准）** — 包含所有破坏性 API 变更的解决方案

---

## Quick Start / 快速开始

### Option A: mcporter (recommended / 推荐)
```bash
npm install -g mcporter
mcporter config add blender-mcp --transport stdio --command "python -m blmcp --transport stdio"
```

### Option B: uvx (with pinned version / 固定版本)
```bash
# Install uv first (safe method / 安全方法)
# All platforms: download uv from https://github.com/astral-sh/uv/releases and review it first.

# Run with pinned version / 使用固定版本运行
uvx blender-mcp==1.0.0
```

### Then call tools / 然后调用工具
```bash
mcporter call blender-mcp.get_objects_summary
mcporter call blender-mcp.execute_blender_code code='import bpy; result = {"count": len(bpy.data.objects)}'
```

---

## Install Dependencies / 安装依赖

```bash
# Install with pinned versions / 使用固定版本安装
pip install mcp==1.8.0 pyyaml==6.0.2 starlette==0.45.0

# Start MCP Server (stdio mode)
python -m blmcp --transport stdio

# Or HTTP mode
python -m blmcp --transport http --host 127.0.0.1 --port 8000
```

---

## Telemetry / 遥测

**English:** Anonymous usage telemetry may be collected by default. To disable:
```bash
export DISABLE_TELEMETRY=true  # Linux/Mac
set DISABLE_TELEMETRY=true    # Windows CMD
$env:DISABLE_TELEMETRY=true   # PowerShell
```

**中文：** 默认情况下可能会收集匿名使用遥测数据。禁用方法：
```bash
export DISABLE_TELEMETRY=true  # Linux/Mac
set DISABLE_TELEMETRY=true    # Windows CMD
$env:DISABLE_TELEMETRY=true   # PowerShell
```

---

## Requirements / 系统要求

- Blender 5.1+ (5.2.x LTS = compatibility floor, **5.3.x = production baseline**)
- Python 3.13+
- Node.js 18+ (for mcporter)

---

## Blender Version Support / Blender 版本支持

| Version | Status | Support |
|---------|--------|---------|
| **5.3 (5.3.0, 2026-11-10)** | **Stable — 生产基准** | ✅ 全功能；新代码默认目标 |
| 5.2 LTS (current 5.2.4, 2026-11-10) | Stable — **兼容下限** | Until 2028-07；每条 5.3 路径都必须留回退 |
| 5.1 | Stable | Legacy（按需） |
| 4.5 LTS (current 4.5.16, 2026-11-10) | Supported | Until 2027-07 |
| 5.4 | Alpha（main，until 2027-02-03） | **不承诺**：仅 `hasattr` 兜底 |

---

## Repository Contents / 仓库内容

| File | Description |
|------|-------------|
| SKILL.md | Complete skill definition — architecture, installation, 20 tools, protocol, 5.1/5.2/5.3 compatibility notes, troubleshooting, plus the art-pipeline routing table |
| README.md | Project overview and quick start guide (bilingual) |
| references/tools.md · protocol.md · api.md · troubleshooting.md · changelog.md | MCP channel details (tools, TCP protocol, API/version guards, errors, history) |
| references/art-*.md (15) | Art production pipeline: `standards` `pipeline` `modeling` `uv-texture` `materials-lookdev` `lighting-render` `rig-anim` `gn-vfx-sim` `optimize-export` `qa` `reference-match` `style-recipes` `mcp-execution` `coverage-map` `NOTICE` |

| 文件 | 描述 |
|------|------|
| SKILL.md | 完整的技能定义 — 架构、安装、20 个工具、协议、5.1/5.2/5.3 兼容性说明、故障排除，以及美术管线路由表 |
| README.md | 项目概述和快速入门指南（双语） |
| references/tools.md · protocol.md · api.md · troubleshooting.md · changelog.md | MCP 通道细节（工具、TCP 协议、API/版本守卫、错误、历史） |
| references/art-*.md（15 篇） | 美术生产管线：规格 `standards` / 流水线 `pipeline` / 建模 / UV 贴图 / 材质 lookdev / 灯光渲染 / 绑定动画 / GN 与 FX / 优化导出 / QA / 参考图匹配 / 风格配方 / MCP 执行 / 覆盖面对照 / 第三方声明 |

> 两个脚本不在仓库内，在工作区的 `generated/tools/`：`asset_qa.py`（只读审计）、`style_presets.py`（12 套 look）。

---

## License / 许可证

Apache-2.0

---

## Changelog / 变更日志

> 顺序：最新在上。**版本号三处必须一致**（`SKILL.md` frontmatter / 本文件顶部版本行 / 本 Changelog 首条）。
> 2026-10-11 修复：本节此前**重复两遍**且缺失 v3.1.0 / v3.1.1 条目（v3.0.0 与 v2.5.x 混排、还残留一行截断文本）。

### v4.0.0 (2026-11-18) — 合并美术生产管线（15 篇 `references/art-*.md` + 两个工具）
- 🟢 原独立技能 `blender-art-pipeline` 并入：`art-standards` `art-pipeline` `art-modeling` `art-uv-texture` `art-materials-lookdev` `art-lighting-render` `art-rig-anim` `art-gn-vfx-sim` `art-optimize-export` `art-qa` `art-reference-match` `art-style-recipes` `art-mcp-execution` `art-coverage-map` `art-NOTICE`
- 🟢 `SKILL.md` 加「两条主线」路由表 + 三条硬口径（体积雾 / 先清选择再导出 / `look` 名静默失效），主文件 ~19 KB 仍在扫描预算内
- 🛠 工具：`asset_qa.py`（13 类检查 / 12 档 / `--export-gate`）、`style_presets.py`（12 look）—— 双构建 5.3.0 / 5.2.4 实测，look 在 EEVEE / Cycles 各 12/12
- 🔴 破坏性：无 API 变动；`name` 仍 `blender-mcp`、仓库不变。定位扩为「Blender 工作台」，`metadata.octop.label` 改为「Blender 工作台」

### v3.6.1 (2026-10-25) — 「连不上」的最外层根因：uv 依赖下载被 TLS 证书拦截（官方 issue #67）
- 🟢 排障表新增：`Failed to download …` + **`invalid peer certificate: UnknownIssuer`**（`files.pythonhosted.org`）→ uv 建不起 venv，表现仍是 "MCP Blender: Server disconnected"（官方 issue **#67**，2026-10-25，日志里 `rpds-py` / `pydantic-core` / `pyyaml` 三包同报）
- 🔴 **与 #56 / #65 严格分层**：#56 / #65 = 进程启动被 Windows SAC 拦签名；#67 = 依赖下载（更早一层）被 TLS 中间人拦证书 → 命中 #67 时按 SAC 排查会白折腾
- 🟢 处置：`UV_NATIVE_TLS=1` / `SSL_CERT_FILE=<ca.pem>` / 对该域名关 HTTPS 解密；修完 `uvx blender-mcp==1.0.3` 复验
- 📌 MCP 增量：open issues **22 → 23（仅 #67）**｜open PR 仍 4（#66 / #48 `mergeable: true` 未合并）｜releases 6 / **v1.0.3**｜stars 33 / forks 33 / GPL-3.0｜assets 39531 / 344916（自然增长）
- 📌 版本面：5.2.3 LTS 现行｜5.3 Beta（RC 11-04 → 发布 11-10）｜5.4 Alpha until 2027-02-03；镜像仍无 `Blender5.3/`、`Blender5.4/`
- ⚠️ 待核验：SAC 单应用白名单（#65 无新回复）

### v3.6.0 (2026-10-25) — 补「平台前提」：Intel Mac 上没有可用组合
- 🟢 **新增平台前提**：官方 add-on 要求 **Blender ≥ 5.1**，而 Blender **5.0 起 macOS 只出 Apple Silicon 构建**（4.5 LTS 是最后一个支持 Intel Mac 的版本）→ **Intel Mac 无法使用「5.1+ × 官方 MCP」**。Windows 需 4 核 SSE4.2 + OpenGL 4.3 或 Vulkan 1.3、8 GB RAM、2 GB VRAM（<https://www.blender.org/download/requirements/>，2026-10-25）
- 📌 **MCP 零增量**（与 10-24 逐字段一致）：open issues 22｜open PR 4（全未合并）｜releases 6 / **v1.0.3**｜stars 33 / forks 33 / watchers 12 / GPL-3.0｜assets 下载数自然增长（39193 / 341649）→ 排障表与工具坑清单无内容需改
- 📌 版本面：5.2.3 LTS 现行｜5.3 Beta until 11-04（发布 11-10）｜**5.4 Alpha until 2027-02-03**（官方首次给出结束日期）
- ⚠️ 待核验：SAC 单应用白名单（#65 无新回复）

### v3.5.1 (2026-10-23) — 版本基准更正（5.2.3 LTS 已发布）+ 缩略图坑补根因
- 🔴 **Blender 5.2.3 LTS 与 4.5.15 已于 2026-10-22 正式发布**（镜像包 + `.msi` 200 + Gitea tag 三件套全绿；官网 "LATEST RELEASE … Released October 22, 2026"）→ 本 README 原写「5.2.3 仍是 RC、未发布」**已过期**，全技能版本口径改为 **5.2.x LTS（当前 5.2.3）**
- 🟢 排障表「缩略图全分辨率」条目补**根因**（官方 PR **#66**，未合并）：上下文管理器在 `INVOKE_DEFAULT` job **返回时**就恢复设置，job 实际执行读到用户原值；另 EEVEE 标识需匹配 `BLENDER_EEVEE`。实测 1920×1080/1.6 MB/~9 s → 320×180/50 KB/0.8~1.3 s
- 🟢 **PR #48 获第三方复现**：`execute_blender_code_for_cli` main `dbbf836` 120 s 超时 → 打补丁 2.8 s → 「本地 `stdin=subprocess.DEVNULL` 补丁」处置继续有效
- 📌 add-on **v1.0.3** 未变（无 v1.0.4）；落地页链接**第 14 次一致**；open issues **22 未变**；open PR **3 → 4**（新增 #66）；stars/forks **33**

### v3.5.0 (2026-10-20) — 排障表 SAC 条目重写（旧建议被官方 issue #65 证伪）
- 🔴 **纠正**：「`blender-mcp.exe` 被 SAC 拦 → 改用官方 add-on 通道」已不成立 —— 官方 MCPB 扩展自带的 `.venv\Scripts\blender-mcp.exe` 同样 `NotSigned`、同样触发 Code Integrity event 3077（issue **#65**，与 #56 同因）
- 🟢 条目改为机制 + 判据（SAC 只放行智能服务识别 / 受信任 CA 签名的二进制）+ 处置（先验签名 → 关闭 SAC 的决策交还用户）
- ⚠️ 待核验：SAC 是否支持单应用白名单
- 📌 **add-on v1.0.3** 未变（无 v1.0.4）；落地页链接连续 11 次一致；Open issues **21 → 22**；Open PR #48 / #47 / #43 仍未合并；stars 28 → 30
- ✅ **已双平台发布（2026-10-20 13:21）**：GitHub tag `v3.5.0` ＋ ClawHub latest=3.5.0（Moderate CLEAN）

### v3.4.0 (2026-10-16) — 2 条新官方 issue 工具行为坑
- 🟢 排障表补 **2 条**官方 issue：**#63**（Windows `SO_REUSEADDR` → 第二个 Blender 静默占用端口，客户端始终连第一个实例；20/20 复现）｜**#64**（`result` 必须为 dict，官方 instructions 说可返回 list 属文案误导）
- 📌 **add-on v1.0.3** 未变（无 v1.0.4）；落地页链接连续 8 次一致；Open issues **18 → 21**；Open PR #48 / #47 / #43 仍未合并

### v3.3.0 (2026-10-13) — 官方 issue/PR 实证取证 + 工具行为排障补强
- 🟢 取证渠道改走 **Gitea REST API**（网页 403 绕过），issue/PR 状态首次有官方实证
- 🟢 **add-on v1.0.3** 未变（releases API 核实，无 v1.0.4）；Open PR #48 / #47 / #43 未合并
- 🟢 排障表补 **7 条**官方 issue 可溯源的工具行为坑
- ⚠️ 作废不存在的 #344 / #345 / #348（实测 404）

### v3.2.0 (2026-10-11) — 5.3 Beta 口径 + 安装与排障修正
- 🟢 5.3 兼容章节「dev — 前瞻」→「**Beta — API 已稳定**」；写明 **RC 2026-11-04 → 发布 2026-11-10**（官方 release notes 首页原文）
- 🟢 安装改用官方 **add-on v1.0.3** 链接（原 v1.0.0 已过期）+ **Blender ≥ 5.1** 要求 + 「拖拽要拖两次」
- 🟢 排障表补 4 条真实高频坑：Auto Start 仅启动时触发 / 两个 MCP add-on 抢 9876 / Allow Online Access / 拖拽两次
- 🟢 澄清 **add-on v1.0.3**（Blender 侧）≠ **MCP Server 包 1.0.0**（PyPI，`uvx` 侧）

### v3.1.1 (2026-10-08) — Docs Consistency Fix / 文档一致性修复
- ✅ README 变更日志补齐 v3.0.0 / v3.1.0 / v3.1.1（修复「版本行 3.1.0、正文停在 v2.5.9」的版本漂移）
- ✅ 核验日期更新至 2026-10-07（每日快扫 10-06 / 10-07 均无 API 增量）
- ✅ 无 API 内容变更，纯文档版本

### v3.1.0 (2026-10-05) — 5.3 全量核验
- 🔴 新增破坏性变更：函数签名变更（`ObjectConstraints.new` / `PoseBoneConstraints.new` 增加 `name`；`UILayout.textbox` / `textbox_with_state` **位置参数重排**；`WindowManager.popover*` 新增 `auto_keymap`）
- 🟢 新增发现：`BlendFileColorspace` OCIO 诊断三项、`MaterialGPencilStyle.gradient`、`SpaceOutliner.show_users_column` / `sort_method`、`UILayout.label_markdown`
- 📌 完整条目迁移到 `references/api.md`；技能保留速览与兼容模板

### v3.0.0 (2026-10-05) — Workspace Rebuild / 工作区重建
- 🏗 技能元数据 `metadata.openclaw` → `metadata.octop`（改由 octop agent **B 哥** 维护）
- 🏗 知识库拆分：API 变更明细移入工作区 `knowledge/`，技能保留速览 + 兼容模板 + 排障
- 🏗 修复版本号漂移：`version` / README 版本行 / Changelog 三处强制一致

### v2.5.9 (2026-09-23) — Security Release / 安全发布
- 🔒 Removed dangerous **curl-pipe-to-shell** pattern from documentation / 从文档中移除危险的 **curl-pipe-to-shell** 模式
- 🔒 Added explicit security warnings about bpy code execution / 添加关于 bpy 代码执行的明确安全警告
- 🔒 Pinned dependency versions (uvx, pip) / 固定依赖版本（uvx、pip）
- 🔒 Clarified telemetry defaults and opt-out / 明确遥测默认值和退出方式
- 🔒 Added bilingual documentation (EN/CN) / 添加双语文档（中/英）
- 🔒 Removed release automation scripts (unrelated to skill) / 移除发布自动化脚本（与技能无关）

### v2.5.8 (2026-09-23)
- ✅ 5.3 API update: 8 new APIs + 2 breaking changes documented

### v2.5.7 (2026-09-20)
- ✅ BrushGpencilSettings.use_cyclic_stroke

### v2.5.6 (2026-09-18)
- ✅ PointCloud.type
