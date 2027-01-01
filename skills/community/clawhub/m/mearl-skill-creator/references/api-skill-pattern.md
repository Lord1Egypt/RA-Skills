# 接口型 Mearl Skill 设计

接口模式或混合模式时读取。仅规定实现取舍，不替代从目标站点验证真实契约。

## 入口形态

- 单个只读 HTTP 接口、参数简单且无需整理响应时，可在 `SKILL.md` 直接给一条 `mearl send_request` 调用。
- 涉及分页、多接口编排、字段归一化、HTML 解析、前置查询、文件处理、重试或写入时，按 [Skill 插件规范](./cli-plugin.md) 提供插件入口。
- 同一能力不并列“直接命令”和“脚本”两条等价主路径；多独立动作使用明确子命令，不靠隐式分支猜意图。

## 抓包沉淀接口契约（Capture → Skill）

从历史网页或内网系统提炼接口型 Skill 时，优先用 `tab_checkpoint` + `get_requests` 捕获一次真实业务操作的新增流量：

1. **过滤噪音**：聚焦 XHR/Fetch 与 `application/json` 业务接口，忽略静态资源、埋点上报与心跳请求。
2. **识别鉴权与 CSRF**：核对自定义请求头（如 `X-CSRF-Token`、`X-XSRF-TOKEN`、`X-CSRFToken`）是否与当前站点非 `HttpOnly` Cookie 同值（或 URL 编码后同值）；命中时直接声明 `csrfCookie: { cookie, header, decode? }`，避免手写 `get_cookie`。
3. **验证登录态失效表现**：确认会话过期时是返回 `401`、跳转到 SSO 登录页，还是返回 HTML 登录页；开启 `expectJson: true` 让 `context.request()` 自动识别并抛出 `AUTH_EXPIRED`（同时保持 `403` 权限拒绝与 `502/503` 网关错误独立，不误导用户重登）。
4. **提取页面内嵌身份（按需）**：若接口需要页面初始 HTML 中的操作人 ID 或配置字段，先用 `context.request(pageUrl)` 直接拉取 HTML 解析；仅在 SSO 需要前端跳转预热时，用 `context.withTab` 临时开页完成预热后回到纯接口主路径。

## 请求实现

1. 优先使用 `context.request(url, options)`（Python 为 `context.request(url, options)`），原生支持 `params`、`form`（`application/x-www-form-urlencoded`）、`formData`、`files`、`csrfCookie`、`expectJson`、`retry` 与 `AUTH_EXPIRED` / URL 敏感参数脱敏；不要在插件内启动 `mearl` 子进程或导入全局 SDK。
2. 依赖其他已安装身份/协议插件时按其配套 Skill 契约调用 `context.invoke`，不假定特定身份插件存在，凭据不固化到代码。
3. 保留服务端要求的 HTTP 方法、Content-Type 与参数位置，不试探格式。浏览器上传用 `files`（`filePath` 属浏览器 Native Host 绝对路径，不可引用时传 Base64 + `filename`）；其他插件文件路径按其执行宿主契约处理，不混用本机与远端路径。
4. 列表接口明确分页字段、默认页大小、最大范围、排序与停止条件；声称“全部”须实际遍历全部分页。
5. 仅对安全只读请求（`GET`/`HEAD`/`OPTIONS`）的网络瞬断、429 或 502/503/504 开启有限自动重试（`retry: true`）；写操作与业务拒绝/参数错误/403 权限不足不得自动重放。

## 输入、输出、写操作与登录前置

- **校验与输出**：严格校验必填项、互斥项、枚举与危险环境，不按 ID 长度/文案/历史猜类型；handler 返回稳定最小结构化结果或文本，进度走 `app.progress`，失败抛 Error；完整响应仅在显式选项下返回。区分 HTTP、协议与业务成功，登录失效/无域权限/返回 HTML/限流/业务拒绝给出脱敏诊断。
- **写操作**：遵循 `SKILL.md` 写操作统一边界，提交前额外校验必要并发版本字段与当前状态（已完成/已关闭即停止），提交后用已验证查询接口回查；仅返回 200/`success: true` 而状态未变时不报告完成也不重试。
- **登录与临时页面**：仅在确需登录或取运行时上下文时临时开页，持续复用明确 `tabId`，仅在不破坏用户所需终态时关闭自建临时 Tab；登录后回到接口主路径。
