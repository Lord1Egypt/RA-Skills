---
name: movie-monitor
description: 电影监控下载自动化技能。自动从6v电影站抓取新片、按 IMDb/豆瓣≥7.0 评分过滤、添加到115离线下载、从115挂载目录复制到 NAS 并按「片名(年份)」重命名,同时把115云端目录改合规。含 115 Cookie 扫码自动更新、健康检查看门狗与常见故障排查。触发场景:运行电影下载/复制重命名任务、检查监控状态、排查 115 登录或抓取失败、对电影 pipeline 做任何调整。
---

# Movie Monitor Skill

电影自动化监控下载 pipeline:6v520 电影站 → 115 离线下载 → NAS 存储,全程默认「片名(发行年份)」合规命名。

## 架构

```
6v520 列表页 ──抓取──> movie_pipeline.py --mode=monitor ──添加──> 115 离线下载
                                              │
                     copy_and_rename_movies.py <──复制── 115 挂载目录(/mnt/public/CloudDrive/115open/云下载)
                                              │
                                     NAS(/mnt/media/115) ──> 片名(年份)/片名(年份).mp4
                                              │
                     rename_cloud_dirs.py --refresh --apply  ← 同步把 115 云端目录改合规
```

## 定时任务

脚本在 `$HOME/.hermes/scripts/movie-monitor/`,先 `cd` 到权威目录 `~/.openclaw/scripts/movie-monitor/` 再用绝对路径 `/usr/bin/python3` 执行。

| 时间 | 任务 | 脚本 |
|------|------|------|
| 每天 08:00 | 健康检查看门狗(异常才发邮件) | `run_health_check.sh` → `health_check.py` |
| 每天 19:50 | 115 Cookie 预检(失效即推扫码链接) | `run_cookie_precheck.sh` |
| 每天 20:00 | 抓取新片并添加到 115 离线下载 | `run_monitor.sh` → `movie_pipeline.py --mode=monitor` |
| 每天 21:00 | 从 115 挂载目录复制到 NAS 并重命名 + 115 云端改名 | `run_copy_rename.sh` |
| 每周日 10:00 | 115 Cookie 自动更新(扫码,失效才出码) | `run_cookie_reminder.sh` → `cookie_auto_update.py` |

cron 用 `no_agent` 脚本模式(不烧 LLM),输出为空即静默、不打扰。

## 核心脚本

| 脚本 | 用途 |
|------|------|
| `movie_pipeline.py` | 主入口;`--mode=monitor` 抓取+加115,`--mode=full` 完整流程 |
| `movie_monitor_simple.py` | 抓列表、解析评分、加 115、pending 任务管理 |
| `copy_and_rename_movies.py` | 115 挂载目录 → NAS,复制并按「片名(年份)」重命名 |
| `rename_cloud_dirs.py` | 把 115 云下载目录改名成「片名(年份)」;`--refresh` 强刷列表,`--apply` 只改 nas+pending 可信来源,`--apply-all` 含拼音缩写 |
| `health_check.py` | 看门狗:检查 cron last_status + `pipeline_notify.txt`;`--dry-run` 干跑 |
| `cookie_auto_update.py` | 115 扫码半自动换 Cookie(`--request` 强制重新出码);状态 `.cookie_auto_update_state.json` |
| `cleanup_and_rename.py` | 批量清理 115 云端 / NAS 的站点广告后缀(电影港 dygang、6v电影、地址发布页…) |
| `client_115.py` | 115 API 客户端(超时 30s) |
| `download_from_115.py` | 115 → 本地下载逻辑 |
| `batch_rename_115_cloud.py` | 批量重命名 115 云端脏名(旧工具) |

### 115 重命名 Node 脚本

`~/.hermes/scripts/115-renamer/115.js`(Node.js,独立 cookie `~/.hermes/scripts/115-renamer/cookie.json`)

```bash
node 115.js ls <cid>                       # 列云下载目录
node 115.js rename "<旧名>" "<新名>" <cid>  # 重命名文件/文件夹
```

## 使用方式

```bash
cd ~/.openclaw/scripts/movie-monitor

python3 movie_pipeline.py --mode=monitor     # 抓新片并加 115 离线下载
python3 copy_and_rename_movies.py            # 115 → NAS 复制并重命名
python3 rename_cloud_dirs.py --refresh       # 干跑:出 115 云端改名清单(先给用户确认)
python3 rename_cloud_dirs.py --refresh --apply      # 执行改名(不可逆,只改可信来源)
python3 rename_cloud_dirs.py --refresh --apply-all  # 连拼音缩写目录一起改
python3 health_check.py --dry-run            # 健康检查干跑,空输出+exit 0 = 正常
```

`rename_cloud_dirs.py` 干跑会输出分类清单:文件垃圾 / 非电影目录(镜像·软件·成人) / 剧集动漫 / 已合规 / 可改名 / 待确认,并写 `重命名_*.txt`。

## 命名规范(硬性)

- 最终电影命名必须 **`片名(发行年份)`**,如 `误杀瞒天记3(2026)` —— 目录名和文件名都这样
- **不得残留站点广告词**(电影港 / dygang / 6v电影 / 6v520 / 地址发布页 等)
- 多集剧集:`片名(年份)S01E01.mp4`
- 中点号 `·`(U+00B7)单独 `.replace('·',' ')` 处理,不要放进正则字符类
- 每次「复制重命名」搬运完成后,必须紧接着对 115 云下载源目录跑 `rename_cloud_dirs.py --refresh --apply`,保持 115 侧也合规

