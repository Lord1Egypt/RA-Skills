---
name: teaching-assistant
description: 高职教师AI教学助手：学习通学情查询（作业/签到/成绩）、课前报告、两版PDF学情报告（简洁版+详细版，含图表/知识点/风险名单/校徽，简洁版附AI逐字复习讲义）、学生端个性化练习应用（真题库/组卷/错题本/AI答疑/课前探活）、多课程多班级课表、双层心跳守护（定时自愈+兜底出报告+邮件送达）。触发词：课前报告、谁没交作业、签到率、学情、课表、漏交名单、薄弱知识点、生成报告、PDF报告、学情报告排版、风险名单、加校徽、教学数据、学生练习、AI答疑、心跳、定时任务、从零复现。当用户是教师并询问学习通数据、要生成课前/课后学情报告（口头或PDF）、查询作业提交/签到情况、做学生练习应用、管理上课时间表、排查定时任务时使用本技能。
agent_created: true
---

# AI教学助手（学习通教学闭环）

为高职教师打造的学习通学情工具链：查询作业/签到/成绩数据、自动生成课前学情报告、管理课表并在上课前提醒。

> **需求以 `references/requirements.md` 为准**（A–K 十一组，每条带验收标准与落点）。
> **换机从零复现看 `references/bootstrap.md`**（环境→安装→扫码→课表→出报告→学生端→定时→心跳→验收，一步步照做）。
> 改口径/版式前先改需求清单，再改代码；交付前按 G6 逐条对照验收。

## 当前运行范围（两门课 · 六个班）

| 课程 | 班级 | 教材/进度特征 |
|---|---|---|
| 人工智能通识 | 人工智能2601、人工智能2602 | 同一套通识教材，5~7 次作业 |
| 计算机网络基础 | 人工智能2601、人工智能2602 | **人工智能专业教材**：全学期 17 次作业、18 次签到 |
| 计算机网络基础 | 大数据2601、大数据2602 | **大数据专业教材**：仅 9 次作业、9 次签到，进度与要求都不同 |

**红线：同名班级（"人工智能2601/2602"）同时出现在两门课里。** 所有数据目录、缓存、输出必须带**课程维度**：
`pdf/out/<课程>/<班级>/`（`common.class_dir(clazz, out_root=None, course=...)` 已强制）。只按班级名建目录会互相覆盖、数据串课。两本计网教材的作业次数不同是正常的，不要互相补齐，也不要合并统计。

## 数据新鲜度铁律（每次上课前必须现抓最新数据）

**课一直在上，学习通数据天天在变**（作业提交数、批改分、签到都滚动更新）。任何"数据旧"都算 bug。三条链路必须守住：

| 链路 | 是否实时 | 保证做法 |
|---|---|---|
| 文本课前报告（自动化调用） | ✅ 实时 | `run_report.py → gather_class_report` 每次直打学习通接口；`load_session()` 只缓存 cookie（免扫码），**不缓存业务数据**。报告头部打印"数据抓取时间"，非缓存可核对 |
| 两版 PDF | ⚠️ 中间文件会旧 | `fulldata.json` 是本地快照：**每次课前必须重跑 `build.py data <课程> <班级>`（或 `build.py all`）现抓**，绝不能只跑 `tex`/`compile` 用旧 fulldata |
| 学生端刷题应用 | ⚠️ 发布即快照 | 题库 `bank.json` + 云库 `students` 是发布那天的静态数据：**定期/每次上课前用 `student_app/refresh_student_data.py <课程> <班级> <应用目录>` 现抓题库+档案→重建 index.html→生成灌库SQL**，再灌库+重新发布 |

- **自检**：`python scripts/fresh_check.py [--out <workspace>]` 扫描各产物 mtime，超阈值（默认24h）即列 STALE 并给出刷新命令；`--json` 供程序调用。换机/长时间未用后先跑它。
- **报告可核对**：文本报告头部写"数据抓取时间: YYYY-MM-DD HH:MM:SS · 学习通实时接口（非缓存）"；`bank.json`/`plan_students.json` 也带 `fetch_time` 字段。
- **会话失效**：抓数报 `SESSION_EXPIRED` 时跑 `run_report.py --qr` 扫码，不要用旧 cookie 硬撑（会抓到异常数据）。
- **禁止行为**：不许把某次抓的 `fulldata.json`/`bank.json` 当长期数据源反复用；不许在报告里复用上次抓数时间假装新鲜。

## 快速使用

