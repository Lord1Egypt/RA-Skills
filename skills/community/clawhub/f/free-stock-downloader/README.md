# 免费素材下载器（Free Stock Downloader）· 免费素材下载 + 许可溯源台账

[![skills.sh](https://skills.sh/b/316285964/free-stock-downloader)](https://skills.sh/316285964/free-stock-downloader)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**下素材，留证据。** 搜索并下载可商用的免费图库/视频库/音乐素材（图片、视频、音乐，覆盖 7 个来源；
部分需 API 密钥，无密钥源在受限网络下可能被限流，实际可用性以每次运行的 `notes` 为准），
每个文件自动经过**真实解码校验**（PIL / ffprobe，无解码器时诚实降级并留痕）、md5 去重，并写入 `provenance.json` 溯源台账：
来源页、直链、作者、许可、宽高、时长、md5、时间——素材进项目后依然可追溯、可对账。

```
🔎 music  ·  healing guitar
  · commons  2 条
  · freesound 1 条
  · mixkit   2 条

📥 共 5 个候选，按来源顺序下载（每类上限 2）
  ✓ commons_Healing_(Kevin_MacLeod)_(ISRC_USUAN1200048).mp3 (13382 KB)

🔍 provenance 巡检: 2 条 -> 素材\healing_guitar\provenance.json
  正常 2 | 缺失 0 | md5 变化 0 | 解码失败 0 | 字段修正 0 | 剔除 0
```

## 为什么用它

- **溯源台账**：每个文件带 `source / page / url / author / license / md5 / downloaded_at`，商用前查账一目了然
- **账实巡检**：`--verify-existing` 逐条核对台账与磁盘（缺失 / md5 漂移 / 解码失败 / 字段漂移自动回写），`--prune` 剔除坏条目
- **许可诚实**：许可不明的来源（360/Bing）一律标 `unknown` 并持续警告，`--licensed-only` 只保留许可明确的来源；CC BY 自动给出署名对象
- **中文友好**：中英文关键词自适应来源顺序，中文长尾词（"池州平天湖 风景"）自动退词重试 + 二字组相关性过滤
- **省流量**：跨关键词相同 URL 直接硬链接复用，不重复下载
- **健壮**：每源独立失败互不影响；429 按 `Retry-After` 退避；下载原子落盘（`.part`）；离线测试 35 个全绿

## 来源一览（均为 2026-12 实测可用）

| 来源 | 图片 | 视频 | 音乐 | 许可 | 需要 Key |
|------|:--:|:--:|:--:|------|:--:|
| Pexels | ✅ | ✅ | ❌ | Pexels License（免费商用） | `PEXELS_API_KEY` |
| Pixabay | ✅ | ✅ | ✅* | Pixabay Content License | 图/视需 `PIXABAY_API_KEY`；*音乐用无头浏览器 |
| Wikimedia Commons | ✅ | ✅ | ✅ | 逐文件返回（CC0 / CC BY / CC BY-SA / PD） | 无 |
| 360 图片 | ✅ | ❌ | ❌ | unknown（须核实） | 无 |
| Bing 图片 | ✅ | ❌ | ❌ | unknown（须核实） | 无 |
| Mixkit | ❌ | ❌ | ✅ | Mixkit License（免费商用） | 无 |
| Freesound | ❌ | ❌ | ✅ | 逐条 CC0 / CC BY（NC 禁止商用） | 无 |

不配任何 Key 也能用 Commons / 360 / Bing / Mixkit / Freesound。
Pixabay 音乐走无头浏览器页面数据（非官方通道，`--no-browser` 可关），商用项目请走官方渠道确认授权。

## 安装

前提：Windows / macOS / Linux，Python 3.9+（无第三方硬依赖；PIL、ffprobe、playwright 均为可选增强）。

**方法一：git clone（推荐）**

```bash
# Codex
git clone https://github.com/316285964/free-stock-downloader ~/.codex/skills/free-stock-downloader
# WorkBuddy
git clone https://github.com/316285964/free-stock-downloader ~/.workbuddy/skills/free-stock-downloader
# TRAE
git clone https://github.com/316285964/free-stock-downloader ~/.trae-cn/skills/free-stock-downloader
```

**方法二：下载 zip**

在 GitHub 仓库页点 **Code → Download ZIP**，解压后把 `free-stock-downloader` 文件夹整体放进
`~/.codex/skills/`（或对应 skill 目录）即可，注意最终路径形如
`~/.codex/skills/free-stock-downloader/SKILL.md`（文件夹名必须与 SKILL.md 里的 `name` 一致）。

装好后对智能体说"帮我找几张 XX 的图，登记来源和许可"即可触发。

## 快速上手

```bash
S=~/.codex/skills/free-stock-downloader/scripts/download_stock.py   # 按实际安装位置调整

# 看有哪些源、当前可用状态
python "$S" --list-sources

# 图片（中文长尾词，自动优先 Commons + 360）
python "$S" -t image -k "池州平天湖 风景" -o ./素材 -l 5

# 英文关键词走 Pexels/Pixabay/Commons
python "$S" -t image -k "sunset lake" -o ./素材 -l 5

# 配乐 / 视频
python "$S" -t music -k "治愈 吉他" -o ./素材 -l 3
python "$S" -t video -k "ocean waves" -o ./素材 -l 2

# 只看候选不下单 / 只留许可明确的 / 机器可读输出
python "$S" -t image -k "城市夜景" -o ./素材 --dry-run
python "$S" -t image -k "城市夜景" -o ./素材 --licensed-only
python "$S" -t music -k "治愈 吉他" -o ./素材 --json
```

质量旋钮：`--min-width 1920`、`--orientation portrait|landscape|square`、`--min-duration 30`；
运维旋钮：`--source commons,so360` 指定源、`--no-browser` 关浏览器、`--verify-existing [--prune]` 台账巡检。
退出码：0 = 有产出（或全部去重复用）；1 = 目录最终 0 素材 / 巡检发现问题；2 = 参数错误。
完整参数与输出布局见 [SKILL.md](SKILL.md)。

## 可选依赖（装了更强，不装自动降级）

| 依赖 | 安装 | 作用 |
|------|------|------|
| Pillow | `pip install pillow` | 图片真实解码校验（无则降级为文件头+体积检查） |
| ffmpeg/ffprobe | 系统安装 ffmpeg 并确保 `ffprobe` 在 PATH | 音视频解码校验与时长/宽高（无则降级） |
| Playwright | `pip install playwright && playwright install chromium` | Pixabay 音乐通道（无则自动跳过该源） |

## API Keys（可选，免费注册）

```bash
export PEXELS_API_KEY="..."    # https://www.pexels.com/api/
export PIXABAY_API_KEY="..."   # https://pixabay.com/api/
```

不配也能用，缺哪个 Key 会在 `provenance.json` 的 `notes` 里提示。

## 合规声明

- 本工具仅提供下载与记录能力；**素材的版权合规责任由使用者承担**
- `license` 为 `unknown`（360/Bing 索引源）或含 `NC`（禁止商用）的素材，**商用前必须逐条到源站核实**
- `CC BY / CC BY-SA` 素材必须署名，`provenance.json` 里的 `author` 即署名对象
- 请遵守各来源网站的条款与访问频率限制；Pixabay 音乐为页面解析通道，仅供个人使用
- 本仓库的 MIT 许可仅覆盖 skill 代码，**不覆盖**你所下载的素材

## FAQ

- **手动删过文件后重跑会跳过该候选？** 会。先 `python "$S" -k "关键词" -o ./素材 --verify-existing --prune` 对账后再跑。
- **把素材文件夹挪到别处了？** 直接在新位置跑 `--verify-existing`，台账里的绝对路径会自动修复回写。
- **中文终端显示乱码？** 脚本输出已强制 UTF-8；若个别终端字体不支持 emoji 会显示占位符，不影响功能。
- **Freesound 只有 128kbps 预览？** 是，原创 WAV 需登录；需要无损改用 Commons 或付费源。

## 离线测试

```bash
cd free-stock-downloader
python -m unittest discover -s tests -t . -v
```

35 个测试全部离线可跑（真实响应 fixture + mock），不需要网络和 API Key。

## License

[MIT](LICENSE)（仅覆盖本 skill 代码）。