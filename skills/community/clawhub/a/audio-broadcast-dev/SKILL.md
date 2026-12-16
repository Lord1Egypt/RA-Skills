---
name: audio-broadcast-dev
version: 1.0.0
description: 小播鼠定时广播系统的二次开发技能包。在这套系统上做二次开发时使用：接入自己的调度器、接第三方系统（天气、课程表、门禁、监控、车辆）、定制 TTS 音源、做行业专用插件、扩展或封装设备端 HTTP 接口。面向要在这套广播系统上开发新功能的工程师，不是日常放播操作手册。
---

# 小播鼠广播系统 · 二次开发

> **无锡小播鼠网络科技有限公司 / Wuxi Xiaoboshu Network Technology Co., Ltd.**
>
> 本包面向**开发**。日常放播、设备操作、TTS 播报请用 `audio-broadcast` 包。

## 0. 先搞清系统分几层

```
Agent / 第三方系统          ← 你要接的东西
      ↓  HTTP
云平台 / 局域网服务器        ← 可选。连了就能批量远程管
      ↓  HTTP (/user/*)
功放机 / 广播终端            ← 真正放音的设备
      ↑  本地定时器 + 本地 RTC
```

**关键事实，做方案前必须知道：**

1. **定时任务存在设备本地**，由设备自己的时钟驱动。**断网照常执行**，不依赖任何服务器。
2. **多个方案可以同时生效**，系统会按日期自动启用当天落在有效期内的方案，但**不会自动禁用**别的方案。
3. **报警任务**（`iswaring`）不参与定时调度，但外部可以手动触发。

### ★ 三套接口，路径前缀一样但完全不是一回事

**这是最容易踩的坑** —— 三套接口都叫 `/user/xxx`，参数和语义却完全不同：

| | **① AdorMix 广播服务**（本包用的就是这套） | ② 功放机直连 | ③ 功放机新协议 |
| --- | --- | --- | --- |
| 用在哪 | **Agent / 技能包 / 云端集成** | 局域网内自己调设备 | 浏览器端 |
| 地址 | `<AdorMix服务地址>` | `<设备IP>:12080` | `<设备IP>:12080` |
| 鉴权 | **id + token** | 免鉴权 | `X-DS-Token` |
| 设备表示 | `device_seed` / `snids` | `plantid` / `mask` / `fenqu` | — |
| 任务字段 | `weeks` `kind` `jiange` | `playmode` `mask` `fenqu` | — |
| 启停接口 | `enabletask` / `disabletask` | `enable_task` / `disable_task` | — |
| 播放接口 | `urlplay` / `urlstop` | `play_file` / `stop_play` | — |

**选哪套**：

| 你的情况 | 选 |
| --- | --- |
| 要一次管很多台设备、要跟着服务端的任务库走 | **① AdorMix** |
| 只要管一台设备、不想依赖任何服务器、断网也要用 | **② 直连** |
| 要在浏览器里做界面 | **③ 新协议** |

**本包第 1 节列的是 ② 功放机直连那套（免鉴权）。**
**要的是 ① AdorMix 广播服务那套，用 `audio-broadcast-agent` 包** ——
它带的 `scripts/xiaoboshu.py` 和 `references/api.md` 就是 AdorMix 的接口（带 id+token）。

> ⚠️ **凭据处理**：① 要账号密码换 token；②③ 不需要，但别把 `/user/*` 暴露到公网。
> 任何一套的凭据都**不要写进代码或提交进仓库**，用环境变量或配置文件注入。

> ⚠️ **凭据处理**：`/user/*` 免鉴权是给局域网内的老设备用的兼容边界。做二次开发时**不要**把凭据写进代码或提交进仓库，用环境变量或配置文件注入。

---

## 1. 功放机直连接口清单（② 号那套，免鉴权）

全部是 `POST`/`GET`，基础地址 `<设备IP>:12080`（老设备也可能只有 80 端口）。

### 任务

| 接口 | 作用 | 关键参数 |
| --- | --- | --- |
| `/user/list_task` | 列某方案的任务 | `plantid` |
| `/user/list_alltask` | 列全部任务 | — |
| `/user/add_task` | 新建任务 | 见下 |
| `/user/edit_task` | 改任务 | `id` + 要改的字段 |
| `/user/cp_task` | 复制任务 | `id` |
| `/user/del_task` | 删任务 | `id` |
| `/user/enable_task` | 启用 | `id` |
| `/user/disable_task` | 禁用 | `id` |
| `/user/start_task` | 立即触发 | `id` |
| `/user/stop_task` | 停止 | `id` |