所有功能通过 `scripts/tools.py` 调用（Python 需已装 requests；pdf 子命令需 matplotlib 的解释器）：

```bash
SKILL=<本技能scripts目录的绝对路径>

python "$SKILL/doctor.py"                          # 环境自检：依赖/会话/课表/定时/心跳配置
python "$SKILL/tools.py" status                    # 状态总览：会话/课表/日日新
python "$SKILL/tools.py" courses                   # 我教的课列表
python "$SKILL/tools.py" classes 人工智能通识       # 某课程的班级
python "$SKILL/tools.py" who-missing 人工智能通识 人工智能2601   # 没交作业的学生
python "$SKILL/tools.py" weak-points 人工智能通识 人工智能2601   # 薄弱知识点(规则版)
python "$SKILL/tools.py" sign 人工智能通识 人工智能2601 --last    # 上次签到
python "$SKILL/tools.py" sign 人工智能通识 人工智能2601 --all     # 累计签到统计
python "$SKILL/tools.py" report 人工智能通识 人工智能2601        # 完整课前报告（纯文本）
python "$SKILL/tools.py" pdf 人工智能通识 人工智能2601 --logo 校徽.jpg   # 两版PDF（简洁+详细，含讲义）
python "$SKILL/tools.py" pdf 人工智能通识 人工智能2601 --force           # 改了 modules.json → 重写讲稿
python "$SKILL/tools.py" timetable --list          # 课表
python "$SKILL/tools.py" timetable --add 3 08:00 计算机网络 大数据2601 10   # 添加
python "$SKILL/tools.py" timetable --rm 3 08:00    # 删除
```

> ⚠️ 发布包说明：本包为**通用模板**——不含任何账号会话（`session.json` 首次扫码生成）、课表（`timetable.json` 用 `timetable --add` 自建）、历史学情数据（`pdf/out/` 运行时现抓）。示例中的课程班级名（`人工智能通识`/`人工智能2601`/`大数据2601` 等）请替换为你自己的。

自然语言映射示例：
- "1班谁没交作业" → 先确认是哪门课的哪个班（同名班跨课程），再 `who-missing <课程> <班级>`
- "今天上课前给我出个报告" → 查课表确认课程班级后跑 `report`
- "帮我加节课，周三早上八点，计网大数据2班" → `timetable --add 3 08:00 计算机网络 大数据2602`

## 会话管理（关键）

- 学习通登录态缓存在 `scripts/session.json`（与 tools.py 同目录），**有效期数周**
- 输出 `SESSION_EXPIRED` 时：告知用户运行 `python "$SKILL/run_report.py" --qr`，会弹出二维码图片，用户用学习通App扫码后自动缓存会话
- 绝不在报告/对话中展示用户密码或 cookie 内容
- 会话有效性以 `schedule.load_session()` 真实探测为准，**不要用"缓存了多少小时"猜测**（会误报）

## 课前报告说明

`report` 子命令（内部调 `run_report.py`）生成的报告含三部分，写入 `scripts/reports/` 并打印到标准输出：
1. **作业完成情况**：漏交学生名单表（按缺交次数排序，含学号/平均分）
2. **薄弱知识点**：优先用本地日日新中转（`http://127.0.0.1:8018/v1/chat/completions`，模型 `sensenova-6.8-flash`）归纳；不可用时自动降级为规则统计
3. **签到情况**：上次签到率+未签名单；累计签到（全勤人数、出勤率低需关注学生）

作业截止判定（已内置）：有 endTime 且已过=已截止；无 endTime 但发布超3天=视为已截止；其余=进行中。薄弱归纳只算已截止作业；均分0表示未批改不算薄弱；进行中作业只提示督促补交。

## 两版 PDF 学情报告（课前速览 + 详细版）

教师上课前只有**十分钟**（要扫一眼、点名、再照讲义讲），所以**必须出两版**，不要合成一份长报告：

| | 简洁版 brief（2 页速览 + 讲义页） | 详细版 detail（4–6 页） |
|---|---|---|
| 用途 | 第 1 页扫一眼；第 2 页风险名单点名；第 3 页起**照着念的逐字讲义** | 课后复盘、约谈前查明细 |
| 范围 | **只看"上一次"**：上次作业/签到 + 上次知识点 + 薄弱模块 + 十分钟复习计划 + 风险名单 + 讲义 | 全部历史累计 + 逐次作业明细 + 学生分层名单 |

命令（`$SKILL` = 本技能 scripts 目录；用**装有 requests + matplotlib 的 python**，本机为 `.../binaries/python/envs/default/Scripts/python.exe`）：

