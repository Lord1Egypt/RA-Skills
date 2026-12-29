# 真实案例：ICS 日历生成器 v1.0.1 多平台发布

## 时间线与结果

| 日期 | 平台 | 结果 |
|---|---|---|
| 2026-12-27 | WorkBuddy 技能广场 | ✅ 通过审核并发布，补齐开发者信息（昵称「秋秋」） |
| 2026-12-27 | GitHub | ✅ `https://github.com/xqlcom-max/ics-calendar-builder`（公开、master、6 topics） |
| 2026-12-27 | ClawHub | ✅ `https://clawhub.ai/xqlcom-max/ics-calendar-builder`（扫描 CLEAN，可搜可装） |
| 2026-12-28 | skills.sh | ✅ `https://skills.sh/xqlcom-max/ics-calendar-builder` 页面已收录（1 agent skill）；Algolia 搜索索引随后同步 |
| 2026-12-28 | 火山方舟 | ⏸️ 凭证有效但 Managed Agents 需付费开通，用户决定暂缓 |
| 2026-12-28 | 百度千帆 | ✅ 完成（LF 规范化包 `ics-calendar-builder-v1.0.1-lf.zip`） |

## 关键决策与踩坑

1. **自包含整改**：首次文件质量检测被判「内置文件缺失」三项（`workbuddy-office-routing`、`workbuddy-sheetagent`、`sheet-agent 子代理`）。解法是新增自带 `read_schedule.py` 替代表格通道委派，改写 SKILL.md / workflow.md 去除全部外部引用，版本升到 1.0.1，5 文件零外部依赖后过审。
2. **frontmatter 补齐**：平台不接受只有 `name`/`description` 的最小模板，需 `version`、`display_name`、`display_name_en`、`description_zh`、`description_en`、分类 `category` 与 5 项 `service_categories`。
3. **分类判断**：主分类「办公效率」（Productivity），服务类别 5 项：办公效率、日程管理、图文信息提取、邮件与通知、教育学习。理由：跨活动通知、课表、校历、邮件附件，不宜窄化到「学习教育」。
4. **编码换行**：百度千帆报「SKILL.md 须使用不带 BOM 的 UTF-8 编码，frontmatter 须使用 LF 换行」。原包 88 处 CRLF；修复后 6023B → 5935B，恰好删 88 个 `\r`，逐行 diff 为空，版本不变仍 1.0.1，仅文件名加 `-lf` 后缀区分。
5. **凭证纪律**：先后两次发送火山 Key，第一次是 Key 名称（401），第二次是 `ark-` 值本体（鉴权通过但服务未开通）。Key 始终只读环境变量、不落盘。
6. **npm 源**：本机 npm 官方源不通，切换到 `https://registry.npmmirror.com/` 后 ClawHub CLI 与 `npx skills` 才正常。
7. **署名与视觉**：GitHub 提交、LICENSE、开发者昵称统一「秋秋」，封面 `icon.png/svg` 与头像 `developer-avatar.png` 同一套靛蓝渐变视觉体系。

## 复用建议

- 后续新技能直接跑 `scripts/skill_audit.py` → `scripts/pack_norm.py` → 按 `references/platforms.md` 分流
- 每次发布前用 `scripts/publish_state.py` 维护状态 JSON/MD，避免渠道进度散落
- 免费渠道（WorkBuddy 广场 / GitHub / ClawHub / skills.sh / 百度千帆）已覆盖国内外主要入口；付费渠道按需决定
