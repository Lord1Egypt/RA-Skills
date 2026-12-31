# 环境与常见问题

## 环境

- Node.js 16.14.0+，Windows / Linux / macOS；必需环境变量 `GUAIKEI_API_TOKEN`（16–256 位字母、数字、下划线或连字符）。
- 发布前自检：`npm run check`（= `validate`：版本三处一致 + 语法检查 + `node:test`）。
- 只想核对参数：加 `--dry-run`（不上传、不创建解析任务）。看版本：`--version`。装好后自检：`--doctor`（查 Node / TOKEN 格式 / HTTPS，不建任务；`checks.token.verified` 固定为 `false`，通过不代表 TOKEN 有效或余额、次数充足）。`--version` 与 `--doctor` 只能单独使用，与其它参数混用时以退出码 1 报错。
- 样例（示例数据，非实时）：仓库 `examples/`；安全边界见 [SECURITY.md](../SECURITY.md)。

### 配置 TOKEN

- Windows cmd：`set GUAIKEI_API_TOKEN=你的TOKEN`
- Windows PowerShell：`$env:GUAIKEI_API_TOKEN="你的TOKEN"`
- Linux/macOS：`export GUAIKEI_API_TOKEN=你的TOKEN`
- 开通：[视频文案智能提取官网](https://www.guaikei.com)

## 闸门命令示例

```bash
node scripts/video2text/index.js --version
node scripts/video2text/index.js --doctor
node scripts/video2text/index.js --file "/path/to/video.mp4" --dry-run
node scripts/video2text/index.js --file "https://example.com/a.mp4" --prompt "总结要点" --dry-run
```

`--dry-run` / `--doctor` 的 stdout 为 JSON 信封；正式转写成功时 stdout 仍为纯文案。`--dry-run` 校验通过时不写 stderr，参数警告放在 `metadata.warnings`。

## 能力边界速查

- 仅本地 `.mp4` 或可直接下载的 mp4 直链；不解析抖音/小红书分享页。
- 包月 TOKEN 单次不超过 60 秒；换 `--prompt` 会重新解析并再计费/计次。
- 不读 `HTTP_PROXY` / `HTTPS_PROXY`。
- 退出码 2：同参续等；不要改写 prompt。

更多执行协议见 [SKILL.md](../SKILL.md)；版本变更见 [changelog.md](changelog.md)。
