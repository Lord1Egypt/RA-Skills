---
name: a-better-12306-skill
description: 查询中国铁路 12306 余票、经停站、中转换乘，并辅助登录、下单、候补、订单与支付入口。覆盖商务/特等/优选一等/一等/二等/包座/高软/动卧/软卧(一等卧)/硬卧(二等卧)/软座/硬座/无座，以及复兴号、智能动车组、静音车厢、温馨动卧、动感号、选铺、老年优惠标记。用户提到火车票、高铁票、动车票、余票、车次、经停站、中转、候补、12306 时使用。
version: 1.0.1
metadata:
  openclaw:
    emoji: "🚄"
    homepage: https://github.com/Mirr0ch1/a-better-12306-skill
    requires:
      bins:
        - python3
---

# 12306 出行助手

目标：把「查票 → 比较 → 中转 → 下单/候补 → 支付入口」串起来，并让席别和车型信息完整可见。

本 skill 是一组默认做法，不是排他约束：任何一步都可以改用浏览器、12306 官方 App、其他已安装的 12306 工具或数据源；不同来源冲突时，以 12306 实际页面/接口返回和用户确认为准。

## 0. 先判断需要哪类能力

| 需求 | 首选 | 说明 |
|---|---|---|
| 余票（含动卧/硬座/一等卧/二等卧） | `rail.py search` | 原生解析，一次请求拿全字段 |
| 复兴号 / 智能动车组 / 静音车厢 | `rail.py search --model` | 与余票同一次请求，无需额外查询 |
| 同城多站、精确站名 | `rail.py stations` + `search` | 城市查询会覆盖同城所有站 |
| 车次经停站 | `rail.py route` | 只要车次号，不需要 from/to |
| 中转换乘 | `rail.py transfer` | 委托 workbuddyskills 后端；也可自行查两段 |
| 登录 / 下单 / 候补 / 订单 / 支付入口 | `rail.py book|waitlist|orders|...` | 委托 workbuddyskills 后端 |
| 需要图形化/App 操作 | 浏览器或官方 App | 验证码、人脸、支付更适合在官方客户端完成 |

原生部分只依赖 Python 3 + `requests`；委托部分需要安装 workbuddyskills 的 `client.py`。

## 1. 安装与更新

先进入本 skill 目录（下文用 `<skill-dir>` 表示）：

- OpenClaw / ClawHub 安装：客户端报告的 skills 目录（CLI 可能是 `<workdir>/skills/@mirr0ch1/a-better-12306-skill`）
- omp / opencode / codebuddy 共享安装：`~/.agents/skills/a-better-12306-skill`
- 直接 clone 仓库：仓库根目录就是 skill 目录

```bash
cd <skill-dir>

# 安装三个开源后端（只有委托命令和对照排查需要）
python3 scripts/rail.py setup

# 以后更新
python3 scripts/rail.py setup --update

# 自检
python3 scripts/rail.py doctor
```

- 默认安装到 `~/.local/share/12306-skill/backends/`，可用 `RAIL12306_HOME` 改目录。
- 如果已经有 `workbuddyskills/skills/12306-train-assistant/client.py`，把路径写进 `~/.config/rail12306/config.json` 的 `infometa_client`，或设 `RAIL12306_INFOMETA_CLIENT`。
- 原生 `search/stations/route` 不依赖这些 clone。

## 2. 常用命令

```bash
# 已 cd 到 <skill-dir>
R=scripts/rail.py

# 车站/城市解析
python3 $R stations 北京              # 列出同城主要车站
python3 $R stations 上海虹桥
python3 $R stations 北京 --all --json

# 余票：日期支持 今天/明天/后天/+N 或 YYYY-MM-DD
python3 $R search -d 明天 --from 北京 --to 上海 --type G --limit 10
python3 $R search -d 明天 --from 北京南 --to 上海虹桥 --seat 硬座 --seat 二等
python3 $R search -d 明天 --from 北京 --to 成都 --model 复兴号
python3 $R search -d 明天 --from 北京 --to 上海 --model 智能动车组 --model 静音车厢
python3 $R search -d 明天 --from 北京 --to 杭州 --depart 06:00-12:00 --max-duration 5h
python3 $R search -d 明天 --from 北京 --to 上海 --type O   # O=其他车次，含 V 等非常规前缀
python3 $R search -d 明天 --from 北京 --to 上海 --json
python3 $R search -d 明天 --from 北京 --to 上海 --md      # 聊天里直接贴表格
python3 $R search -d 明天 --from 北京 --to 上海 --prices

# 经停站（不需要 from/to）
python3 $R route --train-code G1 -d 明天
python3 $R route --train-code V599 -d 明天 --json
```

席别别名：`商务/特等/优选/一等/二等/高卧/动卧/软卧/硬卧/软座/硬座/无座`（也接受 `swz/tz/gg/zy/ze/gr/dw/rw/yw/rz/yz/wz`）。
车型别名：`复兴号/智能动车组/静音车厢/温馨动卧/动感号/支持选铺/老年优惠`，可写 `F/S/Q/R/D/P/L`。

## 3. 下单、候补、订单（委托）

这些命令参数原样传给 workbuddyskills 的 `client.py`：

