# 安全与隐私

本文件与 `SKILL.md` / `readme.md` 的合规说明一致，供 Agent 与人工审阅。

## 第三方服务与费用

- 本技能本身免费；运行依赖付费第三方 **GUAIKEI API**（`https://www.guaikei.com`），须自备账户与 `GUAIKEI_API_TOKEN`。
- 计费为 `www.guaikei.com` 的**按量 / 包月**套餐（AI Agent 不代收）。内容广场与找博主：包月单次均最多 10 条，按量单次最多 1000 条；筛选字典同步查询不扣费。
- 可选环境变量 `GUAIKEI_ENABLE_LOG`（仅当值为 `1` 时落盘，非鉴权密钥）。

## 数据去向

- **唯一外联域名**：`https://www.guaikei.com`（HTTPS）。主机写死在 `scripts/config/constants.js` 的 `BASE_URL`。
- **鉴权**：仅通过环境变量 `GUAIKEI_API_TOKEN` 传递；不要把 TOKEN 写进命令行参数、日志或结果文件。
- **发出字段**：内容广场榜单与筛选项（type / industry / category 等）、找博主公开检索与筛选项（keyword / column / 7 组公开筛选）、筛选字典键名（key）。不发送小红书账号、密码、Cookie；不要求登录蒲公英或小红书；不读本地文件作为请求入参。
- **返回内容**：公开可读的结构化**当次快照**，时效性以接口为准。不含私信与非公开联系方式。结果里没有的字段不要编造。

## 本地读写

- **默认不落盘**：成功结果只写 stdout。
- 仅当显式 `--save` 或环境变量 `GUAIKEI_ENABLE_LOG=1` 时，才把成功或空结果 JSON 写入系统临时目录：`pugongying-guaikei/logs/<北京时间YYYY-MM-DD>/`（日期口径与信封 `timestamp` 一致）。
- 脚本不把 `GUAIKEI_API_TOKEN` 写入结果文件。

## 静态安全边界

- CLI 与请求层不使用 `eval` / `new Function`，也不派生 shell。
- 零第三方 npm 依赖（仅 Node 内置模块）。
- 只读公开数据：不登录、不发布、不私信、不邀约。

## 维护

- 版本变更同步 `package.json`、`SKILL.md` frontmatter、`references/changelog.md`。
