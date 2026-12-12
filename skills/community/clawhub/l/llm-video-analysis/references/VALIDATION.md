# 0.3.1 注册引导与充值恢复验收

解包后的 WorkBuddy 客户端连接测试 API，分别在云端分析和本地预处理模式验证了以下两条路径。测试使用独立的 PostgreSQL 17、签名测试身份和离线微信支付渠道。订单创建、支付通知验签、积分入账、网站任务重试接口以及 Worker 的扣费和状态更新均使用项目实际实现。

- **受理前余额为零**。原提交被拒，数据库中任务数为零。充值到账并读回余额后，同一账号使用原参数和原幂等键提交，产生一个任务。
- **受理后在扣费时余额不足**。测试账号有 100 积分，60.001 秒的视频需 200 积分。任务进入 FAILED，客户端提供充值和原任务链接。充值 200 积分后任务仍为 FAILED。通过网站的「重新运行」接口确认重跑，原任务 ID 进入 QUEUED。预处理最终达到 MATERIALS_READY，云端分析进入 TRANSCRIBING。重复支付通知、重试请求和 Worker 扣费后，账本中各有一笔充值、一笔扣费。

登录检查覆盖首次使用时的注册和邮箱验证提示、授权超时后的新一轮 PKCE 登录。本版测试使用测试身份和素材记录。真实邮箱收件、微信实付和商店安装需在各自环境另行验证。

# 0.3.0 · 本地预处理与桌面视觉验收

在隔离的 PostgreSQL 17 上，以测试账户和虚拟积分提交新链接。签名测试 JWT 经过 API 的实际鉴权，已解包的开发客户端从本机测试服务查询单价、提交、轮询、下载签名素材并按版本读取两阶段模板。测试使用本机存储响应和模拟消息发送，媒体步骤复用指定视频已有的真实拼图。另用合成 MP4 运行实际 FFmpeg 提取流程并校验帧索引和 JPEG。测试价格仅供验算。

WorkBuddy 桌面会话实际读取了该 16.043 秒视频的两张拼图，覆盖 20 个抽样帧。盲测命中了 6.0 秒的绿色徽标与 14.0 秒的人物手持设备，首次将深色字标误读为白色。报告初稿还将帧序号误作秒数。开发包据此增加段落引用校验，要求帧号、时间、观察与段落范围一致。实机修订留下 18 条观察，六个原片段落均有帧号和秒值。原片分析与创意草稿分别通过随包校验。语义准确性仍需看原图复核。本次开发包在授权工作区解包验证；未覆盖正式商店安装、新版 Windows 桌面或生产定价。

# 0.2.0 local draft validation

Local checks use an isolated PostgreSQL 17 database, a fixture identity, and a loopback storage fixture. The extracted development ZIP fetched the signed frame index and contact sheet through its CLI, obtained both revision-bound instructions, preserved drafts on a second prepare, and accepted the two repository golden reports using its packaged validator. These tests exercise the client and API; the golden reports were supplied as test inputs. Visual generation in WorkBuddy, native credential access for this version, production traffic and marketplace installation are separate acceptance steps.

# Historical development package validation

The 0.1.1 checks below are historical evidence only; they do not establish host, production or marketplace validation for later builds.

Date: 2026-10-09. Package version: 0.1.1. This is a development archive, with an explicitly marked development author. The scoped validation build targets the verified existing HTTPS SaaS origin https://ai.czrw.com.cn; developmentOnly=true does not authorize publication or any charge. Local CI may build a loopback variant from the same sources. A configured service must enable its dedicated Keycloak client and WORKBUDDY_ENABLED before browser login.

