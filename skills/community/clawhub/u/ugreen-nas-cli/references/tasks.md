# 按任务选择命令

示例中的大写参数必须替换成用户指定或查询确认的值，作为单独参数传递。内置查询示例省略末尾的 `--format json`。遇到版本差异以本机帮助和实际响应为准。

## 文件和检索

- 个人目录从 `unc file ls --limit 20` 开始，共享目录用 `unc file ls-root --root shared`。卷根不等于共享目录。先验证可访问路径，再用 `unc file stat PATH` 检查类型。
- 已知范围用 `unc file find ROOT --maxdepth 2 --limit 50`，检查 data.entries 和截断情况。名称检索用 `unc search title KEYWORD --path ROOT -R --limit 20`，仅在允许搜子目录时加 -R。没有命中时说明范围、权限与页数。文件名搜索不能证明文件正文里没有关键词。
- 本机与 NAS 之间用 file upload 或 file download。先检查方向、目标空间、重名策略，再核对大小或可用校验值。file mv 跨目录传目标目录，同目录改名传纯文件名。批量操作先列差异，避免递归误操作。标签、配额与回收站分别查 file tag、quota、recover-recycle 的帮助。

## 容器、应用和任务

- `unc docker ps` 定位容器，`unc docker compose ls` 定位项目。二者 ID 不混用。用 `unc docker logs CONTAINER_ID` 看近期错误，先清除日志中的凭据。重启前记录服务状态，重启后检查容器状态、错误及用户关心的功能。重建前另核对卷映射、配置与回退镜像。
- `unc app ls` 查看已装应用，`unc app search KEYWORD` 找候选。核准来源、应用 ID、版本及依赖后才进行安装或更新。用 app status 复查。组件不可用时先查 doctor 与套件版本。
- `unc download ls` 列任务，再按 download status 帮助查进度。创建前核对链接、保存目录和同名任务。移除前区分删任务和删数据。不要回显签名链接。

## 设备巡检

- 分别通过 `unc storage disk ls`、`unc storage pool ls`、`unc storage volume ls` 区分物理盘、阵列和可用空间。按需读取 `unc storage disk smart`。发现降级先报告受影响范围，勿自行修复阵列。
- `unc taskmgr overview` 查看瞬时负载，`unc taskmgr process ls --sort cpu --top 10` 定位进程。持续高负载需要间隔采样并标明时间与单位。温度零值先检查传感器可用性。
- `unc network general` 和 `unc network iface ls` 分别检查网关与接口。区分链路和地址分配。系统版本用 `unc ctl os identity`。用户组变更前核对 ctl user ls 和 ctl group ls 的双方 ID、现有成员和权限。密码仅经受支持的安全输入渠道传递，不经聊天或命令参数。

## 相册和影视

0.1.61 未提供 photo、video。0.1.117 将这两项委托给 NAS。先核对根帮助，再在已登录且用户确有相应需求时运行 `unc photo --help` 或 `unc video --help`。这一步可能访问 NAS。只按实际返回的帮助继续。

- unknown command 指向本机 CLI 缺少入口。委托路径返回 404 说明当前服务未提供该路径，不能据此断言图库为空。停止重试，说明限制。用户只需要找原文件时可改用授权目录下的 file find，明确结果不含相册分组、人物识别或观看记录。
- 当前版本的全局 --format 不转换委托输出，--timeout 不限制委托耗时，--yes 不替委托操作确认，--dry-run 会被拒绝。需由调用方设超时。分隔符 -- 后的参数直接传给子程序，先核实子程序帮助，无法确认写入语义时停下。
