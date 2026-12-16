# 安全约定

原则：**默认不信任输入、默认最小权限、默认密钥不进代码**。
检查脚本只能发现一部分，下面每一条都要在代码里落实。

## 认证与授权

- 密码用 `bcrypt`（cost 12）或 `argon2id`；绝不存明文/MD5/SHA1
- JWT：access 短（15m），refresh 可撤销（Redis 白名单）并轮换
- Cookie：`httpOnly` + `secure` + `sameSite=lax/strict`，`path` 限定
- 每个受保护接口都要校验**资源归属**，不能只看"已登录"
- 角色权限在服务端判断，前端隐藏按钮只是体验

```ts
if (order.userId !== req.user.sub && req.user.role !== 'admin') {
  throw new AppError(403, '无权访问该订单');
}
```

## 输入与输出

- 所有入参校验类型/长度/枚举（Zod / class-validator / Pydantic）
- SQL 一律参数化或走 ORM；禁止模板字符串拼 SQL
- 富文本输出用白名单清洗（DOMPurify），不要直接 `dangerouslySetInnerHTML`
- 文件上传校验 MIME + 扩展名 + magic number，重命名存储，禁止路径穿越
- 用户可控的 URL 要做 SSRF 防护：禁止内网 IP、只允许 http/https、限制重定向

## 密钥管理

- 全部来自环境变量，启动时校验：

```ts
const REQUIRED = ['DATABASE_URL', 'JWT_SECRET', 'REDIS_URL'];
const missing = REQUIRED.filter((key) => !process.env[key]);
if (missing.length) throw new Error(`缺少环境变量: ${missing.join(', ')}`);
```

- `.env` 在 `.gitignore`；仓库里只放 `.env.example`
- 泄露过的密钥必须轮换，删 commit 不够
- 生产密钥用平台 secret / KMS，不写进镜像

## Web 常见漏洞（OWASP Top 10）

| 风险 | 防护 |
|---|---|
| 注入 | 参数化查询、ORM、输入校验 |
| 失效认证 | 短 token、可撤销、登录限流、MFA（敏感系统） |
| 越权 | 资源级校验、默认拒绝 |
| XSS | 输出转义、CSP、富文本白名单 |
| CSRF | SameSite Cookie + CSRF Token（跨站表单场景） |
| SSRF | URL 白名单、禁内网、限制重定向 |
| 敏感信息泄露 | 错误不返回堆栈、日志脱敏、HTTPS |
| 不安全反序列化 | 不反序列化不可信数据，优先 JSON + schema |
| 依赖漏洞 | `npm audit` / `pip-audit` 进 CI，高危阻断 |
| 日志与监控不足 | 记录认证/权限/资金操作，异常告警 |

## 限流与防刷

- 登录、注册、发短信、下单：按 IP + 账号双维度限流
- 验证码 5 分钟过期、一次性、错误次数上限
- 支付/退款回调：验签 + 幂等 + 金额校验（以服务端订单为准）

## 日志

- 记录：登录成功/失败、权限拒绝、资金变更、管理操作
- 不记录：密码、token、完整身份证/银行卡、密钥
- 日志里带 `requestId`，方便串起一次请求

## 上线前安全检查

```bash
node "$SKILL_DIR/scripts/security-check.mjs"
node "$SKILL_DIR/scripts/git-check.mjs"
```

三项必过：无硬编码密钥、`.env` 未被跟踪、无 high/critical 依赖漏洞。
