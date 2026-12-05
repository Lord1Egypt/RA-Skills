# Base64 二维码渲染参考

## AI 对话内嵌渲染

当对话接口支持图片消息，优先将 Base64 转成 data URI 后作为图片内容返回：

```js
function toDataUri(base64, mime = "image/png") {
  const payload = String(base64).replace(/^data:[^,]+,/, "").replace(/\s+/g, "");
  return `data:${mime};base64,${payload}`;
}
// 将返回值作为图片消息/富媒体图片输出，而不是普通文本
// 日报详情使用 response.data.qrCode，绑定使用 response.data.qrCodeBase64。
const imageDataUri = toDataUri(response.data.qrCode);
```

如果运行环境只接受 HTML，可使用：

```js
const img = document.createElement("img");
img.alt = "微信扫码绑定企业全情报订阅";
img.src = toDataUri(qrCode, "image/png");
document.body.appendChild(img);
```

不要把未经校验的字符串放入 `<script>`；Base64 只应进入 `img.src` 或图片消息字段。

## CLI 文件模式

Node.js 标准库即可完成解码，不需要把 Base64 放进命令行参数：

```js
import { writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { randomBytes } from "node:crypto";

const payload = String(process.env.QR_BASE64 || "")
  .replace(/^data:[^,]+,/, "").replace(/\s+/g, "");
if (!payload || !/^[A-Za-z0-9+/]+={0,2}$/.test(payload)) throw new Error("Invalid Base64");
const bytes = Buffer.from(payload, "base64");
if (bytes.toString("base64").replace(/=+$/, "") !== payload.replace(/=+$/, "")) {
  throw new Error("Invalid Base64");
}
let ext = "png";
if (bytes.subarray(0, 3).toString("hex") === "ffd8ff") ext = "jpg";
if (bytes.toString("ascii", 0, 4) === "RIFF" && bytes.toString("ascii", 8, 12) === "WEBP") ext = "webp";
const file = join(tmpdir(), `36kr-yuqing-qr-${randomBytes(8).toString("hex")}.${ext}`);
writeFileSync(file, bytes, { mode: 0o600, flag: "wx" });
console.log(file);
```

将输出的绝对路径交给 macOS `open`、Linux `xdg-open`，或 Windows PowerShell 的 `Start-Process -FilePath $qrPath`。用参数传递路径，避免拼接命令字符串；Windows 文件权限由当前用户临时目录的 ACL 保护。扫码完成后清理临时图片。如果 CLI 无法创建文件或弹图，应提供可渲染图片附件或说明所需环境权限，不把未展示图片说成已展示。

## 环境变量持久化

Key 从成功响应 `data.apiKey` 读取后，立即保留在当前执行上下文，并持久化到**当前用户**。不把真实值放进命令历史、调试输出或 Git 文件。macOS/Linux 使用主流程中的 shell 启动文件方式；更新时只替换 `kr_skills_api_key`，保留其他配置。

Windows PowerShell 模板（`$response` 为已解析的申请接口响应对象；不是要求用户粘贴真实 Key）：

```powershell
if ($response.code -ne 0 -or [string]::IsNullOrWhiteSpace($response.data.apiKey)) {
    throw '申请 API Key 失败或响应缺少 data.apiKey'
}
$key = [string]$response.data.apiKey
[Environment]::SetEnvironmentVariable('kr_skills_api_key', $key, 'Process')
[Environment]::SetEnvironmentVariable('kr_skills_api_key', $key, 'User')
# 不输出 $key；后续 HTTP 请求在当前上下文使用 $key。
```

若 Agent 通过子进程执行持久化命令，子进程不能修改父 Agent 的环境；Agent 仍需保留内存中的 Key。已启动的其他应用应重新打开。任一持久化步骤失败需明确说明，不能声称配置成功；本次仍可用内存中的 Key 继续扫码和查询。
