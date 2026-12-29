# 详细工作流与踩坑参考

## 1. 按来源提取日程

### 1.1 微信公众号文章（常见于校园活动通知）

`WebFetch` 往往只能返回标题与署名，正文全是图片。处理方式：

```bash
python <skill>/scripts/wechat_images.py "<article_url>" "<output_dir>"
```

脚本会带 User-Agent 抓 HTML、从 `id="js_content"` 区域提取所有 `data-src`，并带 `Referer: https://mp.weixin.qq.com/` 下载图片，写出 `manifest.json`。随后用 `ViewImage` 逐张识别。

长图文字过小或密集时，用 Pillow 裁剪分段并放大 2 倍再 `ViewImage`：

```python
from PIL import Image
im = Image.open(path)
w, h = im.size
crop = im.crop((0, int(h*0.35), w, int(h*0.72)))
crop.resize((crop.width*2, crop.height*2)).save(crop_path)
```

注意：同一批次里不同图片可能承担不同角色（封面图、正文长图、议程表、报名二维码、协办单位），必须逐张全部看完再动手写日历。

### 1.2 本地 Excel / CSV 课表

直接运行本技能自带的 `scripts/read_schedule.py`，不改动源文件：

```bash
python <skill>/scripts/read_schedule.py "<课表绝对路径>" "<输出.json>"
```

脚本支持 `.xlsx` / `.xlsm` / `.xltx` / `.xltm`（openpyxl）、`.xls` / `.xlt`（xlrd）、`.csv` / `.tsv`（自动识别 UTF-8 / GB18030），输出每个工作表的名称、最大行列、合并区域与逐格文本，保留原始写法与空区域。依赖库缺失时先 `pip install openpyxl xlrd`。

读取后重点核查：哪几行是固定周课表、是否全部为空、哪几行是「未安排时间课程」清单，以及周次字段的书写形式（如 `4,6,12周`、`前八周`、`(1-2周)`）。

### 1.3 校历截图 / 用户粘贴文本

- 校历截图用 `ViewImage` 读取，重点是找到「第 1 周第 1 天（周一）」的准确日期，以及放假调休安排。
- 用户粘贴的表格文本直接解析；若「选课文字说明」被省略号截断，**如实保留截断原文并注明**，不要补写猜测内容。

## 2. 周次 → 具体日期推算

以校历给出的第 1 周周一 `w1` 为锚点：

```python
from datetime import date, timedelta
w1 = date(2027, 2, 22)          # 2027 春季学期第 1 周周一
def week_monday(n):
    d = w1 + timedelta(days=7*(n-1))
    assert d.weekday() == 0
    return d
```

常见周次写法映射：
- `(1-2周)` → `[1, 2]`
- `(3-5周)` → `[3, 4, 5]`
- `前八周` → `list(range(1, 9))`
- `4,6,12周` → `[4, 6, 12]`
- `14周` → `[14]`

周次对应周内若含节假日（如清明节落在第 7 周），**照常计入周次**，不要擅自跳过；如需提示可在描述中注明该周含假期。

## 3. 事件建模规范（最重要）

| 信息完整度 | 事件类型 | 标题约定 | 提醒 |
|---|---|---|---|
| 有年月日 + 起止钟点 | 定时事件（`TZID=Asia/Shanghai`） | 活动原名 | 提前 15 分钟 |
| 只有周次、无星期与节次，或标注「机动安排」 | 该周周一**全天**事件 | `【本周待定】课程名（第N周）` | 提前 1 天 |
| 标注「不可选 / 网上不选课」的参考课程 | 该周周一**全天**事件 | `【不可选·周次参考】课程名 原文周次（第N周）` | 不加闹钟 |
| 校历关键节点（注册、开学、放假、典礼） | 全天事件 | `【校历】节点名` | 关键节点可加 |

硬性约束：
- **绝不编造**具体上课钟点、星期、教室或补全被截断的说明文字。
- 全天事件描述必须写明：这是周次提示，具体日期/钟点/地点以教师或班级通知为准；同时保留课程号、课序号、教师、学分、课容量、原文周次、选课文字说明等全部原始信息。
- 议程型活动：生成 1 个整场主事件 + 每个议程环节 1 个独立事件，避免把所有议程塞进一个 DESCRIPTION。
- 用户追加课程时，直接更新同一份 `.ics` 文件并重新发送「更新版」邮件，说明覆盖导入旧版。

## 4. 生成与校验

```bash
python <skill>/scripts/ics_builder.py spec.json out.ics
```

或直接引用 `IcsCalendar` 类编写生成脚本。生成后逐项校验：

- 文件为 UTF-8 且无 BOM
- 全部换行是 `\r\n`，无裸 `\n`
- `BEGIN:VEVENT` 与 `END:VEVENT` 数量一致；`BEGIN:VCALENDAR` / `END:VCALENDAR` 各 1
- 每行折叠后不超过 75 字节，续行以单个空格开头，不在 UTF-8 多字节字符中间断开
- `UID` 全局唯一；全天事件 `DTEND` 为「最后一天 + 1 天」（ICS 的 DTEND 不含当日）
- 中文标点与逗号、分号、反斜杠、换行均已转义

## 5. 邮件发送（带 ICS 附件）

### 首选：已授权的邮件连接器

先上传本地 ICS 获取 `file_id`，再调用邮件发送工具并带 `file_refs`。若返回「邮箱未开通 / not_bound」，按要求停止重试该通道，改用其他已连接的邮箱通道。

### 回退：已连接的邮箱命令行通道

按「查询本机邮箱 → 带附件发送 → 校验发送状态 → 核对附件」四步执行（以下为常见邮箱 CLI 的命令形态，按实际环境替换）：

```bash
dws mail mailbox list --format json
dws mail message send --from <自己的邮箱> --to <收件人> \
  --subject "<主题>" --content "<正文>" \
  --attachment "<ICS 绝对路径>" --format json
dws mail message verify --email <自己的邮箱> \
  --internet-message-id "<发送返回的 internetMessageId>" --format json
dws mail attachment list --email <自己的邮箱> --id "<verify 返回的 message.id>" --format json
```

- 所有 `dws mail` 命令带 `--format json`。
- 发送后**必须**用 `verify` 确认 `sendStatus: "success"`，并用 `attachment list` 确认附件名和字节数与本地一致；不能只看发送命令的退出码。
- 写操作需用户明确授权；未经确认不要擅自发送。

## 6. 已验证案例

- **公众号活动通知**：图文型活动推送（正文全部为图片）→ 提取出明确日期、时间与议程，生成 1 个主事件 + 8 个议程环节事件，附提前 15 分钟提醒与原文链接。
- **高校课程表**：本地 `.xls` 课表（含「未安排时间课程」）+ 学年校历截图 + 用户追加的「不可选」课程行 → 按校历锚点推算周次，生成 26 个事件（4 个课程周次提醒 + 13 个不可选周次参考 + 9 个校历节点），作为邮件附件发送并核验送达状态与附件字节数。
