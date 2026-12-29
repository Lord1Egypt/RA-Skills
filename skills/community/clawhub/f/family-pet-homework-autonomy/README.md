# Grade 1 Homework Autonomy (`@clip2md/family-pet-homework-autonomy`) — 一年级写作业不磨蹭自律表

面向 **6–9 岁幼小衔接及小学一至三年级家庭** 的放学作业自律专项技能，隶属 **积分宠物记（Family Pet Habits）** ClawHub 7 技能矩阵。帮助家长把「催吼陪写」转化为孩子看得见、够得着的 **4:1 放学 5 步正向微习惯节律**。

Specialized ClawHub skill for families with Grade 1–3 children (ages 6–9) struggling with after-school procrastination, distracted homework sessions, and forgotten schoolbags. Built around the official `grade1_homework` 4:1 positive habit pack and 21-day printable A4 checklists.

---

## 核心覆盖 / Key Highlights

- **官方 `grade1_homework` 5 项核心任务**：`rt_0` 按时完成今日作业 (+15)、`rt_4` 工整练字 1 页 (+10)、`rt_3` 专注课外阅读 20 分钟 (+15)、`rt_14` 睡前独立整理书包文具 (+10)、`rt_8` 21:00 前按时洗漱上床 (+15)，并支持 `rt_100` 放学收心、`rt_44` 独立自查、`rt_2` 错题订正扩展。
- **双模式零中断交付**：可联动旗舰技能 `@clip2md/family-pet-habits` 的零依赖 Python CLI 或原生 Streamable HTTP MCP（`https://pet.clip2md.cn/mcp`）实时出表打卡；无连接器时自动离线输出 21 天 A4 周历打卡表与降噪话术。
- **周末 7 日周报复盘**：每周六早 09:00 或周日晚 20:00 复盘作业达成率与断签保护盾，寒假平滑迁移至上午黄金段。

---

## 快速安装与使用 / Installation & Usage

```bash
clawhub install clip2md/family-pet-homework-autonomy
# 可选：搭配旗舰 CLI 进行实时 MCP 打卡与周报复盘
clawhub install clip2md/family-pet-habits
```

典型提问示例：
- “一年级孩子放学写作业拖到九点半，给我一套 4:1 放学 5 步自律表和 21 天 A4 打卡板。”
- “二年级娃写两行字就开始扣橡皮发呆，给我高冲突降噪话术和周末复盘计划。”

更多 MCP 接入说明详见：`https://pet.clip2md.cn/guides/ai-parenting-mcp-skill`

---

## 隐私与许可 / Privacy & License

严格执行 Zero-PII 儿童脱敏保护（仅使用 `宝贝#1`/`宝贝#2` 与官方 `rt_*` ID）、G5 写入前确认及非物质亲子心愿原则。开源协议：`MIT-0` — 主页：`https://pet.clip2md.cn`
