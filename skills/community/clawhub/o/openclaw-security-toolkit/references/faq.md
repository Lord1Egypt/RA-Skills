# 常见问题与反模式（14 条）

## 1. 为什么报告里出现「检查未完成」？

说明有检查因配置缺失、解析失败、权限不足或扫描触及规模上限（10,000 文件 / 20 MB）而没跑完。这是 v1.1.0 起刻意设计的：失败不再被静默吞掉。退出码为 `4`，不能据这份报告判定为安全。按 `error-handling.md` 的对应编号处理。注意 `2` 是用法/输入错误，与「检查不完整」语义不同。

## 2. 分数很低，但只看到一两条问题？

评分按规则 ID 去重，同一类问题（例如多个频道缺少 allowFrom）只扣一次。完整明细请用 `--format json` 查看 `findings` 数组，或在表格模式下加 `--verbose`。

## 3. 文档里的 `--format json` 放在命令后面还能用吗？

可以。v1.1.0 起公共参数在子命令前后都可用：`audit --format json` 与 `--format json audit` 等价。旧版本只有后一种写法可用。

## 4. `{baseDir}` 要怎么替换？

替换为你本机上这个技能包的绝对路径，例如 `/Users/me/.workbuddy/skills/openclaw-security-toolkit`。若路径含空格，请用引号包住变量：`python3 "$SKILL_DIR/scripts/main.py" audit`。

## 5. `token rotate` 为什么要加 `--yes`？新令牌在哪里看？

轮换会修改认证配置，属于写操作，必须显式确认。执行后默认只显示掩码（如 `abcd********`），完整令牌不会打印到终端。`--length` 最小为 8（默认 32）；传 0、负数或小于 8 的值会被 argparse 拒绝，退出码 `2`，且不会写入配置。若确需获取完整值，请在代码中显式调用 `rotate_token(show_token=True)` 并自行妥善保管。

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

`scan --pattern 'AKIA'` 会在生效规则之外追加一条自定义正则，可用 `scan --list-rules` 查看当前生效规则（ID/名称/级别/来源）。请避免 `(a+)+` 这类灾难性回溯写法；非法正则会被标记为 `SCAN002` 而不是让程序崩溃。

## 9. 扫描会不会把我的密钥上传到服务器？

不会。工具仅使用 Python 标准库在本地读取文件，没有任何网络请求；输出中也不包含完整密钥，只有掩码、长度和 SHA-256 前 12 位指纹。

## 10. 为什么某个私有密钥没被检测到？

内置规则覆盖 OpenAI（含 `sk-proj-`）、AWS、飞书、阿里云、腾讯云、企业微信、钉钉、微信支付、DeepSeek/通义/豆包等常见格式。私有格式可用 `--pattern` 添加临时规则，或把新规则写进 `config/rules.json` 的 `rules.secrets` 数组——该文件已被真正加载：以内置 17 条为底，同 ID 覆盖、缺键补齐、新 ID 追加，可用 `scan --list-rules` 核对来源。

## 11. Gateway 绑定 `0.0.0.0` 一定要改吗？

如果只在单机使用，改为 `loopback`；如果需要远程访问，推荐 Tailscale 等 VPN 方式，而不是把端口直接暴露到公网。工具只给建议，不会擅自修改绑定地址。

## 12. 能放进 CI 或定时任务跑吗？

可以。推荐 `audit --format json` 或 `report --format json -o report.json`，依据退出码判断：`0` 安全、`1` 发现风险（含「分数高但有高危项」）、`2` 用法/输入错误、`3` 配置错误、`4` 检查不完整。注意 CI 环境通常没有 `~/.openclaw`，此时会得到退出码 `4` 与明确的未完成条目——这是预期行为，不代表工具故障。退出码 `1` 与 `4` 都不应放行。

## 13. `--lang` 到底影响哪些输出？

影响 `audit` / `scan` / `report` / `status` / `access` 在 table 与 md 模式下的标题、汇总标签和结论性文字（如「不能据此判定为安全」）。JSON 输出的结构化键名固定为英文以便机器解析；finding 内的 `title` / `description` 来自代码，不随语言切换。缺失的翻译键会回退到英文默认文案。

## 14. 扫描超过 10,000 个文件或单文件超过 20 MB 会怎样？

工具会跳过超限文件，在结果的 `skipped` 数组里记录路径与原因，并产出 `SCAN006` 检查未完成项（退出码 `4`），不会静默当作「扫描完成」。上限可在 `config.json` 的 `scan.max_files` / `scan.max_file_size_mb` 调整；更推荐缩小 `--path` 范围后重试。

## 反模式速查

- 把失败当成功：读取失败时仍输出「未发现安全问题」。
- 直接覆盖配置：不带备份写入 `openclaw.json`。
- 打印完整令牌：把新令牌直接输出到终端或日志。
- 把演示数据写成真实发现：示例应使用占位符。
- 把 `--fix` 当成万能修复：绑定地址、频道权限、插件白名单都需要人工处理。