```bash
$SKILL/pdf/build.py  all  <课程> <班级> [--logo 校徽.jpg]   # 一键全流程
$SKILL/pdf/build.py  data <课程> <班级>        # 拉数据 + 预警分级 + 务实分类
$SKILL/pdf/build.py  questions <课程> <班级>   # 抓真实题干（知识点的唯一来源）
$SKILL/pdf/build.py  knowledge <课程> <班级>   # 知识点掌握度 + 风险名单
$SKILL/pdf/build.py  tutorial <课程> <班级> [--force]  # AI 写课前十分钟逐字讲稿（4 段）
$SKILL/pdf/build.py  charts   <课程> <班级>    # 指标卡 + 掌握度条形图
$SKILL/pdf/build.py  tex      <课程> <班级>
$SKILL/pdf/build.py  compile  <课程> <班级>    # xelatex 两遍，校验页数与报错
```

输出在 `$SKILL/pdf/out/<课程>/<班级>/`：`brief.pdf`、`detail.pdf`、`tutorial.json`、`brief.tex`、`detail.tex`、`modules.json`、各步骤 JSON、`charts/`。

**关键一步（不可省）**：`questions` 跑完后，读 `out/<课程>/<班级>/questions.json` 里的真题题干，手写 `out/<课程>/<班级>/modules.json`：

```json
{
  "modules": {"作业6": "深度学习·CNN/RNN/LSTM", "作业7": "数字图像处理·直方图与边缘检测"},
  "last_kps": [{"name": "边缘检测", "detail": "Sobel/Canny/Prewitt/Laplacian 算子"}],
  "common_traits": ["题量大、细节易混", "简答论述答不全"],
  "review_plan": [["0--2", "上次作业讲评", "通报未交名单，不展开讲题"], ["2--7", "深度学习", "讲透 1-2 道典型题"]],
  "module_advice": {"深度学习·CNN/RNN/LSTM": "挑高频错题讲评，不逐题讲"},
  "weak_line": 82
}
```

不填就只能按作业名占位并告警——**知识点必须具体，不能只写"作业3"**。

### 讲义步骤（tutorial）：老师要站在讲台上照着念

`tutorial` 步调本地中转（`127.0.0.1:8018`，sensenova-6.8-flash → deepseek-flash → kimi-k3）生成 `tutorial.json`：

```
opening            开场逐字稿（先报提交/签到，再切知识点）
blocks[4]          0--2 / 2--5 / 5--8 / 8--10 四段，每段含
  script[]         3--5 段可直接念的口语稿（全文 ≥1200 字）
  board[]          板书要点；ask{q,a} 提问+答案；pitfall{wrong,right} 易错纠正；sum 收束
quiz               随堂小测（30 秒）；bridge 过渡语（留【本节新课】占位）
short_answers[]    上次作业简答题的"三句话答法"速答卡
```

- **主线只讲"上一次"的知识点**，历史薄弱模块最多一句话搭桥；
- 未批改时禁止出现"你们得分低"，改说"从题目设置看容易卡在……"；
- 429 限流会退避重试并逐模型降级；全部失败才退回规则骨架（`source=rule`，PDF 里会标注）；
- `tutorial.json` 存在且 `meta.last_work` 相同则跳过重写，`--force` 强制重生成——**改完 modules.json 记得 `--force`**。

brief 第 3 页起渲染讲义：正文常规字重（讲稿）、灰框内板书/提问/易错（不看）、页尾手写记录区。

改完 `modules.json` 的三个动作：`build.py tutorial <课程> <班级> --force` → `tex` → `compile`；只改知识模块名可不动讲稿，`tutorial` 会自动 skip。

规格、口径、配色、版式、坑清单见 `references/report-spec.md`。四条最容易被改错的红线：

1. **累计历史不进简洁版**；简洁版只讲"上一次"。
2. 上次作业未批改（均分 0）时**不写掌握度**，只写"尚未批改 + 题目覆盖要点"。
3. 建议必须区分**态度型**（成绩不差、只是不交/缺勤 → 催交点名，不辅导知识）和**能力型**（全勤全交但分低 → 课后错题精讲）。
4. 讲义是**逐字稿**不是提纲：能照着念、四段合计 10 分钟、每段有板书/提问/易错，且与第 1 页计划表同一时间轴。

