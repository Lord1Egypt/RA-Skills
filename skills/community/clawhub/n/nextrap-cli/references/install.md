# 安装 Nextrap CLI / Install Nextrap CLI

## 简体中文

安装 Skill 后，还需要单独安装 Nextrap CLI。已有可用的 CLI 时，直接用 `nextrap-cli --version` 核对版本。

1. 从 [官方发布页](https://github.com/nextrap-net/nextrap-cli/releases/latest) 下载与当前系统和 CPU 架构对应的包，以及同一版本的 `checksums.txt`。Apple 芯片选 `darwin_arm64`，Intel Mac 选 `darwin_amd64`。
2. 用 `checksums.txt` 核对安装包的 SHA-256，校验通过后解压。将程序放到当前用户目录，并把程序所在目录加入 `PATH`。Windows 保留 `nextrap-cli.exe` 文件名。macOS 和 Linux 如缺执行权限，运行 `chmod +x nextrap-cli`。
3. 在终端运行 `nextrap-cli --version`，确认名称为 `nextrap-cli`、渠道为 `stable`、分发版本为 `public`。需要首次认证时，在本机终端输入 API Key，详见 [认证说明](auth.md)。

用户明确要求代装时，Agent 可以按以上步骤安装到当前用户目录，并报告程序位置和版本检查结果。详细说明见 [官网 CLI 安装页](https://www.nextrap.net/developer#cli-install)。

### 代理执行时如何处理依赖

1. 先用宿主给出的路径或 PATH 检查 `--version`。程序缺失、身份核验失败或版本不足，且任务已授权安装 CLI 时，从官方发布页获取匹配系统与架构的安装包，校验 SHA-256 后解压到本任务的临时目录。用绝对路径执行版本检查，再执行用户的查询。临时安装无需改 PATH 或替换现有程序。用户要求正式安装或更新时，按该授权处理。
2. 下载失败、校验不符或系统安全机制拦截时，记录实际提示并结束这条安装路径。若宿主已提供另一个获准使用、预装官方 CLI 的执行环境，可在那里核对版本、服务地址和凭证后执行同一查询。没有可用环境时，按第 4 步处理。保留系统安全防护。
3. CLI 可运行但认证失败时，按错误提示判断是凭证缺失、无效，还是权限不足。继续完成当前凭证允许的查询。需要新 Key 时，按 [认证说明](auth.md) 由用户在本机完成配置，不从聊天或其他环境取 Key。已有授权且参数齐全的 `show`、`decrypt` 和上下文查询，恢复依赖后直接执行。服务端对单条记录的拒绝仍按原规则处理。
4. CLI 查询受阻时，如果用户允许使用 Nextrap 网页，且已有可用登录，仅在网页能复现原筛选条件、时间范围和统计口径时使用其结果。报告注明来源为 Nextrap 网页。也可分析本次任务中用户提供或明确授权读取的 Nextrap CLI JSON、平台导出或截图。核对来源、条件、时间窗和字段，将其标注为已有证据。缺少对应数据时按 [取证失败的交付规范](output.md#取证失败时也交付) 收尾。

## English

Install Nextrap CLI separately from this Skill. If you already have a working copy, check its version with `nextrap-cli --version`.

1. Download the archive for your operating system and CPU architecture, along with `checksums.txt` from the same [official release](https://github.com/nextrap-net/nextrap-cli/releases/latest). Choose `darwin_arm64` for Apple silicon or `darwin_amd64` for an Intel Mac.
2. Verify the archive's SHA-256 against `checksums.txt`, then extract it. Place the executable in a directory you own and add that directory to `PATH`. Keep the filename `nextrap-cli.exe` on Windows. On macOS or Linux, run `chmod +x nextrap-cli` if needed.
3. Run `nextrap-cli --version` and check that the name is `nextrap-cli`, the channel is `stable`, and the distribution is `public`. For first-time authentication, enter your API key in your local terminal. See [authentication](auth.md).

If the task authorizes CLI installation, extract the verified official archive into a temporary directory in the current execution environment, check `--version` using its full path, and run the requested query when the CLI and credentials are available. If the operating system blocks the executable, keep its protections enabled. Use another approved environment only if one is already available. If CLI queries remain unavailable, use matching Nextrap web results when permitted and already signed in, or relevant Nextrap results supplied for the task and follow the [failure-report guidance](output.md#取证失败时也交付).
