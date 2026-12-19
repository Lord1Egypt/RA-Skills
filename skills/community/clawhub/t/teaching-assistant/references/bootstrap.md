# 从零复现手册（换机 / 重建环境照此执行）

> 目标：拿到 `teaching-assistant` 技能目录后，在一台**新机器**上按顺序执行，
> 就能得到与本机一致的：文本课前报告 → 两版 PDF（含讲义）→ 学生端练习应用 → 定时自动报告 + 心跳自愈 + 邮件送达。
> 全程约 1–2 小时（不含等扫码与 LaTeX 安装）。完成后用第 8 节验收清单逐条打勾。

环境变量约定（下文所有命令都假设已设）：

```bash
SKILL="<技能目录>/scripts"        # 本机: C:/Users/Administrator/.workbuddy/skills/teaching-assistant/scripts
PY="<装了 requests 的 python>"    # 本机: .../binaries/python/versions/3.13.12/python.exe
PYPDF="<装了 matplotlib 的 python>" # 本机: .../binaries/python/envs/default/Scripts/python.exe
```

---

## 0. 前置条件

| 项 | 要求 | 说明 / 自检 |
|---|---|---|
| 操作系统 | Windows 10/11 | 心跳守护用「启动文件夹 + 隐藏 pythonw」，macOS/Linux 见 `setup_heartbeat.py` 打印的 crontab 行 |
| Python | 3.9+ | `$PY -V`；WorkBuddy 自带解释器即可 |
| Python 包 | `requests`（必需）、`matplotlib`+`numpy`（PDF 图表）、`playwright`（学生端验收）、`segno`（二维码）、`pycryptodome`（仅密码登录） | `doctor.py` 会逐项检查并指出该用哪个解释器 |
| LaTeX | TeX Live 或 MiKTeX，含 `ctex` 宏包与 `xelatex` | `where xelatex`（本机在 `G:/anaconda3/Scripts`） |
| 中文字体 | Windows 自带 `msyh.ttc` 即可 | `common.FONT_CANDIDATES` |
| 学习通账号 | 教师账号 + 手机学习通 App（扫码） | 会话有效期数周，过期重扫 |
| QQ 邮箱 | 开启 POP3/SMTP，拿到 **16 位授权码**（不是登录密码） | 设置→账户→POP3/SMTP 服务 |
| WorkBuddy 桌面端 | 建自动化、发布学生端云应用、接收对话推送 | 心跳本身不依赖它 |
| AI 中转（可选） | `http://127.0.0.1:8018`，模型 `sensenova-6.8-flash` 等 | 不可用时报告降级为规则统计，不阻断 |

> **两个解释器的坑**：版本号目录下的 python 通常只有 requests（心跳/文本报告用它）；
> `envs/default` 才有 matplotlib（PDF 用它）。`doctor.py` 会明确输出"请改用 xxx 解释器"。

---

## 1. 放置技能

技能目录必须在：`~/.workbuddy/skills/teaching-assistant/`（用户级技能位置）。

```
teaching-assistant/
├── SKILL.md                     # 使用说明 + 红线
├── references/
│   ├── requirements.md          # 需求清单 A–K（唯一真源）
│   ├── bootstrap.md             # 本文件
│   ├── report-spec.md           # 版式/口径/配色规格
│   └── prompt-templates.md      # 出题提示词
└── scripts/
    ├── tools.py                 # 统一 CLI（status/courses/classes/report/pdf/timetable…）
    ├── run_report.py            # 文本报告入口（自动化调它）
    ├── chaoxing.py / report.py / schedule.py
    ├── session.json             # 学习通登录态（首次需扫码生成，不要手工伪造）
    ├── timetable.json           # 课表（唯一真源）
    ├── doctor.py                # 环境自检
    ├── heartbeat.py             # 心跳主逻辑（自检自愈/兜底/发信）
    ├── heartbeat_daemon.py      # 常驻循环
    ├── heartbeat_config.example.json  # 发信配置模板（复制为 heartbeat_config.json）
    ├── setup_heartbeat.py       # 安装/启停守护
    └── pdf/
        ├── build.py             # 分步流水线 data→questions→knowledge→tutorial→charts→tex→compile
        ├── export.py questions.py knowledge.py tutorial.py charts.py tex.py
        ├── bank.py plan.py verify_app.py
        └── out/<课程>/<班级>/   # 全部产物（按课程分目录，防同名班覆盖）
```

