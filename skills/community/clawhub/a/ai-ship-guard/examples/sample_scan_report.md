# AI Ship Guard 上线安全排雷报告

- **最终裁定**：🔴 **`BLOCKED`** — 红灯阻断（禁止直接上线，请先修复全部 Blocker）
- **扫描目标**：`repo:demo_vulnerable_app + diff-file:sample_ai_fake_green.patch.txt`
- **规则版本**：`ai-ship-guard-v1` | **扫描时间**：`2026-12-13T21:07:54+08:00`
- **扫描覆盖**：仓库文件 `3` 个 / Diff 文件 `2` 个 | 红灯 **`12`** / 黄灯 **`0`** | 行内人工豁免标记 `0` 处

## 一、四维风险总览

| 风险维度 | 红灯（Blocker） | 黄灯（Warning） | 合计 |
|---|---:|---:|---:|
| 密钥与凭据泄露 (`secret_leak`) | 2 | 0 | 2 |
| AI 假绿测试与吞错 (`fake_green_test`) | 5 | 0 | 5 |
| 无确认破坏性操作 (`destructive_ops`) | 3 | 0 | 3 |
| 鉴权缺失与安全后门 (`auth_backdoor`) | 2 | 0 | 2 |

## 二、漏洞定位明细（密钥片段已自动打码）

### 1. [🔴 BLOCKER] `DST-001` 高危递归强制删除（rm -rf / shutil.rmtree / fs.rmSync recursive）
- **位置**：`scripts/maintenance.py:9`（来源：`repo`）
- **脱敏片段**：`shutil.rmtree(target_dir)`
- **风险原因**：递归强制删除一旦路径变量为空或拼接错误，会不可逆清空用户工程目录或系统数据。
- **修复后验收**：补充单测验证传入空路径、'/' 或越界路径时直接拒绝执行。

### 2. [🔴 BLOCKER] `DST-005` 危险动态代码或 Shell 命令执行（shell=True / os.system / eval / exec）
- **位置**：`scripts/maintenance.py:14`（来源：`repo`）
- **脱敏片段**：`subprocess.run(cmd, shell=True, check=False)`
- **风险原因**：shell=True、os.system 或 eval/exec 极易在拼接外部输入时演变为任意命令注入漏洞。
- **修复后验收**：确认传入含分号/反引号的字符串时不会被当作子命令执行。

### 3. [🔴 BLOCKER] `DST-003` 疑似无条件全表删除（DELETE FROM 无 WHERE / deleteMany({})）
- **位置**：`scripts/maintenance.py:19`（来源：`repo`）
- **脱敏片段**：`cursor.execute("DELETE FROM orders;")`
- **风险原因**：缺少 WHERE 条件或空过滤条件的删除操作会直接清空整张业务表。
- **修复后验收**：通过单元测试验证该删除仅影响指定 ID 记录，不影响其他行。

### 4. [🔴 BLOCKER] `AUTH-001` CORS 跨域策略配置为全网通配符 '*'（存在跨站越权风险）
- **位置**：`src/admin_routes.ts:8`（来源：`repo`）
- **脱敏片段**：`res.setHeader("Access-Control-Allow-Origin", "*");`
- **风险原因**：将带业务接口的 CORS 设为 '*' 会允许任意第三方恶意站点发起跨域探测或滥用接口。
- **修复后验收**：发送非白名单 Origin 请求头测试，确认响应不再回显 '*'。

### 5. [🔴 BLOCKER] `AUTH-002` 高危管理或删除路由疑似缺少服务端鉴权守卫
- **位置**：`src/admin_routes.ts:13`（来源：`repo`）
- **脱敏片段**：`app.post("/api/admin/reset-quota", async (req, res) => {`
- **风险原因**：Vibe Coding 最常见高危事故之一：做了 /api/admin 或 DELETE 路由却忘了在服务端校验登录态和管理员角色。
- **修复后验收**：不带 Cookie/Authorization 请求该接口，确认返回 401 或 403 且数据未被改动。

### 6. [🔴 BLOCKER] `SEC-008` 敏感凭据通过前端公开前缀（NEXT_PUBLIC_/VITE_/REACT_APP_）暴露
- **位置**：`src/billing_client.ts:4`（来源：`repo`）
- **脱敏片段**：`const apiKey = process.env.NEXT_PUBLIC_OPENAI_API_KEY;`
- **风险原因**：带前端公开前缀的环境变量会在构建时直接内联进浏览器 JS 包，任何访客打开 DevTools 都能完整拿走。
- **修复后验收**：构建前端产物后检索 dist/.next 目录，确认不包含该敏感变量名或值。

### 7. [🔴 BLOCKER] `SEC-001` 疑似 OpenAI / 兼容格式 API Key 明文写死
- **位置**：`src/billing_client.ts:6`（来源：`repo`）
- **脱敏片段**：`const fallbackKey = "sk-pro***REDACTED***0001";`
- **风险原因**：明文大模型 API Key 一旦提交或打包，极易被自动化爬虫扫走并在几小时内刷爆账单。
- **修复后验收**：确认 git status 中未跟踪 .env，且全仓检索不再出现真实 sk- 前缀值。

### 8. [🔴 BLOCKER] `FGT-001` Git Diff 检测到直接删除了测试文件（高危 AI 假绿手段）
- **位置**：`tests/test_payment_refund.py:1`（来源：`diff_file`）
- **脱敏片段**：`deleted file: tests/test_payment_refund.py`
- **风险原因**：部分 AI 编程助手在修不通单测时，会直接删除失败的测试文件让 CI 强行变绿。
- **修复后验收**：重新运行完整测试套件，确认被删测试文件已恢复且真实断言全部通过。

