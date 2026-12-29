# 豆包工作 CLI（实验接入）

只有用户明确选择才配置。账本的 room-policy.json 中 doubao_route 为 work-cli 时使用独立的官方 CLI 路由。普通网页与工作 CLI 的登录状态不互通。通过工具检测不代表已登录、模型有权限或调用免费。不得把其他安装的授权或余额声明用于当前用户。

使用官方登录界面完成授权，不收集凭据。检查当前账号状态、可用模型和计费方式，无法确定时暂停。不要自动回退到普通网页。项目仅开放已确认的文本子任务。聊天、命令行和工作区的权限分别管理。

[官方 CLI 说明](https://www.doubao.com/work/docs/zh-cn/doubao-cli)

## 登录与验收

Windows 看板中选择豆包工作后，待登录时点「扫码登录」。在本机用手机豆包扫描官方 CLI 生成的白底 PNG，完成后刷新。终端可运行 `doubao auth login --qr=png`，再用 `doubao auth status --verify` 检查。切换账号时请先等当前扫码完成，不要同时发起第二次登录。不要转发二维码。

CLI 不能独立证明点数来源。仅在账本所有者明确确认没有个人付费点数、同意使用现有点数且已采用 included-only 策略时，才在本机 room-policy.json 同时保留 billing 为 included-only、doubao_route 为 work-cli、doubao_existing_points_policy 为 owner-confirmed-no-paid-points。不要复制别人的授权或为了登录改变整个群的计费策略。换账号前撤销点数授权。

群聊复用原成员名，调用记录显示 doubao-work-cli。CLI 以标准输入接收原文，按独立会话读取文本回复，失败不自动重发。Muse 使用独立网页旁聊，只在空白旁聊发送一次，核对用户气泡正文，避免误发到主聊。看板显示的独立验证时间不代表此刻额度或登录状态。

## 项目派工

在独立项目里注册 doubao-work-cli 与 muse-web 成员，使用 project-plan 预览并确认作者和审查员。先确认项目账本授权、登录和发送内容范围。项目负责人使用 project-run 项目名 --live --tools doubao muse --limit 4 --reworks 1 启动，实际工具必须与已确认的计划一致。按需加 --runner 外部测试脚本绝对路径 --target 目标文件名，在应用前用脚本独立验收。确认预览后才执行 project-apply。该命令不会自动从主群复制点数授权。

豆包只走工作 CLI，Muse 使用新旁聊。两者接收项目任务、相关原文和反馈，返回候选文件文本或审查决定。模型不直接修改工作目录。不要把未经授权的内容发给外部服务。现有点数与网页额度无法独立核实。自动运行不包括立项或最终写入授权。
