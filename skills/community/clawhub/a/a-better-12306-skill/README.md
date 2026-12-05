# A Better 12306 Skill

[![CI](https://github.com/Mirr0ch1/a-better-12306-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/Mirr0ch1/a-better-12306-skill/actions/workflows/ci.yml)
[![License: MIT-0](https://img.shields.io/badge/license-MIT--0-blue.svg)](LICENSE)
[![ClawHub](https://img.shields.io/badge/ClawHub-a--better--12306--skill-5b4bff.svg)](https://clawhub.ai/mirr0ch1/skills/a-better-12306-skill)

一个面向 AI agent 的中国铁路 12306 skill：把余票、席别、车型、经停、换乘、下单和候补串成一个入口。

它不是对现有 12306 skill 的替代，而是把三个开源项目里各自做得好的部分拼到一起，并补上它们共同缺的字段。感谢下面的上游项目。

## 为什么叫 "a better"？

- **一次查询拿全席别**：商务 / 特等 / 优选一等 / 一等 / 二等 / 高卧 / 动卧 / 软卧 / 硬卧 / 软座 / 硬座 / 无座。
- **车型标记和余票同源**：复兴号、智能动车组、静音车厢、温馨动卧、动感号、支持选铺、老年优惠，不需要再查一次。
- **城市查询不漏站**：输入「北京」会覆盖同城所有站，并在结果里显示实际上下车站；同一车次不同到达站会标明。
- **经停只要车次号**：`route --train-code G1`，不用先给 from/to。
- **非常规车次也能查**：V/Y/S/L 等前缀归入 `--type O`，不会因为只认 G/D/Z/T/K 而漏车。
- **查询与交易分离**：原生查询只依赖 Python + requests；登录/下单/候补通过可选后端完成，后端没装也能查票。
- **不排他**：任何一步都可以换浏览器、12306 官方 App 或其他数据源；结果以 12306 实际返回为准。

## 安装

### 方式一：ClawHub（OpenClaw）

```bash
openclaw skills install @mirr0ch1/a-better-12306-skill
# 或
clawhub install @mirr0ch1/a-better-12306-skill
```

安装后 skill 位于客户端报告的目录；ClawHub CLI 当前会写到 `<workdir>/skills/@mirr0ch1/a-better-12306-skill`。

### 方式二：git clone

```bash
git clone https://github.com/Mirr0ch1/a-better-12306-skill.git
cd a-better-12306-skill

# 可选：安装三个上游后端（只有登录/下单/候补/换乘委托需要）
python3 scripts/rail.py setup

# 自检
python3 scripts/rail.py doctor
```

把仓库目录放到 agent 的 skills 目录即可被发现，例如：

- OpenClaw：`~/.openclaw/workspace/skills/a-better-12306-skill`
- omp / opencode / codebuddy 共享：`~/.agents/skills/a-better-12306-skill`

## 使用

```bash
R=scripts/rail.py

# 车站/城市
python3 $R stations 北京
python3 $R stations 上海虹桥

# 余票（日期支持 今天/明天/后天/+N 或 YYYY-MM-DD）
python3 $R search -d 明天 --from 北京 --to 上海 --type G --limit 10
python3 $R search -d 明天 --from 北京南 --to 上海虹桥 --seat 硬座 --seat 二等
python3 $R search -d 明天 --from 北京 --to 成都 --model 复兴号
python3 $R search -d 明天 --from 北京 --to 上海 --model 智能动车组 --model 静音车厢

# 时间窗、最长历时、其他车次前缀
python3 $R search -d 明天 --from 北京 --to 杭州 --depart 06:00-12:00 --max-duration 5h
python3 $R search -d 明天 --from 北京 --to 郑州 --type O --seat 硬座

# 机器可读 / 聊天表格 / 票价
python3 $R search -d 明天 --from 北京 --to 上海 --json
python3 $R search -d 明天 --from 北京 --to 上海 --md
python3 $R search -d 明天 --from 北京 --to 上海 --prices

# 经停站
python3 $R route --train-code G1 -d 明天

# 可选：登录、下单、候补、订单、支付入口（委托上游后端）
python3 $R status
python3 $R book --date 2026-12-05 --from 北京南 --to 上海虹桥 \
  --train-code G1 --seat second_class --passengers 张三 --dry-run
python3 $R waitlist-status
```

完整参数、席别语义和排错见 [`SKILL.md`](SKILL.md) 与 [`references/`](references/)。

## 环境要求

- Python 3.9+（原生查询）
- `requests`：`python3 -m pip install requests`
- Node.js 仅在使用 kirorab 后端或 HTML 输出时需要；不是本 skill 的运行前提
- `git` 仅在执行 `rail.py setup` 拉取上游后端时需要

## 隐私与凭据

- 仓库不包含任何账号、Cookie、token、密码或个人路径。
- 查询默认匿名访问 12306，不需要登录。
- 登录态由上游后端保存在其自己的 `cache/` 目录，已被 `.gitignore` 排除。
- 支付链接/二维码只来自 12306 返回结果或官方 App。
- 不采集、不上报任何使用数据。

## 上游项目与 Credit

本项目的 `scripts/rail.py` 是独立实现，不复制上述仓库的源码。`rail.py setup` 只会在你本机按需 clone 上游仓库，用于可选的登录/下单/候补能力。

| 项目 | 作者 | 本 skill 借鉴/复用的能力 |
|---|---|---|
| [infometa/workbuddyskills · 12306-train-assistant](https://github.com/infometa/workbuddyskills/tree/main/skills/12306-train-assistant) | [infometa](https://github.com/infometa) | 登录、下单、中转下单、候补、订单、支付参数的完整流程；`queryG/queryZ` 余票接口经验 |
| [kirorab/12306-skill](https://github.com/kirorab/12306-skill) | [kirorab](https://github.com/kirorab) | 以席别为中心的余票表（动卧、硬座同表）；车站数据缓存与筛选参数的交互思路 |
| [Joooook/12306-skill](https://github.com/Joooook/12306-skill) | [Joooook](https://github.com/Joooook) | `dw_flag` 车型标记解码（复兴号/智能动车组/静音车厢等）；按车次号查经停的接口组合 |

也感谢 12306 官方前端脚本公开的字段布局，它让席别和车型解码可以对照验证。

本项目与国铁集团、12306 官方无隶属关系；接口和字段可能随时变化，请以 12306 官方页面/App 为准。

## 发布（GitHub + ClawHub 双发版）

版本号写在 `SKILL.md` 的 `version` 和 `CHANGELOG.md` 中。发布流程：

1. 修改代码与文档，更新 `SKILL.md` 的 `version` 和 `CHANGELOG.md`，提交。
2. 打 tag 并推送：

   ```bash
   git tag v1.0.1
   git push origin v1.0.1
   ```

3. GitHub Actions 自动执行：
   - 校验 tag 与 `SKILL.md` 版本一致；
   - 创建 GitHub Release（notes 来自 `CHANGELOG.md`）；
   - 调用 ClawHub CLI，以同一版本号发布到 ClawHub。

首次配置需要在仓库 secrets 中添加 `CLAWHUB_TOKEN`：

```bash
clawhub token | gh secret set CLAWHUB_TOKEN -R Mirr0ch1/a-better-12306-skill
```

手动发布（CI 不可用时）：

```bash
VERSION=1.0.1
clawhub login
clawhub --workdir "$PWD" skill publish . \
  --slug a-better-12306-skill \
  --name "A Better 12306 Skill" \
  --version "$VERSION" \
  --categories lifestyle,productivity \
  --topics "12306,china-railway,train-tickets,travel,high-speed-rail" \
  --source-repo Mirr0ch1/a-better-12306-skill \
  --source-commit "$(git rev-parse HEAD)" \
  --source-ref "v$VERSION" \
  --source-path .
```

ClawHub 发布会先进入安全扫描队列，通过后才会出现在搜索和安装入口；查看状态：

```bash
clawhub skill publication @mirr0ch1/a-better-12306-skill --version 1.0.1
```

## 本地安装与开发

本机运行时不要把 `~/.agents/skills/...` 软链到开发仓库：ClawHub 发布的是整个目录（除 ignore 文件），
软链会让运行时产生的二维码、缓存、Cookie 等未跟踪文件直接出现在仓库里。推荐安装一份只含 HEAD 内容的副本：

```bash
# 安装/更新本机 skill（复制 HEAD，不建立软链）
scripts/install-local.sh

# 开发检查
python3 -m pip install requests
python3 scripts/check_release.py      # 发布前凭据/运行产物检查
python3 -m py_compile scripts/rail.py
python3 -m unittest discover -s tests -v
```

凭据存放位置固定在本仓库之外：

- 后端 Cookie/登录态：`~/.local/share/12306-skill/backends/.../cache/`
- 车站缓存：`~/.cache/12306-rail/`
- 配置：`~/.config/rail12306/`
- 登录/支付二维码：系统临时目录（`/tmp`），失败时才回退到后端目录

`check_release.py` 会扫描 git 跟踪和未忽略的文件，发现 token、私钥、Cookie 文件名或二维码图片时直接失败；CI 和 ClawHub 发布工作流都会先跑它。

## License

本项目使用 [MIT-0](LICENSE)。ClawHub 上的 skill 同样按平台规则以 MIT-0 发布。