改版式后务必目视检查：`pdftoppm -png -r 90 <pdf> /tmp/p` 逐页看，确认速览仍是 2 页、无标题落单（分块标题前加 `\needspace`）、无表格裁切、讲义页不是只剩半页空白。

## 学生端个性化练习（云服务应用，子功能）

教师侧的学情数据 → 学生手机上的练习方案。**从零复现的全部物料都在 `scripts/student_app/`**，不依赖任何项目里的实体文件。六个环节：

```bash
# ① 抓真题库（教师端 view-work 自带答案/难度，不用 AI 编题）
$SKILL/pdf/bank.py <课程> <班级>
# ② 算学生档案 + 焦点，并导出前端题库 bank.json
$SKILL/pdf/plan.py <课程> <班级> --app <应用目录>
# ③ 从模板 + 题库 + 云配置，合成单文件 index.html（SDK/题库都已内联）
python $SKILL/student_app/make_app.py <应用目录>/bank.json $SKILL/student_app/app_config.json <应用目录>
# ④ 用 cloud-service 建三张表 + get_student 函数 + RLS（SQL 见下）
# ⑤ 把 plan_students.json 灌进 students 表
python $SKILL/student_app/seed_students.py <数据目录>/plan_students.json --out seed.sql
# ⑥ 发布 index.html 为静态应用 → 真浏览器验收 → 二维码发学生
```

**从零复现物料（`scripts/student_app/`）**：
- `index.template.html` —— 前端单文件模板，SDK 已内联；题库/endpoint/publishableKey 是占位符（`__BANK_JSON__` / `__ENDPOINT__` / `__OAUTH_RELAY__` / `__PUBLISHABLE_KEY__`）。已实测：用本模板 + `bank.json` + 真实配置重建出的 `index.html` 与线上版本**逐字节一致**。
- `app_config.example.json` —— 云配置模板，复制成 `app_config.json` 填你自己的 endpoint / oauthRelayBaseUrl / publishableKey（发布应用后平台提供，或从已上线应用的 CFG 段抄）。
- `make_app.py` —— 占位符注入器，产出可发布的 `index.html`；`--verify` 自检模板完整性。
- `cloud_schema.sql` —— 云数据库结构（**与线上实例实测一致**）：三表 DDL、`get_student` 函数、RLS、GRANT，逐条贴进 `db_exec_sql`。
- `seed_students.py` —— `plan_students.json` → INSERT SQL（脚本不直连库，符合 cloud-service"库操作只走 MCP 工具"的约束）。
- `refresh_student_data.py` —— **刷新数据（治"数据旧"）**：一条命令现抓题库+学情→重建 index.html→生成 upsert 灌库SQL；`--max-age-hours 0` 强制刷新。刷新后按提示灌库+重新发布。

> 换机注意：发布应用会得到**新的** endpoint / publishableKey / sharecode，必须更新 `app_config.json` 和探活自动化的链接，否则学生拿到旧链接打不开。数据库是**每个应用独立**的，新应用要重新建表灌数据。
> **数据会变旧**：学生端是发布快照，学习通一直在上课、数据天天变。上线后要定期（或每次阶段课后）跑一次 `refresh_student_data.py` 并重新灌库/发布，否则学生练的还是旧题、旧学情。用 `fresh_check.py` 查是否已过期。

- **题库从哪来**：教师端 `view-work` 页的 `answerDiv` 自带“答案 / 难度 / 解析”，所以是真答案，不用 AI 编题。作业 4/6/7 共 120 道客观题；作业 2/3/5 全是简答，不参与自动判分。
- **焦点怎么定**：班级模块均分（低=全班弱）× 个人均分位置（低于中位越多越靠前）+ 上次作业模块；`plan.py` 只保留题库里有题的模块。逐生逐次分数接口未打通（stat2 试过 5 条路径全 404），所以精度到模块级，靠错题反写自我修正。
- **入库**：`students`（姓名 + 学号后 6 位，含 focus jsonb）、`attempts`、`asks`。`students` 不建 SELECT 策略，只给 `get_student(sid6,name)` 这个 `SECURITY DEFINER` 函数做精确匹配，避免前端一拉就是全班名单。
- **应用**：单文件 `index.html`。两样东西都必须内联，否则线上就是白屏/打不开：
  1. **SDK 内联**（把 `index.global.js` 全文贴进 `<script>`）。原先走 `cdn.jsdelivr.net`，校园网/移动网络常被拦，页面停在空白。
  2. **题库内联** —— 线上静态资源带 sharecode 保护，`fetch("bank.json")` 会 403。
