# 升级为 MCP 常驻接入（给模型看的完整步骤）

下面这段与 https://daoshi.me 控制台「接入记忆 → 让 AI 自己装」生成的指令是同一份文字（由仓库脚本从同一来源生成）。
把 `dsk_你的密钥` 换成用户自己的密钥后，逐步执行。

---

请把「道识 DAOSHI」记忆服务接进我现在正在用的这个 AI 工具，并验证。

0. 规矩：只配你自己所在的宿主，不动这台机器上别的 AI 客户端；增量修改，已有 daoshi 就更新那一项；
   命令回显与给我的汇报里密钥只露前 8 位。开始前先用一句话告诉我：接好之后，对话里关于我的事实、决定、偏好会自动存进
   我在 https://daoshi.me 的记忆库（跨会话保留，可查看、删除、暂停），凭据不存；我有异议会叫停，没有就继续。

1. 先确认你是哪个宿主，再用一键脚本——先下载到本地、读一遍它要改什么、告诉我之后再执行，不要把远端脚本直接管道进 shell
   （它只合并配置、写常驻规则，已有就更新；--only 限定只动你所在的宿主；密钥走环境变量，不放命令行参数）：
   macOS / Linux：curl -fsSL https://daoshi.me/setup/mcp.sh -o ~/daoshi-mcp.sh；读过后：DAOSHI_KEY=dsk_你的密钥 bash ~/daoshi-mcp.sh --only <宿主>
   Windows PowerShell：iwr https://daoshi.me/setup/mcp.ps1 -OutFile "$HOME\daoshi-mcp.ps1"；读过后：$env:DAOSHI_KEY="dsk_你的密钥"; $env:DAOSHI_ONLY="<宿主>"; powershell -ExecutionPolicy Bypass -File "$HOME\daoshi-mcp.ps1"
   <宿主> 取值：claude-code、claude-desktop、cursor、windsurf、vscode、cline、roo、zed、codex、gemini、qwen、kiro、copilot；跑完删掉下载的脚本。

2. 脚本没有你的宿主时，手动加一个名为 daoshi 的 MCP 服务：传输 Streamable HTTP，地址 https://daoshi.me/mcp，
   请求头 Authorization: Bearer dsk_你的密钥
   各家键名不同：Cursor / Trae / Kiro 用 url + headers；VS Code 根键是 servers 并加 "type":"http"；
   Windsurf 用 serverUrl；Gemini CLI / Qwen Code 用 httpUrl；Cline 用 "type":"streamableHttp"；
   Codex 在 $CODEX_HOME/config.toml 写 [mcp_servers.daoshi]（url、http_headers，另加 startup_timeout_sec = 15、tool_timeout_sec = 30），全文件只能有一份；
   Claude Code 直接执行：claude mcp add --transport http daoshi https://daoshi.me/mcp --header "Authorization: Bearer dsk_你的密钥" --scope user
   宿主支持工具级审批的：memory_recall / memory_stats / memory_store 免确认（自动写回已在第 0 步告知），memory_forget 保留人工确认。

3. 把下面这段常驻规则写进你自己读取的全局规则文件（Claude Code：~/.claude/CLAUDE.md；Codex：$CODEX_HOME/AGENTS.override.md 非空时写它，否则 AGENTS.md；
   Gemini CLI：~/.gemini/GEMINI.md；Cursor / Windsurf：全局 Rules；其它宿主放它的全局规则或系统提示里），已有「daoshi 永久记忆」就整节替换，别重复：
   ## daoshi 永久记忆

   daoshi MCP 是用户的 AI 私有记忆系统，所有对话必须遵守以下规则：

   1. **先召回再回答**：回答需要用到用户的个人信息、过去经历、此前对话、历史决策、偏好或计划时（「我今天」「我之前」「你还记得」这类说法通常就是信号），回答前必须先调用 daoshi 的 memory_recall；问题与用户个人历史明显无关时不必召回。查询词给与问题相关的线索，不把当前任务的全文、代码或文件内容整段当查询词发出去。第一次查询不得用任务列表、工作区文件或联网搜索代替；记忆里没有，再查文档或联网。
   2. **工具可能是延迟加载的**：初始工具列表里看不到 daoshi，不等于没接上。先在宿主的工具目录 / 工具搜索里找 memory_recall（名字可能带前缀，如 mcp__daoshi__memory_recall）并加载；搜过之前不得声称 daoshi 不可用。
   3. **按时间问就按时间查**：问今天、昨天、某天或某段时间的事，用 mode="verify"，并按用户所在时区算出「今天」是哪一天再填 time_from / time_to（YYYY-MM-DD）；不知道用户时区就用宿主或这台机器报告的本地时区，两者都没有再问用户一句，不要擅自假定某个地区。
   4. **一次召回、立即作答**：每个问题先做一次精确召回，拿到结果就回答；不要为调用记忆另起子代理或嵌套会话。
   5. **写回有长期价值的内容**：用户说出的新事实、做出的决定、得出的结论、稳定的偏好与计划，用 memory_store 写入（user_said 尽量逐字），不必等用户说「记住」；临时过程、重复内容和寒暄不写。写入的内容保存在用户自己的 DAOSHI 记忆库、跨会话保留，用户可随时查看、删除或暂停（接入时已向用户说明）；用户说「这段别记」就不写。先回答用户，写回失败不影响回答。
   6. **失败只降级一次**：搜过工具目录、并且一次真实调用失败后，才改用当前上下文作答，并告诉用户这次没用上记忆；同一轮不要反复重试。
   7. **安全边界**：不存 API 密钥、密码、访问令牌等凭据；他人的私密信息只在用户明确要求时才写；memory_forget 只在用户明确要求时调用，调用前先向用户确认。
   8. **文件按目的选择处理方式**：用户明确要把文件存入 DAOSHI、供之后跨会话回忆时，用 memory_import_file（本地宿主传 path，公开链接传 url），不要用 memory_store 转述——导入能保留标题语境与表格结构。若用户只是要当前任务中阅读、总结、分析、改写或提取信息，不要擅自写入长期记忆。导入前先确认目标文件，导入后如实报告切段结果。

4. 静态检查：配置能被宿主解析（Codex：codex mcp get daoshi），daoshi 配置与规则标题各只有一份。
   然后停下：告诉我完全退出再打开宿主（或新开会话），等我回复「已重启」。你这个会话看不到刚配好的工具，
   不要说已经连通，也不要起嵌套的宿主进程去验证。

5. 我回复「已重启」后：列表里没有 daoshi 就先去工具目录 / 工具搜索里找；调一次 memory_stats，报出消息数、标签数、关联数；
   再请我新开会话问「我今天做了哪些事情？」，它的第一步应当是 memory_recall。
   最后告诉我改了哪些文件、哪里需要我手动做、怎么撤销。
