# 交付验收清单

分三段：能跑 → 能交付 → 能上线。每项都要有证据，不靠"应该没问题"。

## 一、能跑（本地）

- [ ] 依赖安装成功，没有未解释的 peer/版本冲突
- [ ] 生产构建通过（`build-check.mjs`）
- [ ] 服务启动成功，端口真实监听（`dev-verify.mjs`）
- [ ] 核心页面/接口可访问，状态码 2xx/3xx（`smoke-test.mjs`）
- [ ] 主要报错已清空：控制台无红色错误、无未处理 Promise
- [ ] 测试通过，或明确说明哪些没测（`test-run.mjs`）

## 二、能交付（给人用）

- [ ] README：环境要求、安装、启动、环境变量、常见问题
- [ ] `.env.example` 与代码实际读取的变量一致（`env-template.mjs --check`）
- [ ] `.env` 未被 Git 跟踪，密钥没有硬编码（`security-check.mjs`、`git-check.mjs`）
- [ ] 无高危依赖漏洞，中危已记录
- [ ] 代码里没有调试残留（`code-quality.mjs --strict`）
- [ ] 产物路径已列出：构建目录、报告、截图
- [ ] 关键流程在干净环境（新 clone / Docker）能跑通

## 三、能上线（生产就绪）

- [ ] 环境变量齐全且已配置到部署平台（不是只在本机）
- [ ] 健康检查端点存在且被编排系统使用（`/health` 返回 200）
- [ ] 日志可定位问题：有请求 id、有错误堆栈、不打印密钥
- [ ] 错误监控接入（Sentry 等），告警有人收
- [ ] 数据库迁移已备份，回滚方案明确
- [ ] 静态资源有缓存策略，HTML 不缓存
- [ ] HTTPS 生效，Secure Cookie 正常
- [ ] 限流/防刷已配置（登录、发短信、下单）
- [ ] 备份与恢复演练过至少一次

## 门禁命令

```bash
node "$SKILL_DIR/scripts/doctor.mjs" --full          # 本地全量（会执行项目构建/测试脚本）
node "$SKILL_DIR/scripts/doctor.mjs" --with-server   # 服务起来后
```

阻塞项为 0 再交付；建议项按风险排期。

## 产物目录约定

按当前环境的约定输出产物（例如 `./artifacts/`、CI 的 `dist/`、平台的输出目录）。
回复中必须列出**具体路径**，不能只说"截图已生成"。

| 产物 | 建议命名 |
|---|---|
| 构建产物 | `dist/`、`.next/` |
| 体检报告 | `artifacts/doctor-<date>.json` |
| 测试报告 | `artifacts/test-report.html` |
| 性能/SEO | `artifacts/lighthouse-<date>.html` |
| 截图 | `artifacts/screenshots/<page>.png` |
