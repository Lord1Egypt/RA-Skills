# 常见问题与反模式（12 条）

## 1. 为什么报告里出现「检查未完成」？

说明有检查因配置缺失、解析失败或权限不足而没跑完。这是 v1.1.0 起刻意设计的：失败不再被静默吞掉。退出码为 `2`，不能据这份报告判定为安全。按 `error-handling.md` 的对应编号处理。

## 2. 分数很低，但只看到一两条问题？

评分按规则 ID 去重，同一类问题（例如多个频道缺少 allowFrom）只扣一次。完整明细请用 `--format json` 查看 `findings` 数组，或在表格模式下加 `--verbose`。

## 3. 文档里的 `--format json` 放在命令后面还能用吗？

可以。v1.1.0 起公共参数在子命令前后都可用：`audit --format json` 与 `--format json audit` 等价。旧版本只有后一种写法可用。

## 4. `{baseDir}` 要怎么替换？

替换为你本机上这个技能包的绝对路径，例如 `/Users/me/.workbuddy/skills/openclaw-security-toolkit`。若路径含空格，请用引号包住变量：`python3 "$SKILL_DIR/scripts/main.py" audit`。

## 5. `token rotate` 为什么要加 `--yes`？新令牌在哪里看？

轮换会修改认证配置，属于写操作，必须显式确认。执行后默认只显示掩码（如 `abcd********`），完整令牌不会打印到终端。若确需获取完整值，请在代码中显式调用 `rotate_token(show_token=True)` 并自行妥善保管。

## 6. 轮换令牌后网关连不上了怎么办？

每次写入前都会生成 `openclaw.json.bak-<时间戳>`（权限 0600）。回滚：

```bash
cp ~/.openclaw/openclaw.json.bak-<时间戳> ~/.openclaw/openclaw.json
openclaw gateway restart
```

## 7. `harden --fix` 到底改了什么？能撤销吗？

能。先 `token restore --list` 看备份，再 `token restore --latest` 回滚到最后一份备份；也可用 `--from openclaw.json.bak-<时间戳>` 指定某一份。回滚前会再备份当前配置，恢复后执行 `openclaw gateway restart`。`--from` 只接受备份文件名，不接受路径。

只自动处理两项：把认证模式设为 `token`、把弱令牌换成 32 位强随机令牌。其他问题只给出人工建议，不会自动改。每次写入都有备份，撤销方式同上。建议先跑 `harden --dry-run` 看清单。

## 8. `--pattern` 怎么用？会不会拖慢扫描？

`scan --pattern 'AKIA'` 会在内置 17 条规则之外追加一条自定义正则，可用 `--list-rules` 查看内置规则。请避免 `(a+)+` 这类灾难性回溯写法；非法正则会被标记为 `SCAN002` 而不是让程序崩溃。

## 9. 扫描会不会把我的密钥上传到服务器？

不会。工具仅使用 Python 标准库在本地读取文件，没有任何网络请求；输出中也不包含完整密钥，只有掩码、长度和 SHA-256 前 12 位指纹。

## 10. 为什么某个私有密钥没被检测到？

内置规则覆盖 OpenAI（含 `sk-proj-`）、AWS、飞书、阿里云、腾讯云、企业微信、钉钉、微信支付、DeepSeek/通义/豆包等常见格式。私有格式请用 `--pattern` 添加规则，或把正则补充到 `config/rules.json`。

## 11. Gateway 绑定 `0.0.0.0` 一定要改吗？

如果只在单机使用，改为 `loopback`；如果需要远程访问，推荐 Tailscale 等 VPN 方式，而不是把端口直接暴露到公网。工具只给建议，不会擅自修改绑定地址。

## 12. 能放进 CI 或定时任务跑吗？

可以。推荐 `audit --format json` 或 `report --format json -o report.json`，依据退出码判断：`0` 安全、`1` 发现风险、`2` 检查不完整、`3` 配置错误。注意 CI 环境通常没有 `~/.openclaw`，此时会得到退出码 `2` 与明确的未完成条目——这是预期行为，不代表工具故障。

## 反模式速查

- 把失败当成功：读取失败时仍输出「未发现安全问题」。
- 直接覆盖配置：不带备份写入 `openclaw.json`。
- 打印完整令牌：把新令牌直接输出到终端或日志。
- 把演示数据写成真实发现：示例应使用占位符。
- 把 `--fix` 当成万能修复：绑定地址、频道权限、插件白名单都需要人工处理。