---

## 2. 环境自检

```bash
$PY "$SKILL/doctor.py" --offline   # 先离线查依赖/工具/课表
```

按 `[FAIL]` 逐项补齐（缺 matplotlib 时按提示换 `$PYPDF`）。此阶段 `session.json` 不存在 → 会话那项会 FAIL，属正常，下一步解决。

---

## 3. 学习通扫码登录

```bash
$PY "$SKILL/run_report.py" --qr     # 弹出二维码图片，用学习通 App 扫码
$PY "$SKILL/tools.py" courses       # 应列出「人工智能通识」「计算机网络基础」
$PY "$SKILL/tools.py" classes 计算机网络   # 应列出 4 个班（人工智能2601/2602、大数据2601/2602）
```

会话缓存写入 `scripts/session.json`。**不要**把该文件或 cookie 内容透露给任何人。
若 `tools.py` 输出 `SESSION_EXPIRED`，回到 `run_report.py --qr`。

---

## 4. 配课表（唯一真源）

```bash
$PY "$SKILL/tools.py" timetable --list
# 逐个时段添加：weekday 1-7、上课时间、课程名（与学习通完全一致）、班级名（与学习通 clazz 一致）、提前分钟
$PY "$SKILL/tools.py" timetable --add 1 08:00 计算机网络 人工智能2601 10
$PY "$SKILL/tools.py" timetable --add 4 18:30 计算机网络 大数据2602 10
```

本学期 8 个时段 / 6 个班（注意：计网 AI2601、AI2602 各一周两次课；大数据两班各一次）：

| 周 | 时间 | 课程 | 班级 |
|---|---|---|---|
| 一 | 08:00 | 计算机网络 | 人工智能2601 |
| 一 | 10:00 | 计算机网络 | 人工智能2602 |
| 二 | 16:20 | 人工智能通识 | 人工智能2601 |
| 三 | 08:00 | 计算机网络 | 人工智能2602 |
| 三 | 10:00 | 计算机网络 | 人工智能2601 |
| 四 | 08:00 | 人工智能通识 | 人工智能2602 |
| 四 | 16:20 | 计算机网络 | 大数据2601 |
| 四 | 18:30 | 计算机网络 | 大数据2602 |

> 两门课都有「人工智能2601/2602」——课程名必须填对，否则数据串课。
> 「计算机网络」人工智能专业与大数据专业是**两本不同教材**：作业次数（17 vs 9）、签到次数（18 vs 9）都不同，属正常，不要互相补齐。

---

## 5. 产出报告

### 5.1 文本课前报告（先跑通这条，自动化靠它）

```bash
$PY "$SKILL/tools.py" report 人工智能通识 人工智能2602
# 输出：漏交名单 / 薄弱知识点（AI 不可用则规则版）/ 上次签到与未签名单；保存到 scripts/reports/
```

### 5.2 两版 PDF（简洁版 + 详细版 + 逐字讲义）

用 `$PYPDF`（有 matplotlib）：