- **发布后必须真浏览器验收**：`python scripts/pdf/verify_app.py <shareLink> <姓名> <学号后6位>`，跑通「登录 → 组卷 → 判分 → AI 答疑」。
  坑：本机系统代理会让 Chrome 报 `ERR_CONNECTION_CLOSED`，而 curl 仍返回 200 —— 脚本强制 `args=["--no-proxy-server"]`。**只用 curl 验证等于没验证。**
- **链接必须带 `?sharecode=`**：直接访问域名会拿到平台页「链接不完整」（403），那不是应用报错。发给学生用二维码（`segno`）。
- **AI 答疑**：`cloud.llm.chat.completions.create({stream:true})`，`messages[0]` 必须是 system；每人每天 15 次（localStorage 计数 + `asks` 落库）；回答带题库上下文，范围外让它说“问老师”。

已上线实例：见你自己的发布记录（应用 ID 与 sharecode 每次发布都是新的）。二维码：用 `segno` 生成（避免手抄长链接丢 sharecode）。

### 可用性：发布后不是"配好就完"

- 发布的应用跑在平台云沙箱里，**不依赖教师电脑开机**；主动下线/删除前链接一直有效。但平台偶发 502（实测出现过），所以不能假设 100% 不断。
- 课前探活自动化（每周课前运行，见本文件的自动化命名约定）：逻辑：200 + 特征文字→正常；502/超时→自动重发并复检；403「链接不完整」→只告警不重发。改了应用目录/分享码时**必须同步改对应自动化的 prompt**。
- 老师报"打不开"时的四症状定位：白屏=脚本被拦（换浏览器）；「链接不完整」=sharecode 丢了；502/504=平台抖动（重发即可）；「没找到姓名+学号」=名册里只有学生，老师本人登不进去。

## 定时提醒与双层心跳（可靠性核心）

课表存于 `scripts/timetable.json`（唯一真源，心跳与自动化都以它为准）。

### 第一层：WorkBuddy 自动化（app 开着时推送）

每节课一个「课前报告」自动化，到提醒时刻（默认提前 10 分钟）触发，prompt 写明：
运行 `python <run_report.py绝对路径> <课程> <班级>`，把报告转述给用户；`SESSION_EXPIRED` 则提示扫码。

**命名约定（心跳靠它匹配，必须遵守）**：`课前报告·周X... <课程>·<班级>`，名称里必须同时含「课前报告」「课程名」「班级名」「周X」——
心跳据此把课表的每个时段对应到数据库里的 `automations.id`，**不写死任何 UUID**（换机复现时 UUID 必然不同）。

### 第二层：系统级心跳（不依赖 app 是否打开）

`scripts/heartbeat.py` + `heartbeat_daemon.py`，由启动文件夹的 `教学心跳.vbs` 隐藏拉起 `pythonw` 常驻，每 5 分钟一轮：

| 动作 | 说明 |
|---|---|
| 自检自愈 | 读 `timetable.json` 算每节课"应触发的下次时间"，与 `workbuddy.db.automations.next_run_at` 比对，偏差 >3 小时（如被污染到 2027 年）→ 自动写回正确时间并清 `automation_runtime_state` 脏状态 |
| 环境检查 | `requests` 可用性 + `schedule.load_session()` **真实探测**会话是否有效 |
| 兜底出报告 | 此刻落在某节课窗口（上课前 75 分钟 ~ 课后 20 分钟）且该班今天未出过报告 → 调 `run_report.py`；成功后写 `heartbeat_state/sent_<课程>_<班级>_<日期>.flag`（当天幂等） |
| 邮件送达 | 报告/告警经 QQ 邮箱 SMTP 发到老师邮箱（凭据在 `heartbeat_config.json`，不入库不入日志） |
| 告警去重 | 同一条告警当天只发一封（`alert_<hash>_<日期>.flag`），避免 5 分钟一封轰炸 |

```bash
python "$SKILL/heartbeat.py" --dry          # 干跑：只看会修什么/发什么，不落库不发信
python "$SKILL/heartbeat.py" --check        # 只自检自愈
python "$SKILL/heartbeat.py" --selftest     # 发测试邮件验证 SMTP
python "$SKILL/setup_heartbeat.py" install  # 写启动项 + 立即启动守护（免管理员权限）
python "$SKILL/setup_heartbeat.py" status   # 守护是否在跑 / 启动项 / 配置
python "$SKILL/setup_heartbeat.py" uninstall# 卸载
```