| Check | Evidence and limits |
|---|---|
| Client tests | 139 pytest cases passed locally on Intel macOS/Python 3.12. They include mock issuer plus real 127.0.0.1 /oauth/callback listener, PKCE/state/nonce/signature/issuer/audience, durable submission keys, cross-process refresh locks, account-switch interleavings, bounded retries including proxy HTML errors, report pagination/version/partial delivery, explicit UTF-8 file I/O and Chinese state recovery, and package validation. The 39 new regressions cover actual SDK/CLI safe business-error handling with MockTransport, fixed local action URLs, condition validation and retention across 401/503/transport retries, account changes and logged-out submission. They do not establish production rejection or Windows host execution |
| Credit recovery tooling | 31 recovery-protocol tests and 21 production-adapter boundary tests passed; the entire development suite has 191 cases. These cover durable original request bindings, equal compensation after failures/restarts, uncertain response reconciliation, legitimate concurrent credits, ledger/audit proofs, protected private checkpoint output, trusted browser destinations and read-only CLI/SQL paths. The tooling is deliberately excluded from the ZIP. These tests do not prove any production debit or refund |
| Static checks | Ruff check/format and mypy strict pass; mypy --platform win32 also passes |
| Security locks | Runtime requirements.lock pins HTTPX 0.28.1, PyJWT 2.15.1, keyring 25.7.0, cryptography 50.0.2; source-build Python dependencies are pinned and hashed in build-requirements.lock. No dependency versions or lock artifacts changed for 0.1.1; uv lock --check passed. The earlier 0.1.0 audit reported zero known vulnerabilities for the 16 host runtime dependencies and four build dependencies; that historical scan is not a fresh vulnerability assessment |
| ARM macOS wheels | All 16 active Python 3.12 dependencies were downloaded using --require-hashes --only-binary for macosx_12_0_arm64; cryptography resolves to the upstream macosx_11_0_arm64 abi3 wheel. This proves wheel availability, not execution on ARM hardware |
| Windows x64 wheels | All 17 active Python 3.12 dependencies were downloaded using --require-hashes --only-binary for win_amd64. This proves wheel availability, not Windows credential-store or desktop execution |
| Intel macOS bootstrap | Historical 0.1.0 evidence: passed an actual extracted archive installation with --allow-source-build in a fresh private venv on macOS 15.7.9 x86_64 / Python 3.12.8, using existing Rust 1.93.1 and Apple Clang 17.0.0. Both build and runtime installs require hashes; cryptography 50.0.2 was compiled from the hashed upstream source. Bootstrap and dependency locks are unchanged in 0.1.1; a new source compilation was not repeated. No system toolchain was installed |
| Offline doctor | Historical 0.1.0 bootstrap-interpreter check passed for the locked runtime and explicit macOS Keyring. The 0.1.1 extracted archive is checked separately with the already installed locked Python 3.12 runtime. credentialAccessChecked=false and networkChecked=false; doctor does not read/write credentials or contact the API |
| Archive | Deterministic allowlisted single llm-video-analysis root, safe YAML/version metadata, local reference targets, actual five-route OpenAPI extraction, SHA-256 sidecar and per-file manifest; tests prove placeholder author/domain rejection |
| Server contract | 57 related API tests passed, including 24 actual isolated PostgreSQL 17 integration cases. New cases prove matching zero returns the existing insufficient-credit rejection, a concurrent committed credit increase returns 412 without a new media/job/step/outbox/receipt/charge, and accepted receipt replay precedes both balance conditions and new policy checks. These checks use disposable fixture identities, not production accounts |

No real account login, native credential read/write, paid cloud analysis, WorkBuddy installation, marketplace upload/review, production deployment, or Windows/ARM host execution occurred in these 0.1.1 package checks. Earlier SaaS production validation is separate evidence for the previous revision, not proof of the new exception behavior. WorkBuddy runtime settings are not treated as a guarantee that importing a Skill prepares dependencies. Doctor intentionally does not contact the API or access stored credentials.

The certifi transitive dependency uses MPL-2.0; the repository's production/public license review remains required. The archive contains source and hash locks rather than copied dependency wheels. A public release also requires an actual verified author and public HTTPS origin, TLS/Keycloak/API deployment verification, authorized OS-store tests, and a WorkBuddy test session. Local test success does not establish those boundaries.
