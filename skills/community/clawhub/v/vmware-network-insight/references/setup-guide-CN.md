# 本地配置与验证边界

英文 [setup-guide.md](setup-guide.md) 和 [api-contract.md](api-contract.md) 是正本。
当前是 0.1.0 beta，已准备发布；PyPI、ClawHub 和 MCP Registry 由后续家族统一批次处理。
在此之前先在 checkout 使用 uv sync --locked。

默认配置 ~/.vmware-network-insight/config.yaml，也可用 VMWARE_NETWORK_INSIGHT_CONFIG
指定另一份配置；.env 与选定 YAML 同目录，不会扫描其他 skill 的秘密文件。

```yaml
default_target: lab
targets:
  lab:
    origin: https://ni.example.com
    verify_ssl: true
    environment: lab
```

YAML 不能放 token/密码。令牌由操作者在获授权环境自行准备，注入
VMWARE_NETWORK_INSIGHT_LAB_TOKEN，或用本地编辑器写进 owner-only .env。
文件明文不加密，优先使用秘密管理器注入；轮换后重启服务。

```sh
mkdir -p ~/.vmware-network-insight
chmod 700 ~/.vmware-network-insight
(umask 077; set -C; : > ~/.vmware-network-insight/.env)
# 通过本地编辑器或秘密管理器填入，不要在聊天中发送 token。
chmod 600 ~/.vmware-network-insight/.env
```

已有文件时 no-clobber 创建会拒绝；不要为了重跑步骤删除旧凭据。
拒绝符号链接，Windows 需核查 ACL。doctor 只检查本地配置和令牌存在性，不登录、不打印令牌，
也不证明服务可达、权限正确或数据新鲜。先用 api-version -t lab 查询 API 版本；
它不等于产品版本。后续实体/应用/流量/问题查询必须保持显式 target、ID 和时间窗。

列表从 next_cursor 续页，null 结束；有时间窗的续页必须使用首次返回的 requested_window。
应用汇总用 next_offset，本地分页每次重取源数据，可能受到数据变化影响。
最大源响应 2 MiB、默认 50/最大 200 行、默认最近一小时/最大 31 天；文本可能截为 2000 字符。
错误、缺字段和不支持的结果都不是健康/零值；不得把协议测试计为真机验收。

真实独立环境尚无本地连接信息。请把 origin/token 配置在本机后仅提供路径，
再验收实际版本、认证、NSX 数据源覆盖、分页和采集时间；不会自动复用 NSX/Aria 凭据。

仅在渠道发布并核对后使用：`uv tool install vmware-network-insight==0.1.0`。在此之前请使用本地 checkout。
