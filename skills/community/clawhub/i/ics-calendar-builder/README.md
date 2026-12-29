# ICS 日历生成器（ICS Calendar Builder）

把课表、公众号活动文章、校历截图或粘贴的课程清单，转成可直接导入手机/电脑日历的标准 ICS 文件。

> 开发者：**秋秋** ｜ 版本：v1.0.1 ｜ 许可：MIT

![icon](icon.png)

## 能做什么

- **微信公众号活动文章**：正文全是图片也能读，自动抓图并逐张识别时间、地点、议程
- **本地 Excel / CSV 课表**：自带脚本只读解析，完整保留行列与空区域信息
- **校历截图**：识别学期第 1 周周一，自动推算第 N 周、前八周、1-2 周等周次的准确日期
- **粘贴的课程行**：解析周次、教师、学分、容量等字段

## 怎么建模（不瞎编）

| 原始信息 | 生成方式 |
|---|---|
| 有明确年月日与钟点 | 定时事件，Asia/Shanghai 时区，提前 15 分钟提醒 |
| 只有周次 / 注明「机动安排时间」 | 对应周周一全天提醒，标注【本周待定】，写明以通知为准 |
| 标注「不可选 / 网上不选课」 | 周次参考事件，不加闹钟，避免误认成已选课程 |
| 校历关键节点（注册、开学、放假、典礼） | 全天事件，标注【校历】 |
| 议程型活动 | 1 个主事件 + 每个环节 1 个独立事件 |

## 输出质量

符合 RFC 5545：UTF-8 无 BOM、CRLF 换行、75 字节折行、标点转义、UID 唯一、全天事件 DTEND 正确。

## 可选：发邮件

按用户明确要求把 ICS 作为附件发送，发送前需用户确认收件人；发送后核验发送状态与附件字节数。

## 目录结构

```
ics-calendar-builder/
├── SKILL.md                 # 技能入口与工作流
├── references/workflow.md   # 详细流程、踩坑与公式
├── scripts/
│   ├── ics_builder.py       # RFC 5545 生成库 + JSON→ICS CLI
│   ├── read_schedule.py     # 课表只读解析（xlsx/xls/csv）
│   └── wechat_images.py     # 公众号正文图片抓取
├── icon.png
└── icon.svg
```

## 安装

**Claude Code / 支持 Agent Skills 的客户端**（作为本地技能放入 skills 目录）：

```bash
# 方式一：克隆后把目录放入 skills 目录
git clone https://github.com/xqlcom-max/ics-calendar-builder.git
```

**skills.sh 生态**：

```bash
npx skills add xqlcom-max/ics-calendar-builder
```

**ClawHub**：

```bash
clawhub install ics-calendar-builder
```

## 依赖

- Python 3.9+
- `openpyxl`（xlsx 系列）、`xlrd`（xls 系列）、`Pillow`（长图识别）

## 许可

MIT