- **为什么不用 Windows 计划任务**：`schtasks`/`Register-ScheduledTask` 需要管理员权限，普通进程会被拒；启动文件夹 + 隐藏 `pythonw` 守护不需要提权，且本机已有同类做法（`启动守护_8018.vbs`）。
- **配置**：`heartbeat_config.json`（模板 `heartbeat_config.example.json`）。`db_path` 默认 `~/.workbuddy/workbuddy.db`；`task_ids` 一般留空（自动按名称匹配，命名不规范才显式指定 `课程|班级|周几`）。
- **编码坑**：守护用子进程调 `run_report.py` 时，Windows 管道默认 GBK，报告里的 emoji 会 `UnicodeEncodeError`。已强制 `PYTHONIOENCODING=utf-8` + `PYTHONUTF8=1`；自己写 subprocess 调报告脚本时务必照做。
- 测试自动触发的方法：临时在 `heartbeat.py` 的课表（实际改 `timetable.json`）加一节课排在几分钟后 → 重启守护 → 看 `heartbeat.log` 是否自动出报告+发信 → 测完删除并清 `heartbeat_state` 标记与测试报告（`bootstrap.md` 附完整步骤）。

## 出题扩展（材料就绪后）

用户给单节课 PPT/教案时：用日日新中转按 PPT 重难点生成作业题（客观题为主，JSON 格式），交用户挑选后自行导入学习通。提示词模板见 `references/prompt-templates.md`。

## 常见问题

- **接口偶发 403/超时**：学习通接口分域（mooc1-1/mooc2-ans/stat2-ans/mobilelearn），脚本已处理域名路由，重试即可
- **本机代理干扰**：脚本已内置 `trust_env=False` 直连；若新增请求务必保持此设置
- **二维码扫码超时**：`--qr` 轮询5分钟，超时重跑
- **日日新不可用**：报告自动降级为规则统计，不影响产出
- **PDF 编译报错**：优先查 `out/<课程>/<班级>/detail.log` 的第一条 `!`。高频四因：漏 `\usepackage{booktabs}`；`\toprule` 后没空格就接中文；正文裸 `%` 被当注释吞掉后半段；`p` 列 tabular 里塞普通段落导致 `Misplaced \noalign`
- **matplotlib 报缺失**：换 `.../binaries/python/envs/default/Scripts/python.exe`（版本号那套 python 没有 matplotlib，只有 requests）；`doctor.py` 会直接告诉你该用哪个解释器
- **速览被撑到 3 页**：是内容溢出，压图表宽度（0.90 左右）与章节间距，不要靠删老师要看的内容；讲义页数 2–3 页属正常（逐字稿 ≥1200 字）
- **学生端白屏/打不开**：九成是 CDN 或 sharecode。SDK 与题库现已内联，若还白屏就让老师换 Chrome/微信浏览器；裸域名必得 403「链接不完整」，必须带 `?sharecode=`。
- **curl 200 但浏览器白屏**：本机系统代理让 Chrome 报 `ERR_CONNECTION_CLOSED`；真浏览器验收脚本已强制 `--no-proxy-server`。别只用 curl 判断线上可用。
- **学生端偶发 502**：平台沙箱抖动，重新发布即可；已设周四课前自动探活+重发（见「学生端个性化练习」节）。
- **找不到 xelatex**：`build.py` 会依次在 PATH、anaconda3/Scripts、texlive、MiKTeX 下找；都没有就提示安装（需 ctex 宏包）
- **定时报告没出/隔几天又不跑**：按顺序查 ① `heartbeat.py --dry` 看排期是否异常（自动修）② `doctor.py` 看会话与依赖 ③ `setup_heartbeat.py status` 看守护是否活着 ④ `heartbeat.log` 末尾看兜底窗口判定。根因多数是 `next_run_at` 被推到远期或守护进程没起来。
- **同名班数据串了**：检查是否绕过了 `build.py`，直接用 `class_dir(clazz)` 少了 `course=`。目录必须是 `out/<课程>/<班级>/`。

## 维护约定

- 需求/口径 → `references/requirements.md`（唯一真源，A–K 组，含变更记录与"已知未做"）
- 从零复现 → `references/bootstrap.md`
- 版式/配色/坑 → `references/report-spec.md`
- 出题提示词 → `references/prompt-templates.md`
- 每次改完：`doctor.py` 通过 → `build.py all <课程> <班级>` 跑一遍 + 逐页目视（G6）→ 改动同步回 requirements.md 与 SKILL.md。