```bash
$PYPDF "$SKILL/pdf/build.py" data      计算机网络 人工智能2602 --logo 校徽.jpg
$PYPDF "$SKILL/pdf/build.py" questions 计算机网络 人工智能2602
# ← 关键人工步骤：读 out/计算机网络/人工智能2602/questions.json 的真题题干，
#    写 out/计算机网络/人工智能2602/modules.json（模板见 SKILL.md「关键一步」）
$PYPDF "$SKILL/pdf/build.py" knowledge 计算机网络 人工智能2602
$PYPDF "$SKILL/pdf/build.py" tutorial  计算机网络 人工智能2602
$PYPDF "$SKILL/pdf/build.py" charts    计算机网络 人工智能2602
$PYPDF "$SKILL/pdf/build.py" tex       计算机网络 人工智能2602
$PYPDF "$SKILL/pdf/build.py" compile   计算机网络 人工智能2602
# 或熟练后一键：build.py all <课程> <班级> --logo 校徽.jpg
```

产出在 `$SKILL/pdf/out/<课程>/<班级>/`：`brief.pdf`（2 页速览 + 讲义页）、`detail.pdf`（4–6 页）、
`tutorial.json`、`modules.json`、`charts/`。**逐页目视验收**（转 png 看页数/孤行/裁切/留白，见 requirements G6）。
改了 `modules.json` → `tutorial --force` 再 `tex`、`compile`。

### 5.3 学生端个性化练习（可选，需 WorkBuddy 云服务）

全部物料在 `$SKILL/student_app/`，不依赖项目里的实体文件。按序照做：

1. **抓题库 + 算档案**：
   - `$PYPDF "$SKILL/pdf/bank.py" <课程> <班级>` —— 教师端真题库（答案/难度/解析）。
   - `$PYPDF "$SKILL/pdf/plan.py" <课程> <班级> --app <应用目录>` —— 生成 `plan_students.json`（学生档案）与 `<应用目录>/bank.json`（前端题库）。
2. **合成前端单文件**：
   - `cp "$SKILL/student_app/app_config.example.json" "$SKILL/student_app/app_config.json"`，填入发布应用后的 endpoint / publishableKey。
   - `python "$SKILL/student_app/make_app.py" <应用目录>/bank.json "$SKILL/student_app/app_config.json" <应用目录>` —— 产出 `<应用目录>/index.html`（SDK 已内联、题库已内联，线上才不白屏/不 403）。可先跑 `make_app.py --verify` 自检模板。
3. **建云数据库**（用 `cloud-service` 的 `workbuddy_cloudservice_db_exec_sql`，逐条 SQL 执行）：
   - 打开 `$SKILL/student_app/cloud_schema.sql`，按注释顺序执行：`students`（开 RLS、不建 SELECT 策略）+ `get_student()` 函数 + `attempts` / `asks`（含 read/write 策略）。一次一条语句。
   - 灌档案：`python "$SKILL/student_app/seed_students.py" <out路径>/plan_students.json --out seed.sql`，把生成的 INSERT 逐条用 `mode=write` 执行。
   - 验收：`list_tables` 三表 RLS 均开、`list_rls` 中 students 无策略（关键，防拖库）。
4. **发布应用**：用 `cloud-service` / `发布为应用` 把 `<应用目录>` 发布为静态应用（入口 `index.html`）；记下新的 endpoint / publishableKey / sharecode，回到第 2 步确认配置一致。
5. **真浏览器验收**：`$PYPDF "$SKILL/pdf/verify_app.py" <shareLink> <姓名> <学号后6位>` —— 跑通登录→组卷→判分→AI答疑，pageerror=0。别只用 curl。
6. **发学生 + 探活**：`segno` 生成二维码（带 `?sharecode=`）；建「学生端探活」自动化（每周课前，见 SKILL.md），链接填本次新 sharecode。
> 每次发布都会得到全新的应用 ID / endpoint / key / sharecode（本包不携带任何已上线实例信息）。换机/换班要重新建库灌数据。

### 5.4 数据保鲜（每次上课前现抓，防止"数据旧"）

课一直在上，学习通数据天天变。三链路保鲜分工见 SKILL.md「数据新鲜度铁律」：