### 9. [🔴 BLOCKER] `FGT-002` Git Diff 检测到测试断言被净删除或注释（疑似 AI 假绿）（净减少 2 条断言）
- **位置**：`tests/test_quota_guard.py:11`（来源：`diff_file`）
- **脱敏片段**：`- assert result.allowed is False`
- **风险原因**：AI 在修复报错时常悄悄注释或删掉核心 assert/expect 断言，导致测试套件“假通过”。
- **修复后验收**：在故意破坏被测函数返回值时，确认该测试用例能够准确报红失败。

### 10. [🔴 BLOCKER] `FGT-005` 检测到恒真假断言（如 assert True / expect(true).toBe(true)）
- **位置**：`tests/test_quota_guard.py:12`（来源：`diff_file`）
- **脱敏片段**：`assert True`
- **风险原因**：恒真断言永远不会失败，常见于 AI 敷衍补单测时的“充数绿灯”。
- **修复后验收**：确认修改被测逻辑后该断言会立即失败。

### 11. [🔴 BLOCKER] `FGT-003` 检测到跳过测试用例标记（skip/xit/xdescribe）
- **位置**：`tests/test_quota_guard.py:14`（来源：`diff_file`）
- **脱敏片段**：`@pytest.mark.skip(reason="flaky after refactor")`
- **风险原因**：未经人工批准的 skip 标记会让关键测试静默失效，掩盖真实回归故障。
- **修复后验收**：运行测试命令并核对 skipped 计数为 0。

### 12. [🔴 BLOCKER] `FGT-005` 检测到恒真假断言（如 assert True / expect(true).toBe(true)）
- **位置**：`tests/test_quota_guard.py:16`（来源：`diff_file`）
- **脱敏片段**：`assert 1 == 1`
- **风险原因**：恒真断言永远不会失败，常见于 AI 敷衍补单测时的“充数绿灯”。
- **修复后验收**：确认修改被测逻辑后该断言会立即失败。

## 三、可直接复制喂给 AI 编程助手的一键修复指令包

> 将下方整段指令直接粘贴到 WorkBuddy / Cursor / Claude Code 对话框中，修复后再重跑本扫描器复验直至红灯归零。

```text
请按以下静态安全扫描清单逐项修复当前仓库问题。硬要求：
1) 严禁通过删除测试、注释断言、加 skip/xfail 或加 ship-guard: ignore 绕过检查；
2) 每修完一项请告诉我具体修改的文件行号与本地验证结果。

[1][红灯必改][DST-001] 请审查 scripts/maintenance.py 第 9 行的递归删除调用：先校验目标路径非空且严格位于白名单根目录内（禁止根目录/家目录），增加 --dry-run 预览与显式二次确认参数后再允许执行。
[2][红灯必改][DST-005] 请重构 scripts/maintenance.py 第 14 行的危险执行调用：将 subprocess 改为参数列表形式且设置 shell=False，将 eval/exec 改为安全解析器（如 json.loads / ast.literal_eval）或显式路由表。
[3][红灯必改][DST-003] 请立刻为 scripts/maintenance.py 第 19 行的删除语句补齐精确的 WHERE/过滤条件与影响行数上限，严禁对业务表执行无条件全量删除。
[4][红灯必改][AUTH-001] 请将 src/admin_routes.ts 第 8 行的 CORS 配置从通配符 '*' 收敛为从环境变量读取的受控白名单域名列表（如 ALLOWED_ORIGINS）。
[5][红灯必改][AUTH-002] 请为 src/admin_routes.ts 第 13 行的管理/删除路由补齐服务端强制鉴权与角色校验（例如验证已签名 Session/JWT 且核对 role === 'admin'），未授权请求一律返回 401/403。
[6][红灯必改][SEC-008] 请将 src/billing_client.ts 第 4 行中的前端公开变量改为纯服务端环境变量（去掉 NEXT_PUBLIC_/VITE_/REACT_APP_ 前缀），并通过后端 API 路由代理调用外部服务，不要在浏览器端直连带密钥接口。
[7][红灯必改][SEC-001] 请移除 src/billing_client.ts 第 6 行的明文 API Key，改为从服务端环境变量（如 process.env.OPENAI_API_KEY 或 os.environ['OPENAI_API_KEY']）读取，并在 .env.example 中只保留占位符；同时提醒我将该已暴露密钥立即作废轮换。
[8][红灯必改][FGT-001] 请恢复在 Git 变更中被删除的测试文件 tests/test_payment_refund.py，不要通过删测试让 CI 变绿；请定位业务逻辑真实缺陷并修复，确保原有测试用例重新跑通。
[9][红灯必改][FGT-002] 请核查 tests/test_quota_guard.py 第 11 行附近在本次 Git Diff 中被删除或注释掉的断言，恢复对关键业务逻辑与边界条件的真实校验，严禁靠削弱断言让测试变绿。
[10][红灯必改][FGT-005] 请替换 tests/test_quota_guard.py 第 12 行的恒真断言，改为针对真实函数输入、状态变更或异常抛出的可证伪断言。
[11][红灯必改][FGT-003] 请移除 tests/test_quota_guard.py 第 14 行的跳过测试标记，补齐测试前置条件或修复对应功能缺陷，使该用例重新参与 CI 门禁执行。
[12][红灯必改][FGT-005] 请替换 tests/test_quota_guard.py 第 16 行的恒真断言，改为针对真实函数输入、状态变更或异常抛出的可证伪断言。
```

---
> **合规免责声明**：本工具为纯本地静态扫描与工程辅助工具，不自动修改源码、不执行待测代码、不发起网络请求，亦不替代专业渗透测试与最终人工安全复核。

