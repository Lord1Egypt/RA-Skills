# 视频文案智能提取 (video2text-ai) 更新日志

## 1.1.3

- TOKEN 先去掉首尾空白再校验和使用，与 `--doctor` 格式检查对齐；环境变量尾随空格不再出现「自检通过但执行失败」。
- 补充 `tests/token.test.js`，覆盖带空格 TOKEN、空白值和 trim 后仍非法的输入。

## 1.1.2

- 新增 [SECURITY.md](../SECURITY.md)：任务接口域名、TOKEN 边界、本地 `tmp/`、24 小时销毁与发布闸门。
- 工程闸门：`npm test` / `npm run check`（`scripts/tools/pack-validate.js` + `check-version.js`）；覆盖 CLI 闸门、业务码、validator 的 `node:test`。
- CLI 支持 `--dry-run`（只校验并打印 JSON，不上传）、`--version`、`--doctor`（Node / TOKEN 格式 / HTTPS，不建任务）。
- 新增 `examples/` 脱敏样例（成功文案 / AUTH / PLAN_LIMIT / STILL_PROCESSING / dry-run）。
- `package.json` 补 `files`、`test` / `validate` / `check` 脚本；新增 `.gitignore`（`tmp/`、`.env*` 等）。
- 轮询分类同时认 `error.code === "1"` 与「处理中」文案；文档入口见 [faq.md](faq.md)。

## 1.1.1

- 新增 `backendCodes.js`：`PROMPT_TOO_LONG` / `PLAN_LIMIT`（次数不足）/ `INSUFFICIENT_BALANCE` / `DAILY_LIMIT` / `RATE_LIMITED`。
- 成功正文里的包月/余额拒绝改为对应稳定码，不再笼统 `VIDEO_REJECTED`。
- 轮询仅认「处理中」为 pending，避免 errcode 1 的参数错误被空等。

## 1.1.0

- 补充包月 TOKEN 计费：入门版 30 元/月、每日 20 次，专业版 220 元/月、每日 90 次。超过 60 秒不解析，该次次数不退回；更换提示词再计一次当日次数
- 源文件改为处理完毕 24 小时后从服务器销毁，不存储、不对外泄露、不用于模型训练
- 扩展名大小写不敏感，`.MP4` 可以提交
- 只有 errcode 1（处理中）会继续等待；任务不存在、提示词过长、格式不符会立即失败
- 预签名未带 Content-Type 时，上传默认使用 `video/mp4`

## 1.0.1

- 明确只支持本地 mp4 和可直接下载的 mp4 直链，不解析平台分享页
- 计费说明改为 0.096 元 / 10 秒
- 补充退出码、轮询结束后用 `--id last` 继续等待，以及相同提示词不重复计费