- **文本报告**：自动化每次调 `run_report.py` 就现抓，报告头部有"数据抓取时间"可核对——无需额外操作。
- **两版 PDF**：课前重出 PDF 时**必须重跑 `$PYPDF "$SKILL/pdf/build.py" data <课程> <班级>`（或 `all`）现抓 fulldata**，别只跑 `tex`/`compile` 用旧快照。
- **学生端**：发布后是静态快照，定期刷新：
  `python "$SKILL/student_app/refresh_student_data.py" <课程> <班级> <应用目录>` —— 现抓题库+学情→重建 index.html→生成 seed.sql；再按提示灌库（upsert）+重新发布。
- **查是否旧**：`python "$SKILL/scripts/fresh_check.py" --out <workspace>`，超 24h 的产物列 STALE 并给出刷新命令。长时间未用/换机后先跑。

---

## 6. WorkBuddy 自动化（第一层）

在 WorkBuddy 里为**每个时段**建一个定时任务（recurring）：

- **触发时刻** = 上课时间 − `remind_before`（默认 10 分钟）→ 转成 5 段 rrule，例如周一 08:00 课、提前 10 分钟：
  `FREQ=WEEKLY;BYDAY=MO;BYHOUR=7;BYMINUTE=50`
- **名称必须**：`课前报告·<周X><节次> <课程>·<班级>`，例：`课前报告·周一1-2节 计算机网络·人工智能2601`
  （心跳按名称里的「课前报告 + 课程 + 班级 + 周X」匹配任务，**命名不规范会导致自检匹配不上**）
- **prompt 模板**：
  > 运行 `python "<SKILL>/run_report.py" <课程> <班级>`，把输出的报告内容完整转述给我（漏交名单、薄弱知识点、签到未到）。如果输出包含 SESSION_EXPIRED，提示我运行 `python "<SKILL>/run_report.py" --qr` 扫码。
- 另建一个应用层自检自动化（可选）：每 2 小时跑 `python "<SKILL>/heartbeat.py" --check`，只转述自检结果，不出报告不发信。

建完用 `$PY "$SKILL/heartbeat.py" --dry` 核对：应输出"当前不在任何课的兜底窗口内"且**没有任何 FIX**，说明 8 个时段都匹配上了。

---

## 7. 第二层心跳（系统级守护）与端到端演练

### 7.1 配置与安装

```bash
cp "$SKILL/heartbeat_config.example.json" "$SKILL/heartbeat_config.json"
# 编辑：smtp_user / smtp_password（QQ授权码）/ mail_to；db_path 留空=默认 ~/.workbuddy/workbuddy.db
$PY "$SKILL/heartbeat.py" --selftest          # 应收到「发信配置测试」邮件
$PY "$SKILL/heartbeat.py" --dry               # 应无 FIX、无告警
$PY "$SKILL/setup_heartbeat.py" install       # 写启动项 教学心跳.vbs + 立即启动守护
$PY "$SKILL/setup_heartbeat.py" status        # 运行中 pid / 最近日志 / 启动项已安装
```

原理：`%APPDATA%\...\Startup\教学心跳.vbs` 登录时用 `pythonw.exe` 隐藏拉起 `heartbeat_daemon.py`，
每 5 分钟调一次 `heartbeat.main()`。**不需要管理员权限**（`schtasks` 会被拒）。

### 7.2 演练：临时加一节"马上要上"的课

1. 备份 `timetable.json`，用 `tools.py timetable --add <今天周几> <几分钟后的HH:MM> 人工智能通识 人工智能2601 10` 加一条；
2. `setup_heartbeat.py stop` 再 `start`（或等下一轮 5 分钟），然后看日志：
   ```bash
   tail -20 "$SKILL/heartbeat.log"      # 应出现：兜底出报告 → 报告生成成功 → 邮件已发送
   tail -5  "$SKILL/heartbeat_daemon.log"
   ```
