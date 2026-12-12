# Privacy and data handling | 隐私与数据处理

This skill checks the selected file's MP4 header locally and then sends the selected MP4 over HTTPS to the Life Emergence signed OpenAPI service, after verifying the signed route with an empty request. Upload only when the user has approved the selected file and purpose. The service processes the clip in memory and returns an uncached observation with no report ID. The command prints the response in the caller's terminal. The service meters account usage.

本技能先在本机检查所选文件的 MP4 文件头，再通过已签名的空请求确认入口，再用 HTTPS 上传用户本次同意使用的 MP4。服务在内存中处理片段，回包禁止缓存，且不提供可回查的报告编号。命令在调用终端显示结果。服务记录账号用量。

The standard workflow discards the media after processing. If retention is needed for a specified purpose, request a verified retention workflow of up to one calendar month. Requests for a longer period go to the email below.

默认阅后清除。如需保存，先申请具备到期清除能力的流程，明确目的和时限，最长一个自然月。超期申请仅附用途和所需期限。 [sunjinhui@lifeemergence.com](mailto:sunjinhui@lifeemergence.com)
