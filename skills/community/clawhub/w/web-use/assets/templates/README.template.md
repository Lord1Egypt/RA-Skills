# __PROJECT_NAME__ · 数据导出（__MODE__ 通道）

> 由 `web-use` skill 脚手架生成（__GENERATED__）。通用能力在 `lib/`，业务配置在 `config.json`。

## 一、文件说明

| 文件 | 说明 |
| --- | --- |
| `__MAIN_PY__` | 主脚本（__MODE__ 通道） |
| `config.json` | 系统地址、选择器/接口参数、字段映射、输出命名 |
| `system.cookie_env` 或 `system.cookie_keyring` | 仅配置变量名或系统凭据库条目名 |
| `lib/` | **按通道裁剪**的通用库（`__MODE__` 模式只拷本通道用到的那几个，不是全量）。要用未拷进来的库（如 api 模式下想用 `html_extract`），先从 skill 的 `scripts/` 补拷到 `lib/`，**别直接 import 不存在的模块** |
| `.export_state.json` | 增量去重状态（记录已导出行的唯一标识） |
| `.column_snapshot.json` | 列结构快照（检测新增/移除列） |
| `export.log` | 运行日志 |

## 二、本项目的解释器（重要）

本机存在多个 python3，依赖各不相同。**必须使用下面这个解释器**，裸写 `python3` 大概率 ModuleNotFoundError：

```bash
PY=__RECOMMENDED_PYTHON__
```

依赖不齐时补齐（请先确认软件源已获批准）：

```bash
$PY -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple __MISSING_PKGS__
```

## 三、上线三步

1. **填 `config.json`**。API 配置 `list.url`、`fields.id` 和 `output.columns`。HTML 与浏览器配置`source.url`（列表页地址）、`source.table_selector`（数据表选择器，留空自动挑最高分表格）、`source.id_column`（增量去重的唯一标识列）。
2. **配登录态**。公开站点留空。需要 Cookie 时将 `system.cookie_env` 设为已由运行环境注入的变量名，或用 `system.cookie_keyring` 指向系统凭据库的 `web-use/cookie` 条目。可选依赖为 Python keyring 24–25，须使用系统后端。浏览器可改用 `source.browser.state_env` / `state_keyring`（服务名 `web-use/state`），或已登录的本机 CDP。旧配置显式指定文件时，只有传 `--allow-credential-files` 才能读取权限 0600 的旧文件。
3. **验证**：
   ```bash
   $PY __ABS_PATH__/__MAIN_PY__ --check          # 只验证可访问性/登录态
   $PY __ABS_PATH__/__MAIN_PY__ --limit 20 --dry-run   # 小样本统计，不写文件
   ```

## 四、常用命令

```bash
$PY __MAIN_PY__ --check                          # 验证
$PY __MAIN_PY__ --limit 20 --dry-run             # 小样本
$PY __MAIN_PY__                                  # 全量导出
$PY __MAIN_PY__ --state                          # 增量：只导未导出过的行（幂等，可安全重跑）
$PY __MAIN_PY__ --field 状态=处理中              # 按列筛选（可多次，AND）
$PY __MAIN_PY__ -o ./result.xlsx                 # 指定输出
```

### API 项目专用参数

仅在 `--mode api` 生成的项目中使用。CLI 优先于 list 下的同名设置，最后取 source.max_pages、source.delay。页数上限需要是正整数，页间隔至少 0.3 秒。新 API 项目默认 10000 页、0.5 秒。HTML 和浏览器项目默认 50 页。list.page_size 要与接口上限匹配。

`source.timeout` 是登录检查和每次 API 分页请求的连接、读取超时秒数，须为有限正数，支持小数。新项目为 30 秒，旧配置缺少此项时为 60 秒。重试按次计时。

```bash
"$PY" export_main.py --full                        # 只读核对源端 ID 与历史状态
"$PY" export_main.py --full --state --dry-run      # 试算补漏
"$PY" export_main.py --full --state                # 仅补导缺失 ID
"$PY" export_main.py --state --max-pages 10000 --delay 0.5
```

--full 禁止本地筛选、--check、--limit。配置的服务端过滤仍然有效。--state 按编号去重，保持源端稳定排序，不按时间截断。仅历史 ID 保留。output.dir 相对项目目录解析，显式 -o 优先。整页重复、总数异常或达到页数上限但无法确认结束时停止并保留原结果。

## 五、改成定时任务

在获得用户批准后可使用系统调度工具按天触发，配置解释器和脚本的绝对路径。

```bash
__RECOMMENDED_PYTHON__ __ABS_PATH__/__MAIN_PY__ --state
```

使用 `--state` 时，API 输出列必须包含 `fields.id` 对应的字段，允许修改显示标题。HTML 和浏览器模式使用 `source.id_column`，留空时按整行指纹去重。空 ID、缺失的指定列、同一 ID 对应不同数据都会中止导出。
工作簿经回读校验后替换目标文件，再按实际 ID 保存状态。串行执行增量任务，为要保留的每批结果指定不同输出名。

## 六、授权与注意事项

- 只在已确认目标、请求内容和影响范围后授权。API 的非 GET 接口需 `--approve-write`。浏览器允许目标来源，可重复使用 `--allow-origin https://cdn.example.org` 添加本次需要的来源。
- 浏览器点击翻页需 `--approve interact`，表单提交和非只读请求还需 `--approve write`。试运行仍会访问网站。不要对拒绝的操作自动追加权限。
- 浏览器默认独立启动，系统凭据库保存登录态用 `--save-state-keyring 条目名`。接管会话禁止导出登录态。

- `.cookie` / `.storage_state.json` 等同登录凭证，**不要提交 Git、不要外发**。
- HTTP 会话限定在目标来源，跨源分页、跳转或下载需另建授权会话。目标变化后先重新侦察并核实访问范围。
- 分页拉取内置限速（`source.delay`），别调到 0 以免触发风控。
- 通道选错了（比如页面其实是 JS 渲染，`--check` 找不到表格）→ 回到 skill 重新侦察：
  `python3 <skill>/scripts/probe_site.py <url>` 会给出该走 api / html / browser 哪条通道，
  然后用对应 `--mode` 重新生成骨架（或手工把 `lib/` 与主脚本换掉）。
