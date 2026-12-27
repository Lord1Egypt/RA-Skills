/**
 * 脚本元数据：单一事实源
 *
 * 为什么要有这个文件：脚本的身份信息（属于哪组、干什么、要不要服务、写不写文件）
 * 原来散落在 SKILL.md 的表格、doctor 的 CHECKS、README 的清单里，三处各写一遍，
 * 改一处忘两处是必然的。现在只在这里定义，list.mjs 与 doctor 都从这里读。
 *
 * 字段说明：
 *   file     脚本文件名（不含路径）
 *   group    分组键，见 GROUPS
 *   purpose  一句话用途（给人看，也给模型选脚本时看）
 *   server   是否需要目标服务已启动
 *   writes   是否会写目标项目的文件（doctor 对这类自动串行，避免并发写冲突）
 *   internal 内部库，不直接调用
 *   dedupe   去重键：同一 key 的检查只允许一个 owner 报结论，防止同一问题被报两次
 */

export const GROUPS = {
  entry: { label: '入口', desc: '体检与交付闭环，先跑这些' },
  exec: { label: '执行', desc: '会真的跑外部命令（构建/测试/服务），不是文本扫描' },
  log: { label: '报错诊断', desc: '读日志与错误输出，不扫源码也不执行命令' },
  source: { label: '源码扫描', desc: '正则启发式扫源码，会误报也会漏报' },
  html: { label: '页面扫描', desc: '需要本地 HTML 或已启动服务' },
  doc: { label: '文档与仓库', desc: 'README、设计文档、版本、Git' },
  env: { label: '环境与依赖', desc: '运行时、锁文件、端口、模板' },
  self: { label: '自检', desc: '改脚本后必跑' },
};