**`add_task` 字段：**

| 字段 | 说明 |
| --- | --- |
| `name` | 任务名（UTF-8） |
| `starttime` / `endtime` | **`HH:mm:ss`**，24 小时制 |
| `playmode` | 播放模式：`1`=单次 `2`=循环 `3`=每周 `4`=每月 |
| `files` | 音频文件，**多个用 `|` 分隔** |
| `mask` | 播放分区掩码，**7 位**，如 `1111100` |
| `fenqu` | 分区号 |
| `plantid` | 所属方案 id |
| `iswaring` | 报警任务：`1`=是 `0`=否 |
| `task_status` | `1`=启用 `0`=禁用 |

> 🕐 **时间格式必须是 `HH:mm:ss`。** 老设备用 `h:m:s` 是 12 小时制，`13:00` 这类下午时间永远匹配不上。写代码时统一用 24 小时制零填充。

### 方案

`/user/list_plant`、`/user/add_plant`、`/user/cp_plant`、`/user/del_plant`、
`/user/enable_plant`、`/user/disable_plant`、`/user/edit_plantname`、`/user/edit_plantdate`

方案的 `startdate` / `enddate` 用 `yyyy-MM-dd`，**允许 `2026-7-31` 这种不补零的写法**，解析时宽松处理。

### 文件与播放

| 接口 | 作用 |
| --- | --- |
| `/user/listfile` | 列音频文件 |
| `/user/uploadfile` | 上传音频（multipart） |
| `/user/deletefile` | 删文件 |
| `/user/play_file` | 播放文件或 URL |
| `/user/play_test` | 测试播放 |
| `/user/stop_play` | 停止播放 |
| `/user/set_vol` | 设音量 |
| `/user/get_amixer` / `/user/set_amixer` | 读/写声卡路由 |

### 报警

`/user/startwarning`（触发报警播报）、`/user/save_waringid`（绑定报警源 id）

### 配置

`/user/get_config`、`/user/save_fuwuip`（服务器地址）、`/user/save_fuwuport`（服务器端口）、
`/user/save_isoconnect`（开机自动连服务器）、`/user/save_updateurl`、
`/user/save_sn`、`/user/save_save_vs`、`/user/save_fenqu6`、`/user/save_isfenqu_cl`、
`/user/save_isopenws`、`/user/save_opentcp`、`/user/save_isgfdyuan`、
`/user/save_localcdn`、`/user/save_upstreamcdn`

### 时间与备份

`/user/get_time_now`（读设备时间）、`/user/backup_start`、`/user/backup_import`（**需 `confirm=1`**）、
`/user/backup_import_check`、`/user/backup_progress`、`/user/backup_check`、`/user/backup_download`

### 鉴权与系统

`/user/auth_setup`（首次设密码）、`/user/auth_login`、`/user/auth_logout`、
`/user/auth_state`、`/user/auth_reset`（用设备序列号重置）、`/user/update_self`（固件自更新）

---

## 2. 二次开发常见切入点

### 2.1 接第三方系统做决策

这是这套系统最有价值的用法：**第三方系统算出一个"要不要播"或"播什么"的结论，设备只负责执行。**

典型结构：

```
第三方系统（天气/门禁/监控/车辆/排课）
      ↓  判断 + 生成文案
你的适配层
      ↓  调用 /user/play_file  或  /user/add_task
设备
```

**要不要临时播一段话** → `/user/play_file`（URL 或文件）
**要不要改这个任务的开关** → `/user/enable_task` / `/user/disable_task`
**要不要新建一个任务** → `/user/add_task`

**断网时的行为要提前想清楚**：设备本地任务照常播，第三方系统下发的临时播报在断网期间发不出去。如果这个场景不能接受，**关键播报必须预置成设备本地任务**，第三方系统只负责启停。

### 2.2 批量建任务（课程表、排班表）

一张表 → 几十个任务，**不要循环调几十次接口**，用一次批量：

1. 先 `/user/list_plant` 拿到方案 id
2. 先 `/user/listfile` 拿到音频文件名（`files` 字段要的是文件名，不是 id）
3. 按行生成任务，**先全部 `add_task` 并收集返回的 id**
4. 再统一做校验和修正

**一定要做冲突检查**：同一时刻两个任务播同一个文件 = 真冲突；只是时间重叠但播不同文件 = 可能是有意错峰。

