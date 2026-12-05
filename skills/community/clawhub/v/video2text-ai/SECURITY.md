# 安全与隐私

本文件与 `SKILL.md` / `README.md` 的合规说明一致，供 Agent 与人工审阅。

## 数据去向

- **任务接口唯一外联域名**：`https://www.guaikei.com`（HTTPS）。主机写死在 `scripts/config/constants.js` 的 `BASE_URL`。
- **视频上传**：经官网预签名后，PUT 到阿里云 OSS 预签名 HTTPS 地址（主机随预签名返回，非任意域名）。
- **鉴权**：仅通过环境变量 `GUAIKEI_API_TOKEN` 传递；不要把 TOKEN 写进命令行参数、日志或结果文件。
- **发出字段**：文件名（不含本地完整路径）、OSS 对象 URL、任务 ID、可选 Prompt。不要求登录第三方视频平台账号。
- **返回内容**：云端解析后的文案或按 Prompt 生成的文本；业务失败应体现为非 0 退出码 / 稳定错误码，勿把限额类说明当成功文案。

## 本地读写

- **成功结果默认只写 stdout**（纯文案）；`--dry-run` / `--doctor` 写 JSON 信封到 stdout。
- 直链下载与续传元数据落在技能目录下的 `tmp/`（含 `.last_task_id`、`.pending_upload.json`），不扫描本机其它目录。
- 脚本不把 `GUAIKEI_API_TOKEN` 写入结果文件。

## 服务端保留

- 视频只用于本次文案解析。处理完毕 **24 小时**后从服务器销毁，不对外泄露、不用于模型训练（以官网与服务端策略为准）。

## 静态安全边界（运行时脚本）

- CLI 与请求层不使用 `eval` / `new Function`，也不派生 shell。
- 零第三方 npm 依赖（仅 Node 内置模块；下载器为仓库内嵌源码）。
- 当前仅接受本地 `.mp4` 或可直接下载的 mp4 直链；不解析平台分享页。

## 维护

- 版本变更同步 `package.json`、`SKILL.md` frontmatter、`references/changelog.md`。
- 发布前跑 `npm run check`（版本一致性 + 语法检查 + 单测）。
- 安全相关缺陷优先修复并发版。