3. 预期收到一封 `【课前学情报告】人工智能通识 人工智能2601 MM-DD` 邮件；`heartbeat_state/` 生成 `sent_*.flag`；
4. **清理**：删掉这条临时课表 → 删对应测试报告（`scripts/reports/` 里该班该时刻生成的 md）与 `sent_*.flag` → 重启守护；
5. 再跑 `--dry` 确认无 FIX、无告警。

### 7.3 自愈演练（可选）

```bash
$PY "$SKILL/heartbeat.py" --check        # 正常应无输出 FIX
# 想验证自愈：备份 db 后，把某条 automations.next_run_at 改成 2027 年，再跑 --check，应自动修回下一个上课时刻
```

---

## 8. 验收清单（全部打勾才算复现成功）

- [ ] `doctor.py` 无 FAIL（WARN 可接受，按提示处理）
- [ ] `tools.py courses / classes` 正常列出 2 门课与 6 个班
- [ ] `tools.py report <课程> <班级>` 生成文本报告，数字与学习通页面一致
- [ ] `pdf/build.py all <课程> <班级>` 产出 brief.pdf（速览 2 页 + 讲义）+ detail.pdf（4–6 页），逐页目视无溢出/孤行
- [ ] 两门课的「人工智能2601」输出在 `out/人工智能通识/...` 与 `out/计算机网络/...` 各自独立、互不覆盖
- [ ] 学生端（若做）：`verify_app.py` 四项全过，手机扫码带 sharecode 可打开
- [ ] 数据新鲜度：文本报告头部"数据抓取时间"是当下；`fresh_check.py` 无 STALE（或已按提示刷新），PDF fulldata 与学生端 bank 都是近期现抓
- [ ] 自动化：每个时段都有「课前报告·… <课程>·<班级>」任务；`heartbeat --dry` 零 FIX
- [ ] 心跳：`setup_heartbeat.py status` 显示运行中；`--selftest` 邮件可达；7.2 演练全链路通过且已清理测试痕迹
- [ ] 需求清单 `requirements.md` 的 A–K 与本机实现一致，改动已记入变更记录

---

## 9. 常见故障速查

| 现象 | 原因 | 处理 |
|---|---|---|
| `doctor.py` 报 matplotlib 缺失 | 用了版本号 python | 换 `$PYPDF`（`envs/default`）跑 pdf，或 `pip install matplotlib numpy` |
| `SESSION_EXPIRED` | 会话过期 | `run_report.py --qr` 重新扫码 |
| 心跳日志 `报告生成可能失败` | 子进程编码 / 会话失效 | 确认 `PYTHONIOENCODING=utf-8` 已设（脚本已内置）；查 `reports/` 是否落盘；查会话 |
| 自动化到点没跑 / 隔几天失灵 | `next_run_at` 被推到远期（如 2027）或守护没起来 | `heartbeat.py --dry`（看 FIX）→ `setup_heartbeat.py status` → 看 `heartbeat.log` |
| 邮件没收到 | 授权码错 / 未开 SMTP / 进垃圾箱 | `heartbeat.py --selftest` 看报错；确认用的是 16 位授权码 |
| 同名班数据串了 | 有代码绕过 `course=` | 检查所有 `class_dir(` 调用都带 `course=` |
| 学生端白屏/403 | SDK/题库未内联；缺 sharecode | 见 SKILL.md「学生端」节 |
| PDF 编译报错 | 缺 booktabs / 裸 `%` / 表格段落 | 看 `detail.log` 第一条 `!` |

---

## 10. 日常维护

- 换课表/加课：只改 `timetable.json`（或 `tools.py timetable`），并同步建/改对应的「课前报告」自动化；心跳自动跟随，不用改代码。
- 改口径/版式：先改 `references/requirements.md`，再改代码；改完跑 `build.py all` + 目视。
- 换邮箱/授权码：只改 `heartbeat_config.json`，`--selftest` 验证。
- 备份：`timetable.json`、`session.json`（不外传）、`pdf/out/*/modules.json`（人工知识映射，丢了要重写）、`heartbeat_config.json`（含凭据，勿入库）。