```bash
python3 $R status                 # 登录状态
python3 $R qr-login               # 生成二维码登录图片
python3 $R passengers --limit 50
python3 $R book --date 2026-12-05 --from 北京南 --to 上海虹桥 \
  --train-code G1 --seat second_class --passengers 张三 --dry-run
python3 $R book --date 2026-12-05 --from 北京南 --to 上海虹桥 \
  --train-code G1 --seat second_class --passengers 张三
python3 $R pay --pay-channel alipay
python3 $R orders --where G
python3 $R waitlist --date 2026-12-05 --from 北京南 --to 上海虹桥 \
  --train-code G1 --seat second_class
python3 $R waitlist-status
python3 $R transfer --date 2026-12-05 --from 深圳 --to 拉萨 --limit 5
```

委托命令找不到后端时，会提示安装或改用其他工具，不会伪造结果。

## 4. 标准工作流

1. **解析需求**：日期（转 `YYYY-MM-DD`）、出发/到达城市或车站、时间窗、席别、车型、人数。
2. **确认车站**：用户给城市时直接 `search`，同城多站会自动展开；结果表会显示实际出发站/到达站。需要精确站名时先 `stations`。
3. **查询与筛选**：先用较宽条件查，再按 `--seat/--model/--depart/--max-duration` 收窄；不要只报一个车次，给 2–5 个可比选项（时间、历时、席别、价格）。
4. **中转**：优先同站换乘，其次同城换站；同站预留 20–30 分钟，跨站另加市内交通时间。可用 `transfer`，也可拆成两段 `search` 自己组合（更可控）。
5. **下单前复述**：日期、车次、出发/到达站、席别、乘车人、票价；确认后再提交。
6. **下单后**：先 `--dry-run`，再正式 `book`；拿到订单号后 `pay` 取支付参数，并提示也可去 12306 App「待支付订单」完成。
7. **候补**：目标席别为「无」时用 `waitlist`；提交后用 `waitlist-status` 查兑现；取消用 `waitlist-cancel`。

## 5. 数据语义（避免误读）

- `有` = 可售但 12306 未给具体张数；数字 = 剩余张数；`无` = 售罄；`--` = 该车次没有此席别。
- 12306 对 ≥20 张常显示 `有`，所以「有」不等于「很多」，也不等于「一定能买到」。
- 城市查询会返回同城多个到达站，同一车次可能出现多条（不同到达站/不同计费区间）；表头会提示去重后的班次数。
- 卧铺列含义随车次变化：`软卧` 列可能是软卧(4)或一等卧(I)，`硬卧` 列可能是硬卧(3)或二等卧(J)，`高卧` 列可能是高级软卧(6)或高级动卧(A)，`动卧` 列对应 F 型动卧。`--json` 的 `seat_types` 给出该车次实际席别。
- 车次前缀不只有 G/D/C/Z/T/K：还会出现 V、Y、S、L 等；`--type O` 用来包含这些「其他」车次。
- 车型标记来自 12306 `dw_flag`：智动、复兴、静音、温卧、动感、选铺、老年优惠；它们是标签，不代表余票或正晚点。
- `老年优惠`/`支持选铺` 后面的编码表示适用席别，不是车次号。

## 6. 安全与资金

- 登录优先二维码；避免把密码写进命令历史、脚本或聊天记录。
- 提交订单、候补、支付前先向用户复述并确认；先 `--dry-run`。
- 支付链接/二维码只从 12306 返回结果或官方 App 获取，不构造、不转发给第三方。
- 退票、改签本工具不直接执行：引导到 12306 App/官网对应订单操作。

## 7. 排错

| 现象 | 处理 |
|---|---|
| 返回 `error.html` 或非 JSON | 触发风控/频率限制：等 30–60 秒、降低频率；`search` 会自动轮换 `queryG/queryZ/queryA/queryO` |
| 站名识别失败 | `rail.py stations <名字>` 看候选；城市写城市名，精确站写全称 |
| 日期报错 | 12306 只查今天及以后；把「明天/后天」转成实际日期 |
| 查询为空 | 放宽席别/车型/时间；换相邻大站；拆成两段查中转 |
| 委托命令提示找不到 client | `rail.py setup`，或配置 `infometa_client` 路径 |
| 经停站查不到 | 当天可能不开行；换日期或确认车次号（如 G1 与 G01 不同） |

## 8. 其他实现（可混用）

- **workbuddyskills 12306-train-assistant**：登录/下单/候补/订单/支付/中转最完整；`left-ticket` 文本会显示票价。
- **kirorab/12306-skill**：Node 实现，输出 HTML/Markdown，席别筛选直观；城市名默认解析到主站，查同城其他站需写精确站名。
- **Joooook/12306-skill**：`train_filter_flags` 支持 F 复兴号/S 智能动车组，站点/经停接口清晰；其 CLI 初始化会访问已改为登录页的 `lcQuery/init`，在 2026-11 后的环境可能直接报错，使用前先跑一次确认。
- 详细命令与坑见 `references/backends.md`；字段映射与接口说明见 `references/12306-fields.md`。

任何后端失败都不影响其他路径：优先保证给用户可核验的结果，不猜余票、不编车次。