export const SCRIPTS = [
  // ---- 内部库（不直接调用） ----
  { file: '_lib.mjs', group: 'self', internal: true, purpose: '共享库：参数解析、报告、HTTP、文件遍历、审计' },
  { file: '_port-parse.mjs', group: 'self', internal: true, purpose: '端口占用解析（跨平台）' },
  { file: '_registry.mjs', group: 'self', internal: true, purpose: '脚本元数据（本文件，单一事实源）' },

  // ---- 入口 ----
  { file: 'doctor.mjs', group: 'entry', purpose: '一键体检：按项目类型选检查项，只读不改业务代码' },
  { file: 'deliver.mjs', group: 'entry', purpose: '交付闭环：体检→归类→结论（SHIPPED/PARTIAL/BLOCKED/NEEDS_INFO）' },
  { file: 'list.mjs', group: 'entry', purpose: '按组列出脚本与用途，选脚本用' },
  { file: 'init-project.mjs', group: 'entry', writes: true, purpose: '生成 .gitignore/.dockerignore/.editorconfig' },
  { file: 'install-hooks.mjs', group: 'entry', writes: true, purpose: '安装 Git pre-commit（doctor --changed）' },

  { file: 'error-triage.mjs', group: 'log', purpose: '报错定位：日志去重归并、根因与修法、未收录错误兜底' },

  // ---- 执行类 ----
  { file: 'build-check.mjs', group: 'exec', writes: true, purpose: '安装/构建/产物/产物泄密' },
  { file: 'dev-verify.mjs', group: 'exec', purpose: '类型/Lint→起服务→探端口/HTTP（默认只读）' },
  { file: 'test-run.mjs', group: 'exec', writes: true, purpose: '识别并执行测试，支持分阶段' },
  { file: 'smoke-test.mjs', group: 'exec', server: true, purpose: '端点可用性（404 判失败）' },
  { file: 'api-smoke.mjs', group: 'exec', server: true, purpose: '批量接口 + Token + OpenAPI 生成' },
  { file: 'perf-check.mjs', group: 'exec', server: true, purpose: '响应时间、首屏资源预算（真实传输字节）' },
  { file: 'lighthouse-basic.mjs', group: 'exec', server: true, purpose: '指标说明；--run 才真跑分' },
  { file: 'bench.mjs', group: 'exec', writes: true, purpose: '生成临时项目测扫描速度' },

  // ---- 源码扫描 ----
  { file: 'security-check.mjs', group: 'source', purpose: '敏感信息粗筛：明文密钥、危险 API、.env 跟踪（非安全审计）' },
  { file: 'code-quality.mjs', group: 'source', purpose: 'debugger/console/TODO/any/超长文件' },
  { file: 'import-graph-check.mjs', group: 'source', purpose: '模块依赖图：悬空相对导入、循环依赖、孤立模块' },
  { file: 'lint-check.mjs', group: 'source', purpose: '编码标准化：BOM/行尾/缩进/行长/严格比较/JSON 格式' },
  { file: 'test-quality-check.mjs', group: 'source', purpose: '测试质量：.only 残留/零断言/固定 sleep/空 catch' },
  { file: 'bundle-leak-check.mjs', group: 'source', purpose: '产物泄漏：密钥/source map/未替换 env/内网地址' },
  { file: 'i18n-check.mjs', group: 'source', purpose: '硬编码中文' },
  { file: 'db-check.mjs', group: 'source', purpose: 'ORM、迁移、危险变更、种子数据' },
  { file: 'config-check.mjs', group: 'source', purpose: 'env 模板、分层、密钥、启动校验' },
  { file: 'docker-check.mjs', group: 'source', purpose: 'Dockerfile 与 compose 检查项' },
  { file: 'ci-check.mjs', group: 'source', purpose: 'CI 是否覆盖安装/检查/测试/构建/缓存' },
  { file: 'ops-check.mjs', group: 'source', purpose: '健康检查、优雅停机、日志、监控、请求 ID' },
  { file: 'cross-browser-check.mjs', group: 'source', purpose: 'browserslist、polyfill、新语法' },
  { file: 'ai-app-check.mjs', group: 'source', purpose: 'AI 应用专项：密钥、流式、超时/重试、分块' },
  { file: 'wechat-miniapp-doctor.mjs', group: 'source', purpose: '小程序配置、分包、体积、域名校验' },
  { file: 'api-contract-check.mjs', group: 'source', purpose: 'OpenAPI 校验 + 跨格式破坏性变更' },

  // ---- 页面扫描 ----
  { file: 'seo-check.mjs', group: 'html', server: false, purpose: 'SEO 标签、抓取配置、SPA 空壳归因' },
  { file: 'accessibility-check.mjs', group: 'html', purpose: 'a11y 初筛；SPA 空壳记未验证而非假通过' },
  { file: 'bundle-analyze.mjs', group: 'html', purpose: '产物分块与分析器配置' },
  { file: 'http-headers-check.mjs', group: 'html', server: true, purpose: '在线响应头：CSP/HSTS/CORS 反射/泄露头/Cookie 标志' },

  // ---- 文档与仓库 ----
  { file: 'readme-check.mjs', group: 'doc', purpose: 'README 完整性（简介/标题/安装为必改）' },
  { file: 'style-check.mjs', group: 'doc', purpose: '文风检查：AI 腔词、模板收尾、破折号密度、占位符残留' },
  { file: 'design-check.mjs', group: 'doc', purpose: '设计说明完整性评分' },
  { file: 'detail-check.mjs', group: 'doc', purpose: '详细设计评分（模块/状态/DDL/错误码/测试矩阵）' },
  { file: 'adr-check.mjs', group: 'doc', purpose: '决策记录完整性（背景/备选/决策/后果/验证）' },
  { file: 'release-check.mjs', group: 'doc', purpose: '版本管理：semver、CHANGELOG、tag、分支' },
  { file: 'git-check.mjs', group: 'doc', purpose: '.gitignore、敏感文件、大文件、提交规范' },

  // ---- 环境与依赖 ----
  { file: 'env-doctor.mjs', group: 'env', purpose: '运行时版本、包管理器、锁文件、磁盘、Git、常用端口' },
  { file: 'dep-doctor.mjs', group: 'env', dedupe: 'dependency-vulns', purpose: '废弃包、锁文件、依赖漏洞（按包管理器选 audit）' },
  { file: 'port-check.mjs', group: 'env', purpose: '端口占用与结束进程' },
  { file: 'env-template.mjs', group: 'env', writes: true, purpose: '.env → .env.example 生成与校验' },

  // ---- 自检 ----
  { file: 'selftest.mjs', group: 'self', purpose: '行为自测（改脚本后必跑）' },
];

export const byFile = (file) => SCRIPTS.find((s) => s.file === file) || null;

export const publicScripts = () => SCRIPTS.filter((s) => !s.internal);

export const groupOf = (file) => {
  const item = byFile(file);
  return item ? item.group : null;
};

export const groupOrder = ['entry', 'log', 'exec', 'source', 'html', 'doc', 'env', 'self'];
