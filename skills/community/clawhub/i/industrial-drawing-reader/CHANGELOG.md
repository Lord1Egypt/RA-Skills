# industrial-drawing-reader CHANGELOG

> 发布说明：结果为候选，需人工复核；不是生产可用承诺。欢迎分享实操效果。
## 0.1.6（2026-12-02）— ClawHub 版本占位清障（内容与 0.1.5 相同）

`0.1.5` 在 ClawHub 上传后停留在 `pending security scans`，既不进 `latest` 也不进版本列表，
但版本号已被占用（再发 0.1.5 报 `Version 0.1.5 already exists`），平台没有取消/重试入口。
本版内容与 `0.1.5` 完全一致，只为绕开占位重发；`scripts/`、`rules/`、`schemas/` 一行未动。

- 仅改 `version`（`SKILL.md` / `manifest.json`）与本条 changelog。
- 同时移出包内开发备份目录 `work/`，新增 `.clawhubignore`，避免打包带上 100KB 的 `pre-overwrite-*.tar.gz`。
- 三平台口径：GitHub / SkillHub 停在 `0.1.5`（内容等价），ClawHub 为 `0.1.6`。

## 0.1.5（2026-12-02）— 可发现性元数据（识别逻辑不变）

本版只改展示元数据，`scripts/`、`rules/`、`schemas/` 一行未动，识别结果与 0.1.4 完全一致。

- **displayName**：`工业图纸识图（P&ID MVP）` → `工业图纸识图 · 管道仪表图 · 工艺流程图`。
  依据：平台搜索实测中，「工业图纸」是唯一能命中的查询词，而带 `&` 的 `P&ID` 会被切词，
  故名称改为三个不含特殊符号的中文长词，去掉对用户无信息的 `MVP`。
- **summary / description 同源**：此前平台 `summary` 与 `summary_zh` 两个字段口径分裂，
  本版统一为一条并前置中文关键词。
- **tags**：补 `pid`（小写，无 `&` 分词障碍）、`工艺管道`、`识图`。
- **manifest**：`entry_points` 中 3 个 `*_windows` 拆入 `entry_points_windows` 段，
  标明仅完整包含 `.cmd`、SkillHub 轻量包改用 `py -3 scripts\pid_pipeline.py`，
  消除「入口声明指向包内不存在文件」的问题；`manifest.displayName` 与 `description` 同步对齐。
- 正文标题去掉 `MVP`。

## 0.1.4（2026-12-02）— 分发修复与 Windows 支持（三平台对齐）

平台上已存在的 0.1.3 只改了简介与版本号（SkillHub 版本不可覆盖，GitHub 同名 release 已占用），
本版把 0.1.3 条目中列的实际修复全部发出，代码与文档口径一致：

- 依赖缺失改为可读报错（退出码 5），不再抛裸 `FileNotFoundError`；PDF/扫描图缺 OCR 时不再静默输出空结果。
- 三个 shell 入口解释器回退修正（`[[ -x "$RTPY" ]]`），支持 `CODEX_RUNTIME_PY` 覆盖。
- `make_sample_pid.py` 输出前自动建目录；README 增加「安装布局」与环境变量表、退出码表；
  `review_count` 由 3 更正为实测 4；依赖版本统一以 `manifest.json` 为准。
- **Windows 支持**：新增 `scripts/run_pid.cmd`、`pid_validate.cmd`、`demo.cmd`，`platforms` 补 `windows`；
  轻量包不含 `.cmd`（平台按扩展名拒收），Windows 走 `py -3 scripts\pid_pipeline.py`。
- **`--drawing-type` 与 `machining` 显式拒绝**：schema 保留枚举，传 `machining` 时退出码 6、不产空结果。
- 新增 `LICENSE`（CC BY-NC-SA 4.0 声明 + 官方链接）；删除重复图标与空 `docs/`。

## 0.1.3（2026-12-02）— 分发可用性修复

- 依赖缺失改为可读报错：CAD 分支先校验 `cad-file-reader/scripts/cad_scan.sh`（DWG 另校验
  `convert_dwg.sh`），PDF/扫描图分支先校验 OCR 可执行文件，缺失时提示安装方式并退出码 5，
  不再抛裸 `FileNotFoundError` 或静默输出空结果。
- 三个 shell 入口的解释器回退修正：原 `${RTPY:-python3}` 对字面量路径永远不生效，无 Codex
  运行时的机器会直接失败；改为 `[[ -x "$RTPY" ]]` 判断，并支持 `CODEX_RUNTIME_PY` 覆盖。
- `make_sample_pid.py` 输出前自动 `makedirs`，首次运行不再因 `examples/` 不存在失败。
- 文档：README 增加「安装布局」与环境变量表、退出码表；命令改为 `$SKILL_DIR` 相对写法；
  修正 `review_count=3` 为实测 4；依赖版本统一以 `manifest.json` 为准；
  注明 `tests/` 只随源码仓库、轻量包用 `demo.sh` 冒烟。
- SKILL.md：description 补触发词；前置依赖补版本与同级安装说明；新增退出码表。
- 元数据：`manifest.json` 补 `platforms` 与 `install_layout`；新增 LICENSE 文件；
  删除重复图标与空 `docs/` 目录。
- **Windows 支持**：新增 `scripts/run_pid.cmd`、`scripts/pid_validate.cmd`、`scripts/demo.cmd`，
  与 `.sh` 一一对应（依次探测 `py -3` → `python` → `python3`，找不到退出 3），
  `manifest.platforms` 加入 `windows`。SkillHub 轻量包按平台规则不含 `.cmd`，
  改用 `py -3 scripts\pid_pipeline.py`；`vendor` 原生扩展需在 Windows 上重装一次。
- **`machining` 显式拒绝**：schema 保留该枚举（不破坏下游类型校验），新增 `--drawing-type`，
  传 `machining` 时直接拒绝并退出 6，不产出空 JSON——空 `symbols` 会被误读成「确认无符号」。
- 本次改动已整体覆盖到 canonical `~/.codex/skills/industrial-drawing-reader`（覆盖前归档在
  `work/pre-overwrite-*.tar.gz`），与 SkillHub 已发布的 0.1.2 相比版本号连续、无回退。

## 0.1.2（2026-12-02）— 图标对齐 SkillHub 系列

- SkillHub 展示图标更换为 `@user_43faedd6` 系列样式（蓝色圆角方块底 + 白色细线 P&ID 图形）。
- 识别逻辑、规则、输出结构不变。

## 0.1.1（2026-12-02）— lis-skill-bus 路由

- 新增 `--bus-entry`，消费 `cad-contract/v1` 详情，不再在 bus 模式重复解图。
- 新增 `--from-cad-detail`，用于契约/回归调试。
- bus 契约来源与输入路径不一致时拒绝执行。
- 输出追加 `bus` 溯源与 `detail_geometry` 证据计数。
- 修正 vendor 加载顺序：ezdxf 仍取 cad-file-reader vendor，numpy 优先运行时
  Python 版本匹配包，避免 cpython-313 .so 在 Python 3.12 下误装。
- 本机验证：cad_scan 修复后样例链路 PASS（symbols=6，connections=11，review=3）；
  bus 合成契约 → P&ID 输出 schema PASS；样例直连自测 PASS；
  bus 未命中退出码 3，契约来源不一致退出码 4。