### 2.3 定制 TTS 音源

`/user/play_file` 接受 URL，所以你可以：

- 自建 TTS 服务，出 **mp3 URL** 直接播
- 用不同音色/语速/情绪合成播报
- 拼接模板：`"现在是{time}，{event}，请{action}"`

TTS 播出来的临时文件要定期清理（`cleanup_tts.py` 就是干这个的）。

### 2.4 做行业专用插件

在技能包或你自己的仓库里封装一层，把上面的接口包成领域语言：

```
学校：set_class_schedule(表) / should_play_sports_broadcast(天气) / cancel_all(年级)
工厂：on_vehicle_enter(车牌) / on_door_open(门禁点) / on_alarm(监控事件)
医院：call_patient(床号) / on_code_called(号码)
```

**原则**：接口薄、决策厚。**决策逻辑放在外部**，设备端只做执行，这样断网时行为可预测。

### 2.5 扩展或封装设备端接口

设备端是 Qt 写的，加接口的路径：

| 位置 | 加什么 |
| --- | --- |
| `requestmapper.cpp` | 路由分发 |
| `controller/dumpcontroller_add_user.cpp` | `/user/*` 业务实现 |
| `mainwindow_auth.cpp` | `/api/*` 鉴权业务 |
| `plantlist.cpp` | 任务/方案调度逻辑 |
| `device/web/index.html` | 触屏网页 |

**加新接口时必须保持 `/user/*` 旧协议可用** —— 已售出的客户端零改动依赖它。

---

## 3. 安全与合规

- **凭据从环境变量/配置注入**，不要硬编码，不要提交进仓库
- **`/user/*` 免鉴权是兼容边界，不是安全边界**。要对外暴露，走 `/api/*` + `X-DS-Token`
- **`/user/exesql` 能执行 SQL**，**绝对不要暴露到公网**
- **备份导入必须带 `confirm=1`**，这是防止误覆盖生产数据的硬保护，不要去掉
- **固件升级用"先替换文件再整机重启"**，不要用 `/user/update_self`（跨文件系统 move 会失败但仍返回成功）
- **不要改动设备的 UDP 12345 心跳** —— 那是客户自己的硬件看门狗，断了会重启整机

---

## 4. 调试建议

| 症状 | 先查 |
| --- | --- |
| 任务到点不播 | 时间是不是 `HH:mm:ss`、任务 `task_status` 是不是 1、方案有没有启用、`files` 里的文件名对不对、`mask` 分区对不对 |
| 改了任务没生效 | 是不是改的是另一个方案下的任务；方案有没有过期 |
| 播报有声音但设备不响 | `set_vol` 音量是不是 0；分区 `mask` 选的是不是实际接了音箱的那一路 |
| 设备时区/时间不对 | `/user/get_time_now` 读出来对不对；设备 RTC 走的是 UTC+8 |
| 批量建了一堆任务但没法用了 | 先停再禁用再删，别直接删正在播的 |

---

## 5. 浏览器喊话（H5 / WebSocket）

让**互联网上的任意浏览器**直接对着设备喊话 —— 打开网页对着麦克风说话，音箱就响。

**两条路：**

| 浏览器位置 | 连接地址 | 协议 |
| --- | --- | --- |
| 局域网内 | `ws://局域网服务器IP:23020` | WS 直连，不经 nginx |
| 互联网 | `wss://你的域名/wss23020` | WSS，经 nginx 443 反代 |

**服务端要开放的端口**：`23020`(WS)、`3333`(设备)、`6000`/`6001`(NetCross)、`6002`(Data)

**nginx 关键配置**（三段前缀：`/api12080` 设备 API、`/file12080` 音频文件、`/wss23020` WebSocket）：

```nginx
location /wss23020 {
    proxy_pass http://localhost:23020;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    proxy_read_timeout 3600s;   # 一定要放大，否则说几十秒就没声了
}
```

**示例 demo 的工作原理**：浏览器录麦 → `lame` 在浏览器端实时编码成 MP3 → WebSocket 推给服务端 → 转成设备能播的音频。

> 详细架构、完整 nginx 配置、联调排查表见 `/p/audio-broadcast-skills/docs/browser-call`
> 对外 API 的完整说明见 `/p/audio-broadcast-skills/docs/openapi`

---

## 6. 相关包

- `audio-broadcast` —— 日常放播、TTS 播报、设备状态、定时任务管理
- `audio-broadcast-agent` —— 让 Agent 用自然语言控制整套系统，含行业场景库