## 评分过滤

- **豆瓣 ≥ 7.0 或 IMDb ≥ 7.0** 才下载(`movie_pipeline.py` 的 `RATING_THRESHOLD = 7.0`)
- 页面格式 `◎豆瓣评分:　7.2`(无 `/10`),正则不要写死 `/10`
- 豆瓣 `0.0` = 未开分,必须按「无评分」处理(`<= 0` → `None`),否则会抢占评分判断
- 年代字段页面格式 `◎　年　代　2026`(全角空格、**无冒号**),正则要同时兼容冒号与全角空格

## 关键配置

```python
# cookie(两个文件必须同步更新,否则云端重命名会 990001 失败)
~/.openclaw/scripts/movie-monitor/115_cookie_manual.json   # Python pipeline(client_115)
~/.hermes/scripts/115-renamer/cookie.json                  # Node renamer

source_dir = "/mnt/public/CloudDrive/115open/云下载"   # 115 挂载源目录
target_dir = "/mnt/media/115"                          # 临时目标目录
# 去重检查目录: /mnt/media/电影、/mnt/media/115、/mnt/media/媒体预处理/电影
# 云下载目录 CID: 1870455255659183041
```

- 去重:三个目录任意存在同名电影即跳过;超过 72 小时未修改的目录跳过,减少无效遍历
- `copy_processed.json` 预加载已有电影(数百部)去重缓存

## 115 Cookie 生命周期(重要)

- Cookie 约 **12 天**过期,失效报 `990001 登录超时,请重新登录`
- 自动更新流程:失效 → 微信推送扫码链接+二维码(邮件兜底) → 用户点链接在 115 App 确认 → 自动写两个 cookie 文件 → 校验登录态 → 补跑电影监控
- 扫码链接**仅 120 秒**有效;连续生成多个 token 会让旧链接立即失效 → 一次只发一条
- 用户说「更新 cookie」就立刻跑 `cookie_auto_update.py --request` 并把链接贴进回复
- 微信推送走 `hermes send --to weixin`;iLink 会限流(`ret=-2`),隔 5s 重试一次

## 常见坑(排障速查)

| 现象 | 原因 / 处理 |
|------|------------|
| 日志「找到 0 部」但 2 秒就结束、无「评分过低跳过」 | 站点回空壳/反爬页。`fetch_movies()` 已改为返回 `None`(抓取失败)而非 `[]`;`None` 会写进 `pipeline_notify.txt` 的「⚠ 添加失败」,08:00 健康检查会报警。判读口诀:有「列表页共 N 条影片链接」= 列表 OK |
| `年份(预存):《X》2026(页面抓取失败)` | 详情页年代正则没匹配上(全角空格无冒号);只剩 pending 预存/TMDB 兜底 |
| 每晚刷一堆「⚠ 未找到文件,可能还在下载中」 | `pending.json` 僵死:匹配只认 `magnet_hash` 或 `title[:6]`(如「2026高分」),而 115 侧已改名成「片名(年份)」→ 永远匹配不上。确认片子已入库就清空这些 pending(先备份 `pending.json.bak.<日期>`);清前核对 processed 里已有 md5,避免重复下载 |
| 云端重命名「115文件夹未找到」 | 115 侧已是合规名(已被 `rename_cloud_dirs` 改过),属正常 |
| 21:00 任务 error + `登录超时` | Cookie 过期,走扫码更新流程 |
| 复制后 `--apply` 跳过拼音缩写目录(nmr/xnl/wjz) | 用 `--apply-all`,先干跑确认清单 |
| 旧的 `~/.hermes/scripts/movie-monitor/` | 已弃用,权威目录是 `~/.openclaw/scripts/movie-monitor/` |

## 依赖

```
requests
beautifulsoup4
```

## 历史版本

### v1.5.0(当前)
- 定时任务改为 Hermes cron `no_agent` 脚本模式,补全 08:00 健康检查、19:50 Cookie 预检、周日 10:00 Cookie 自动更新
- 新增 `cookie_auto_update.py`:115 扫码半自动换 Cookie(微信推链接+二维码,邮件兜底)
- 新增 `rename_cloud_dirs.py`:115 云下载目录改「片名(年份)」(干跑分类清单 + `--refresh`/`--apply`/`--apply-all`)
- 评分阈值统一为 豆瓣≥7.0 或 IMDb≥7.0;豆瓣 0.0 按未开分处理
- 抓取层加固:空壳页返回 `None`(不再静默当「没新片」)、年代正则兼容全角空格无冒号
- 明确命名硬性规范、cookie 12 天生命周期与 pending 僵死排障

### v1.4.0
- 增加 `/jddy/`(动漫)分类抓取,URL 日期正则支持 jddy 路径

### v1.3.1
- 修复中点号 `·`(U+00B7)被正则字符类误处理的 BUG(杰克·莱恩 → 杰克莱恩)

### v1.3.0
- 115 文件重命名改调 Node 脚本(文件夹+文件双重)
- TMDB 中文语言优先;集数识别支持 `Kimetsu no Yaiba - 56`

### v1.2.0
- 复制完成后自动重命名 115 云端文件夹和视频文件

### v1.0.0
- 初始版本:IMDb/豆瓣评分过滤、115 离线下载、NAS 同步重命名
