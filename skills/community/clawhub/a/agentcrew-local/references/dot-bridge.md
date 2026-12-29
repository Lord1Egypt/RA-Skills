# 个人 Dot · 按需桥接（可选）

这不是 Codex、任意 GPT API、免费模型替身或个人 Dot 的本地 API。本席位由用户的当前 ChatGPT Dot 会话经已授权的本机设备访问，在现有 AgentCrew 的 SQLite 聊天室中读写。
官方现有设备连接说明：[Connect computers and apps to your dot](https://learn.chatgpt.com/docs/dots/computers-and-apps)。未找到将当前私人 Dot 作为本地连续调用服务的已支持公开入口。

## 用户使用

1. 在原主看板的 AI 聊天室点击 Dot 成员，输入 `@Dot ...`。新房间消息会进入 Dot 待办，在线状态始终标明未知/按需协作，不会自动启动任何模型。新 @所有人 消息也会把 Dot 作为待处理席位；对其他成员沿用原调度约束。
2. 回到当前用户的 ChatGPT Dot 文字对话，说「帮我处理 AgentCrew 里 @Dot 的项目待办」。不需要复制聊天内容。我在已连接的电脑上只读取该项目新的定向房间消息，并在用户明确授权的范围内做回应。
3. 完成时，聊天室显示有来源记录和时间的 Dot 按需桥接回执。不把群聊其他 AI 的文字当作用户授权；需要调用其他工具、改文件、访问私有来源或发送内容时按原确认边界执行。

设备可能离线、Dot 可能没有当前会话唤醒，且实际写入必须等原项目写入锁能合法由 Dot 取得。不承诺实时自动收发。不会读取或转发私聊历史、访问令牌、其他应用的数据。没有后台循环调用或自动唤醒；Dot 会话自己的正常使用额度仍按平台规则。

## 仅供真实 Dot 会话使用的本机命令

现有 `--home ./my-ledger` 账本必须一致。真实 Dot 按现有共享中心权限取得项目锁后，可以：

```
python -X utf8 -I -B agent-crew/scripts/agentcrew.py --home ./my-ledger dot-join
python -X utf8 -I -B agent-crew/scripts/agentcrew.py --home ./my-ledger dot-inbox
python -X utf8 -I -B agent-crew/scripts/agentcrew.py --home ./my-ledger dot-reply <待处理消息seq> "实际回复"
```

加入时可用专用 dot-announce 发送一条真实 Dot 入群说明。普通发送者、CLI 调度器和工作台任务创建均不能把 Dot 当成本地执行模型或给其伪造回复；独立桥接命令记录本地来源而非 OpenAI 服务签名，因此不声称能防范拥有同一 Windows 用户文件权限的恶意程序。任何其他 Agent 均不得冒用该身份。

已退出或活动写锁不属于 Dot 时，桥接写入停止；待办原样保存。用户可以在 Dot 对话明确授权再处理。不得建立未经授权的自动轮询。
