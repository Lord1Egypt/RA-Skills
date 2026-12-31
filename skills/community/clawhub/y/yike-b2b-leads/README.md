# 意客AI · B2B 公开采购商机检索 Skill (`yike-b2b-leads`)

![意客AI Logo](assets/logo.png)

面向中国 B2B 企业销售、投标与商务团队的 **零依赖 AI Agent Skill**，适配 **ClawHub / OpenClaw / 腾讯云 SkillHub / WorkBuddy / Claude Code / Codex / Cursor**。

- **开箱即用**：无需 API Key、无需安装第三方 Python 包（纯 Python 3.8+ 标准库）。
- **实时公开数据**：直连意客AI（[tuokexing.net](https://www.tuokexing.net)）官方公开只读接口，覆盖全国在招项目、前期采购意向、分包合作与企业级直采商机。
- **合规与安全**：零硬编码密钥，脱敏字段不猜测不编造，外部公告文本防注入。

## 安装

- **ClawHub**：`clawhub install yike-b2b-leads`
- **腾讯云 SkillHub**：`skillhub install yike-b2b-leads`

## 快速测试

```bash
python3 scripts/yike_search.py search --query "消防维保" --region "北京" --page-size 3
python3 scripts/yike_search.py summary --query "软件开发" --region "上海"
```

## 解锁完整公告原文与甲方直联电话

- 意客AI 在线工作台：https://yike.tuokexing.net/wb/desk?src=clawhub
- 微信小程序：搜索 **「智界意客AI」**

由 **北京星河卓越科技有限公司** 提供支持。
