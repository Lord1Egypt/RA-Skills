#!/usr/bin/env node
/**
 * 报错定位：把一段日志归并成「几种问题、各在哪行、先修哪个」
 *
 * 为什么单独做一个脚本：error-cheatsheet.md 是一张静态速查表。几百行日志里同一个
 * 错误会重复十几遍，人工翻表既慢又容易盯错行。这个脚本做三件事——
 * 1) 归并：同一类错误合成一条，给出出现次数与首次出现的行号；
 * 2) 归因：按规则表给出根因、修法、可直接执行的命令；
 * 3) 兜底：规则表没收录的错误照样列出来，不装作没看见。
 *
 * 用法:
 *   node error-triage.mjs --log build.log          # 指定日志文件
 *   node error-triage.mjs build.log                # 同上（位置参数）
 *   npm run build 2>&1 | node error-triage.mjs --stdin
 *   node error-triage.mjs                          # 自动找 yarn-error.log / npm-debug.log / pnpm-debug.log
 *   node error-triage.mjs --log build.log --top 3  # 只看最早出现的 3 种
 *   node error-triage.mjs --log build.log --all    # 警告类也逐条列出
 *
 * 说明：只读文本，不执行任何命令；输出里的密钥会被打码。规则表是启发式的，
 * 没命中的错误列在「未收录」里，需要人工判断——未命中不等于没有错误。
 * 管道输入必须显式写 --stdin：不加这个开关时脚本绝不读标准输入，
 * 否则被 doctor 之类的父进程调用时会卡在等待输入上。
 */
import fs from 'node:fs';
import path from 'node:path';
import { args, flag, hasFlag, JSON_OUT, stripEmoji, c } from './_lib.mjs';

/* ------------------------------------------------------------------ *
 * 规则表
 * ------------------------------------------------------------------ *
 * 字段：
 *   id       稳定标识，写进 JSON，文档与测试靠它引用
 *   re       对单行（已去掉 ANSI 颜色码）匹配；表内靠前的优先
 *   title    一句话结论
 *   cause    根因
 *   fix      怎么修
 *   cmd      可直接执行的命令（$SKILL_DIR 换成本技能所在目录）
 *   script   本技能里可以接着用的脚本
 *   level    error（默认）/ warn（警告类，默认折叠成一行计数）
 *   kind     cause（默认）/ result（失败结果行，说明「失败了」，不是原因）
 *   key      用第几个捕获分组归并（默认用全部分组）
 *   sample   一条必须命中本规则的原始日志行，selftest 逐条验证
 */

/* 按错误码细分的三张表。只写有把握的码，其余落到该规则的通用结论。 */
const TS_CODES = {
  2304: ['标识符未定义', '变量或函数没 import，或者名字拼错', '按提示名搜索定义处，补 import 或改正拼写'],
  2305: ['导出名不存在', 'import 的名字与对方模块的导出对不上，或者它是默认导出', '打开对方模块看导出名；默认导出不要加花括号'],
  2307: ['找不到模块', '依赖没装、相对路径写错（区分大小写），或者它没有类型声明', '确认包已安装、路径大小写正确；纯 JS 包补类型声明或装 @types/xxx'],
  2322: ['赋值类型不符', '等号右边的类型装不进左边声明的类型', '看报错里列出的两个类型，改实现或改声明'],
  2339: ['属性不存在', '类型定义落后于实现，或者对象可能为空', '确认属性名；可能为空时先判空；第三方包升级到带该字段的版本'],
  2345: ['实参类型不符', '传参的类型与函数签名不一致', '按签名改实参类型，或在调用处做显式转换'],
  2551: ['访问了私有成员', '在类外部访问了 private 或 protected 成员', '改用公开方法，或者把成员改为 public'],
  2554: ['参数个数不符', '调用时传的参数个数与函数签名不一致', '按签名补齐或去掉参数'],
  2531: ['对象可能为 null', '开启严格空值检查后，可为空的值必须先判空', '在使用前加判空分支，或用可选链并处理兜底值'],
  2532: ['对象可能为 undefined', '开启严格空值检查后，可能缺失的值必须先判断', '在使用前加判断，或用可选链并处理兜底值'],
  7006: ['参数缺类型注解', '严格模式下不能让参数隐式变成 any', '给参数补类型注解'],
  7016: ['缺少类型声明', '用了没有自带类型的 JS 包', '安装 @types/包名；没有时在源码目录下写模块声明文件'],
  1259: ['默认导入受限', '没有开启 esModuleInterop 时不能默认导入 CommonJS 模块', '在 tsconfig 的 compilerOptions 里打开 esModuleInterop'],
};

const RUST_CODES = {
  E0277: ['trait 未实现', '这个类型没有实现被要求的 trait', '按提示给类型实现该 trait，或换成已实现的类型'],
  E0308: ['类型不匹配', '表达式类型与期望类型不一致', '对照提示里的两个类型，改实现或做显式转换'],
  E0382: ['值已被移动', '所有权已经转移的值又被使用', '改为借用，或在移动前 clone 一份'],
  E0432: ['导入路径无效', 'use 的路径不存在，或者依赖没在 Cargo.toml 里声明', '核对路径与可见性；缺依赖时执行 cargo add 包名'],
  E0433: ['名称解析失败', '用到的 crate、模块或类型名未声明', '补 use 声明，或在 Cargo.toml 加依赖'],
  E0502: ['可变借用冲突', '同一数据同时存在可变借用与不可变借用', '缩短借用的作用域，或在进入循环前先取出需要的值'],
  E0599: ['方法不存在', '类型上没有这个方法，或者需要先引入对应的 trait', '核对方法名；来自 trait 时补上对应的 use 声明'],
};

const PRISMA_CODES = {
  P1000: ['数据库认证失败', '连接串里的账号、密码或权限不对', '核对连接串里的账号密码，确认该账号对库有访问权限'],
  P1001: ['连不上数据库', '数据库没启动、地址或端口不对，或者容器内用了 localhost', '确认数据库在运行；容器内要用服务名而不是 localhost'],
  P1002: ['连接数据库超时', '网络不通，或者数据库负载过高', '检查网络、防火墙与数据库连接数'],
  P2002: ['唯一约束冲突', '写入了已存在的唯一键值', '先查再写，或者改用 upsert；把它转成业务层的「已存在」提示'],
  P2021: ['表不存在', '迁移没有执行，或者连接到了错误的库', '执行 prisma migrate deploy；核对连接串指向的库'],
  P2022: ['字段不存在', 'schema 改了但迁移没跑，或者连接到了旧库', '生成并执行迁移，确认连接的是同一个库'],
};

/* 多段正则用数组拼：拆成一行一段，读得出哪一段对应哪种报错写法 */
const any = (...parts) => new RegExp(parts.join('|'));
/* 规则工厂：把默认值补齐，表里每行只写有信息量的字段 */
const rule = (id, re, title, cause, fix, extra = {}) => ({
  id, re, title, cause, fix, level: 'error', kind: 'cause', ...extra,
});
/* 按错误码查表的规则：resolve 负责把码翻译成结论 */
const byCode = (table, generic) => (m) => {
  const code = String(m[1] || '');
  const found = Object.entries(table).find(([k]) => code.includes(k));  const [title, cause, fix] = found ? found[1] : generic;
  return { title: ("" + (title) + "（" + (m[1]) + "）"), cause, fix };
};

const RULES = [
  /* ---------------- 失败结果行：说明失败了，原因在它上面 ---------------- */
  rule('exit-code',
    any('Command failed with exit code \\d+', 'Exit status [1-9]\\d*', 'exit status [1-9]\\d*',
      'Process completed with exit code \\d+', 'Lifecycle script \x60[^\x60]+\x60 failed with error', 'ELIFECYCLE'),
    '命令以非零退出码结束', '这是失败的结果，不是原因', '往上翻到第一条错误，修它；只看这一行定位不到问题',
    { kind: 'result', sample: 'npm ERR! Lifecycle script \x60build\x60 failed with error:' }),
  rule('test-failed',
    any('(?:^|\\s)FAIL(?:ED)?\\s+[\\w./\\\\\\[\\]-]+(?:[:\\s(]|$)', '^\\s*× .+\\(\\d+(?:\\.\\d+)? ?m?s\\)$',
      'Test Files\\s+\\d+ failed', 'Tests:.*\\d+ failed', '--- FAIL: Test', 'not ok \\d+ -',
      'Tests run: \\d+, Failures: [1-9]', '\\s✕\\s'),
    '有测试用例失败', '这是失败的结果，不是原因', '只重跑失败的那个文件，看断言差异；别全量重跑',
    { kind: 'result', sample: ' FAIL  src/cart.test.ts > 计算总价' }),
  rule('lint-summary', /✖ \d+ problems? \((\d+) errors?, \d+ warnings?\)/,
    'Lint 检查未通过', '这是失败的结果，不是原因', '逐条看上面 error 开头的行',
    { kind: 'result', sample: '✖ 5 problems (3 errors, 2 warnings)' }),
  rule('build-failed',
    any('Failed to compile\\.', 'Build failed with \\d+ errors?:', 'Compilation failed',
      '^\\[ERROR\\] COMPILATION ERROR', '^\\[ERROR\\] Failed to execute goal'),
    '构建失败', '这是失败的结果，不是原因', '看它上面的第一条错误',
    { kind: 'result', sample: 'Failed to compile.' }),
  rule('webpack-heading', /^ERROR in \S+/,
    'webpack 构建报错', '这是错误的标题行，具体原因紧随其后', '看下一行的错误码与说明',
    { kind: 'result', sample: 'ERROR in ./src/index.tsx' }),
  rule('unhandled-rejection', /UnhandledPromiseRejection|unhandledRejection|Unhandled promise rejection/,
    '有未捕获的异步异常', 'async 函数或 Promise 的报错没有被 catch', '看它下面的 reason 行定位异常，在调用处补 try/catch',
    { kind: 'result', sample: '[UnhandledPromiseRejection]' }),
  rule('found-errors', /Found (\d+) errors?|svelte-check found (\d+) errors?/,
    '类型检查报告了错误', '这是失败的结果，不是原因', '类型错误互相独立，逐条修',
    { kind: 'result', sample: 'Found 12 errors in 4 files.' }),

  /* ---------------- 运行环境 ---------------- */
  rule('eaddrinuse', /EADDRINUSE|address already in use|Port \d+ is already in use|Port \d+ was already in use/,
    '端口被占用', '报错里的端口已被其他进程监听，服务起不来', '换端口，或者结束占用端口的进程',
    { cmd: 'node scripts/port-check.mjs 3000  # 先只报告并核对 PID/进程名，确认是本人开发服务后再显式加 --kill', script: 'port-check.mjs',
      sample: 'Error: listen EADDRINUSE: address already in use :::3000' }),
  rule('eacces', /EACCES: permission denied/,
    '权限不足', '不要用 sudo 装包；1024 以下端口普通用户不能监听；目录属主可能不对',
    '低端口改用 Nginx 反代；目录属主用 chown 改回当前用户；清掉用 sudo 生成的那份依赖目录',
    { sample: 'Error: listen EACCES: permission denied 0.0.0.0:80' }),
  rule('enospc', /ENOSPC: no space left on device|no space left on device/i,
    '磁盘已满', '磁盘或容器写入层没有剩余空间', '清包管理器缓存和旧镜像；服务器上先查大文件',
    { cmd: 'npm cache clean --force', script: 'env-doctor.mjs',
      sample: 'Error: ENOSPC: no space left on device, write' }),
  rule('enametoolong', /ENAMETOOLONG|Filename too long/,
    '路径过长', 'Windows 默认限制 260 字符路径，深层依赖目录会超限', '执行 git config core.longpaths true，或把仓库移到更短的路径下',
    { sample: 'Error: ENAMETOOLONG: file name too long, open' }),
  rule('enoent', /ENOENT: no such file or directory, (?:open|stat|scandir|mkdir) '([^']+)'/,
    '文件或目录不存在', '路径拼错、大小写不符，或者构建缓存过期（路径里有 .next 时多半是缓存）',
    '核对路径与大小写；路径指向构建缓存时删掉该目录重新构建',
    { sample: "Error: ENOENT: no such file or directory, open '/app/.next/server/app/index.html'" }),

  /* ---------------- 依赖与模块 ---------------- */
  rule('ts-error', /error (TS\d{4}): (.*)/,
    'TypeScript 类型错误', '类型约束没有满足', '按提示的位置与说明修改',
    { resolve: byCode(TS_CODES, ['TypeScript 类型错误', '类型约束没有满足', '按提示的位置与说明修改']),
      key: 1, sample: "src/index.ts(12,5): error TS2322: Type 'string' is not assignable to type 'number'." }),
  rule('err-unknown-ext', /ERR_UNKNOWN_FILE_EXTENSION|Unknown file extension "\.(?:ts|tsx|jsx|vue|mts)"/,
    '直接用 node 运行了 TS 或 JSX 文件', 'node 本身不认识这些扩展名', '改用 tsx、ts-node 或 vite-node 运行',
    { cmd: 'npx tsx@4.19.2 src/index.ts', sample: 'TypeError [ERR_UNKNOWN_FILE_EXTENSION]: Unknown file extension ".ts" for /app/src/index.ts' }),
  rule('esm-cjs',
    any('Cannot use import statement outside a module', 'ERR_REQUIRE_ESM', 'require\\(\\) of ES Module',
      'require is not defined in ES module scope', 'Cannot find package [^ ]+ imported from'),
    'CommonJS 与 ES Module 混用', '文件的模块制式与 package.json 的 type 字段或调用方式不一致',
    '看报错文件所属目录最近的 package.json：改它的 type 字段，或者把这一处改成与制式一致的写法',
    { sample: 'SyntaxError: Cannot use import statement outside a module' }),
  rule('exports-field',
    /ERR_PACKAGE_PATH_NOT_EXPORTED|Package subpath '[^']+' is not defined by "exports"|Missing "\.\/" specifier/,
    '引用了依赖没有导出的路径', '依赖在 package.json 的 exports 字段里限制了可引用的入口',
    '改引它公开的入口；确实需要子路径就换用导出了该路径的版本',
    { sample: 'Error [ERR_PACKAGE_PATH_NOT_EXPORTED]: Package subpath \'./lib/x\' is not defined by "exports" in /app/node_modules/pkg/package.json' }),
  rule('module-not-found', /Cannot find module ['"]([^'"]+)['"]|MODULE_NOT_FOUND/,
    '模块找不到', '依赖没装，或者相对路径写错（Linux 区分大小写）',
    '路径以 . 开头时核对路径与大小写；是包名时重新安装依赖',
    { cmd: 'npm install', sample: "Error: Cannot find module 'express'" }),
  rule('command-not-found',
    any('([\\w@/.-]+): (?:command )?not found', "'[\\w@/.-]+' is not recognized as (?:an internal or external command|the name of a cmdlet)",
      'command not found: [\\w@/.-]+'),
    '命令行工具不可用', '工具没安装、没装进当前项目的依赖，或者不在 PATH 里', '确认它写在 package.json 里并已重新安装；全局工具重新安装',
    { sample: "'vite' is not recognized as an internal or external command, operable program or batch file." }),
  rule('missing-script', /Missing script: "([^"]+)"|Command "([^"]+)" not found/,
    'package.json 里没有这个脚本', '脚本名拼错，或者脚本没有定义', '打开 package.json 的 scripts 核对脚本名',
    { sample: 'npm ERR! Missing script: "biuld"' }),
  rule('heap-oom', /JavaScript heap out of memory|heap limit Allocation failed|Reached heap limit/,
    '构建时内存耗尽', '大项目的构建超出了 node 的默认堆上限', '提高堆上限后再构建；仍然失败就把构建拆开',
    { cmd: 'NODE_OPTIONS=--max-old-space-size=4096 npm run build',
      sample: 'FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory' }),
  rule('openssl-legacy', /ERR_OSSL_EVP_UNSUPPORTED|digital envelope routines::unsupported/i,
    '旧版构建工具与新 Node 不兼容', 'Node 17 起默认不再提供旧的 OpenSSL 算法，webpack 4 及更早的工具链会报这个错',
    '优先升级到 webpack 5；确实改不动时临时打开兼容模式',
    { cmd: 'NODE_OPTIONS=--openssl-legacy-provider npm run build',
      sample: 'Error: error:0308010C:digital envelope routines::unsupported' }),
  rule('babel-syntax', /Support for the experimental syntax '([^']+)' isn't currently enabled/,
    '构建工具不认识这种语法', '用了 Babel 配置没有启用的语法', '按报错里提示的插件名安装并写进 Babel 配置',
    { sample: "Support for the experimental syntax 'decorators-legacy' isn't currently enabled" }),
  rule('missing-loader', /Module parse failed: Unexpected token|You may need an appropriate loader to handle this file type/,
    '缺少文件类型的加载配置', '构建工具不知道怎么处理这种扩展名的文件', '给该扩展名补上对应的 loader 或插件',
    { sample: 'Module parse failed: Unexpected token (5:8)' }),
  rule('bundler-resolve',
    any('Could not resolve "([^"]+)" from', 'Rollup failed to resolve import "?([^"\\s]+)"?',
      'Failed to resolve import "?([^"\\s]+)"?', "Module not found: (?:Error: )?Can't resolve '([^']+)'"),
    '打包器解析不到模块', 'import 路径写错、依赖没装，或者省略了必须写的扩展名',
    '对照报错路径检查文件是否存在、依赖是否安装；相对路径不要漏掉 ./',
    { sample: "Module not found: Error: Can't resolve './carts' in '/app/src'" }),
  rule('esm-interop', /does not provide an export named|is not exported by|No matching export|not exported from/,
    '按错误的名称导入了模块成员', '导入的名字与依赖的导出对不上，或者默认导出、具名导出用反了',
    '打开依赖的入口确认导出方式；默认导出不要加花括号',
    { sample: '"default" is not exported by "node_modules/pkg/dist/index.js", imported by "src/a.ts"' }),

  /* ---------------- 网络 ---------------- */
  rule('dns-failed',
    /getaddrinfo ENOTFOUND|getaddrinfo EAI_AGAIN|ENOTFOUND|EAI_AGAIN|Name or service not known|nodename nor servname provided/,
    '域名解析失败', '域名写错、DNS 不通，或者代理与镜像配置有问题', '核对域名拼写；检查代理、镜像地址与容器内的 DNS 配置',
    { sample: 'Error: getaddrinfo ENOTFOUND registry.npmmirror.com' }),
  rule('tls-invalid',
    any('self[- ]signed certificate', 'unable to verify the first certificate', 'unable to get local issuer certificate',
      'certificate has expired', 'ERR_TLS_CERT_ALTNAME_INVALID', "does not match certificate's altnames", 'SSL routines:'),
    '证书校验失败', '企业代理、私有镜像用了自签证书，或者系统时间不对', '把企业根证书装进信任链；核对系统时间；不建议关闭证书校验',
    { sample: 'Error: self signed certificate in certificate chain' }),
  rule('timeout', /ETIMEDOUT|ESOCKETTIMEDOUT/,
    '连接超时', '对方没有在超时时间内响应：网络不通、防火墙拦截，或者对端服务卡死', '先在同环境里直接访问对方地址确认网络，再查对端服务状态',
    { sample: 'Error: connect ETIMEDOUT 1.2.3.4:443' }),
  rule('econnrefused', /ECONNREFUSED|Connection refused/,
    '本地的依赖服务没有响应', '数据库、Redis 或上游接口没启动，或者地址端口不对',
    '确认依赖服务在运行；容器内要用服务名，不能用 localhost；端口与配置保持一致',
    { cmd: 'node scripts/port-check.mjs 5432', script: 'port-check.mjs',
      sample: 'Error: connect ECONNREFUSED 127.0.0.1:5432' }),
  rule('fetch-failed', /TypeError: fetch failed/,
    '请求没有拿到响应', '这是 node 内置 fetch 的统一包装，真正的原因在它下面的 cause 行', '看紧随其后的 cause 行，按那一行的错误类型处理',
    { sample: 'TypeError: fetch failed' }),

  /* ---------------- 包管理器 ---------------- */
  rule('eresolve', /ERESOLVE|Unable to resolve dependency tree|conflicting peer dependencies/i,
    '依赖版本冲突', '两个包对同一个依赖要求的版本范围没有交集', '把冲突的几个包升级到互相兼容的版本；--legacy-peer-deps 是最后手段',
    { script: 'dep-doctor.mjs', sample: 'npm ERR! ERESOLVE unable to resolve dependency tree' }),
  rule('lockfile-mismatch',
    any('\x60npm ci\x60 can only install packages when your package\\.json and package-lock\\.json',
      'ERR_PNPM_OUTDATED_LOCKFILE', 'lockfile needs to be updated', 'EINTEGRITY', 'integrity checksum failed', 'shasum check failed'),
    '锁文件与清单对不上', 'package.json 改了依赖但没重新生成锁文件，或者包管理器缓存损坏',
    '重新生成锁文件并一起提交；缓存损坏时先清缓存',
    { cmd: 'npm install',
      sample: 'npm ERR! \x60npm ci\x60 can only install packages when your package.json and package-lock.json or npm-shrinkwrap.json are in sync.' }),
  rule('engine-warn', /EBADENGINE/,
    '运行时版本与依赖声明不一致（警告）', '依赖要求的版本范围与本机不同，目前只是警告', '按 wanted 一栏的版本核对运行时，避免上线环境踩到同一个问题',
    { level: 'warn', script: 'env-doctor.mjs',
      sample: 'npm WARN EBADENGINE Unsupported engine: wanted: {"node":">=18"} (current: {"node":"16.20.0","npm":"8.19.4"})' }),
  rule('engine-mismatch', /Unsupported engine|notsup Required|requires npm version \d|requires Node version \d|requires go >= \d/,
    '运行时版本不满足要求', '本机的 Node、npm 或 Go 版本不在依赖要求的范围内', '按报错里 wanted 一栏的版本切换运行时',
    { script: 'env-doctor.mjs', sample: 'npm ERR! notsup Required: {"node":">=18.0.0"}' }),

  /* ---------------- 前端框架 ---------------- */
  rule('sass-error', /SassError: /,
    '样式预处理失败', '变量或 mixin 没定义、括号没闭合，或者 import 的路径不对', '按报错的文件与行号查看样式源码；共享变量要先 import 再使用',
    { sample: 'SassError: Undefined variable.' }),
  rule('tailwind-missing', /PostCSS plugin tailwindcss requires PostCSS 8|tailwindcss\x60 is not a PostCSS plugin|Unknown utility class/i,
    'Tailwind 的工具链没接好', 'Tailwind 与 PostCSS 的版本不配套，或者用了没注册的工具类', '让 Tailwind 与 PostCSS 的版本配套；自定义类名要注册后才会生成',
    { sample: 'Error: PostCSS plugin tailwindcss requires PostCSS 8.' }),
  rule('chunk-outdated', /Failed to fetch dynamically imported module|ChunkLoadError|Loading chunk \d+ failed|Outdated Optimize Dep/,
    '前端代码块加载失败', '发布后旧的代码块文件已被替换，浏览器还在按旧地址取；开发时是依赖预构建缓存过期',
    '发布时保留旧代码块一段时间，并给加载失败加重试或刷新提示；开发时重启开发服务器',
    { sample: 'TypeError: Failed to fetch dynamically imported module: https://example.com/assets/a-9f3c.js' }),
  rule('next-use-client',
    /You're importing a component that needs \w+\. It only works in a Client Component|needs useState\. It only works in a Client Component/,
    '服务端组件里用了客户端能力', '用了 state、事件或浏览器 API 的组件没有标注 "use client"',
    '在该文件第一行加 "use client"；只在事件回调里用到的逻辑拆到子组件里',
    { sample: 'You\'re importing a component that needs useState. It only works in a Client Component but none of its parents are marked with "use client"' }),
  rule('next-suspense', /useSearchParams\(\) should be wrapped in a suspense boundary|Missing Suspense boundary with useSearchParams/,
    '缺少 Suspense 边界', '使用了 useSearchParams 的页面在预渲染时需要 Suspense 包裹', '给使用该 Hook 的部分包一层 Suspense，并给出加载中的占位内容',
    { sample: 'Error: useSearchParams() should be wrapped in a suspense boundary at page "/search"' }),
  rule('next-fn-props', /Event handlers cannot be passed to Client Component props|Functions cannot be passed directly to Client Components/,
    '给客户端组件传了函数', '服务端组件不能把函数当作属性传给客户端组件', '把事件处理移进客户端组件内部；需要共享逻辑时改成传可序列化的参数',
    { sample: 'Error: Event handlers cannot be passed to Client Component props. <button onClick={function onClick} className="x">' }),
  rule('hydration', /Hydration (?:failed|mismatch)|Minified React error #(?:418|423|425)|Hydration failed because/i,
    '首屏渲染结果与客户端不一致', '服务端与浏览器渲染出了不同的内容：随机数、时间、本地存储被用在了渲染阶段',
    '把依赖浏览器环境的计算移进 useEffect；时间与随机数在挂载后再渲染',
    { sample: 'Error: Hydration failed because the initial UI does not match what was rendered on the server.' }),
  rule('hooks-order', /Rendered (?:more|fewer) hooks than|change in the order of Hooks|Rule of Hooks/i,
    'Hook 的调用顺序变了', 'Hook 被放进了条件、循环或提前 return 之后', '把所有 Hook 移到组件顶层，任何分支之前',
    { sample: 'Error: Rendered more hooks than during the previous render.' }),
  rule('invalid-hook-call', /Invalid hook call/,
    'Hook 调用无效', '组件执行时拿到的 React 与调用 Hook 的不是同一份：依赖里有两份 React，或者调用处不在组件内',
    '检查依赖树里是否出现了两个版本的 React；Hook 只能在组件或自定义 Hook 的顶层调用',
    { sample: 'Error: Invalid hook call. Hooks can only be called inside of the body of a function component.' }),
  rule('too-many-rerenders', /Too many re-renders/,
    '渲染过程中反复更新状态', '在渲染阶段直接调用了状态更新，触发了死循环', '把状态更新移到事件处理或 useEffect 里',
    { sample: 'Error: Too many re-renders. React limits the number of renders to prevent an infinite loop.' }),
  rule('update-depth', /Maximum (?:update )?depth exceeded/,
    '状态更新陷入死循环', 'useEffect 里修改了它自己依赖的值', '核对依赖数组，把会触发本次 effect 的值移出依赖，或者改用 ref',
    { sample: 'Warning: Maximum update depth exceeded. This can happen when a component calls setState inside useEffect.' }),
  rule('object-child', /Objects are not valid as a React child/,
    '把对象直接当成内容渲染', 'JSX 里放了一个对象，常见于忘了取字段或直接渲染了整个响应', '渲染对象里的具体字段；列表用 map 展开后再渲染',
    { sample: 'Error: Objects are not valid as a React child (found: object with keys {id, name}).' }),
  rule('ssr-global', /\b(?:window|document|localStorage|navigator|self) is not defined/,
    '服务端渲染时访问了浏览器对象', '这些对象只在浏览器里有，服务端执行时不存在', '把访问放进 useEffect，或者先判断 window 是否存在',
    { sample: 'ReferenceError: window is not defined' }),
  rule('fetch-global', /\bfetch is not defined/,
    '运行时没有内置 fetch', 'Node 版本低于 18，或者运行环境既不是浏览器也不是新版 Node', '升级到 Node 18 以上；无法升级时引入 fetch 的 polyfill 包',
    { sample: 'ReferenceError: fetch is not defined' }),
  rule('list-key', /Each child in a list should have a unique "key" prop/,
    '列表项缺少 key', '这是警告，不阻塞渲染，但会影响列表更新时的正确性', '给 map 出来的最外层元素加稳定的 key',
    { level: 'warn', sample: 'Warning: Each child in a list should have a unique "key" prop.' }),

  /* ---------------- 运行时通用 ---------------- */
  rule('null-read', /Cannot read propert(?:y|ies) of (?:undefined|null)/,
    '读取了空值的属性', '数据还没到位就取字段：接口未返回、查询结果为空、异步还没完成',
    '渲染或取值前先判断是否为空，并给出加载中与空数据的分支',
    { sample: "TypeError: Cannot read properties of undefined (reading 'map')" }),
  rule('bigint-json', /Do not know how to serialize a BigInt/,
    'BigInt 不能转成 JSON', 'JSON.stringify 不支持 BigInt', '序列化前把 BigInt 转成字符串',
    { sample: 'TypeError: Do not know how to serialize a BigInt' }),
  rule('circular-json', /Converting circular structure to JSON/,
    '对象里存在循环引用', '要序列化的对象互相引用，JSON 表达不了', '序列化前只挑需要的字段，或者把循环引用的字段剔除',
    { sample: 'TypeError: Converting circular structure to JSON' }),
  rule('stack-overflow', /Maximum call stack size exceeded|maximum recursion depth exceeded/,
    '递归没有出口', '函数无限递归，或者组件互相渲染形成了环', '检查递归的终止条件；组件互相引用时把其中一方改成 children 传入',
    { sample: 'RangeError: Maximum call stack size exceeded' }),
  rule('uncaught', /Uncaught \w*(?:Error|Exception)[: ]/,
    '有未捕获的异常', '异常冒到了最外层，没有被任何 catch 处理', '看它下面的调用栈，定位到自己代码的第一帧',
    { sample: 'Uncaught RangeError: Invalid array length' }),

  /* ---------------- HTTP 与认证 ---------------- */
  rule('cors',
    any('blocked by CORS policy', "No 'Access-Control-Allow-Origin' header",
      'Cross origin requests are only supported for protocol schemes', 'Access-Control-Allow-(?:Headers|Methods)'),
    '请求被跨域策略拦截', '服务端没有返回跨域许可头，或者预检请求没有放行自定义头与方法',
    '在服务端配置跨域：写明允许的来源、方法与请求头；带 Cookie 时不能用通配符，并且要允许携带凭证',
    { sample: "Access to fetch at 'http://localhost:3000/api' from origin 'http://localhost:5173' has been blocked by CORS policy: No 'Access-Control-Allow-Origin' header is present on the requested resource." }),
  rule('mixed-content', /Mixed Content:|was loaded over HTTPS, but requested an insecure resource/i,
    'HTTPS 页面请求了 HTTP 资源', '浏览器会拦截加密页面里的明文请求', '接口地址改成 HTTPS，或者页面与接口使用同一协议',
    { sample: "Mixed Content: The page at 'https://example.com' was loaded over HTTPS, but requested an insecure resource 'http://api.example.com/x'." }),
  rule('route-missing', /(?:Error: )?Cannot (?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) \/\S*/,
    '接口路径或方法不存在', '路由没有注册、前缀写错，或者请求方法与定义不一致',
    '核对路由注册的路径前缀与请求方法；确认路由文件已被挂载',
    { sample: 'Error: Cannot POST /api/cartss' }),
  rule('http-404', /status code 404|404 \(Not Found\)|404 Not Found|HTTP\/[\d.]+ 404/,
    '接口返回 404', '请求地址不对，或者反向代理没有转发这个路径', '核对接口地址与代理规则；直接请求服务端口确认接口是否存在',
    { script: 'api-smoke.mjs', sample: 'Error: Request failed with status code 404' }),
  rule('http-401', /status code 401|\b401 \(Unauthorized\)|401 Unauthorized|invalid_grant|invalid_token/,
    '认证没有通过', '令牌缺失、已过期，或者没有随请求带上', '重新登录拿新令牌；确认请求头里带了认证信息，且没有过期',
    { sample: 'Error: Request failed with status code 401' }),
  rule('http-403', /status code 403|\b403 \(Forbidden\)|403 Forbidden/,
    '没有访问权限', '身份有效，但这个账号没有被允许访问该资源', '核对账号的角色与权限',
    { sample: 'Error: Request failed with status code 403' }),
  rule('http-5xx',
    any('status code 5\\d\\d', '\\b5\\d\\d (?:Internal Server Error|Bad Gateway|Service Unavailable|Gateway Time-?out)', 'Internal Server Error'),
    '服务端返回 5xx', '原因在服务端：看服务端日志里同一时间点的第一条错误', '拿服务端日志重新定位；网关类错误先确认后端进程是否存活',
    { sample: 'AxiosError: Request failed with status code 500' }),
  rule('http-413', /413 Payload Too Large|PayloadTooLargeError|Request body larger than limits\.body|413 Request Entity Too Large/i,
    '请求体超过大小上限', '上传或提交的内容超过了服务端或反向代理的限制', '按需调大服务端与反向代理的请求体上限；大文件改走分片或对象存储直传',
    { sample: 'PayloadTooLargeError: request entity too large' }),
  rule('http-429', /status code 429|429 Too Many Requests|Too Many Requests|rate_limit_exceeded/,
    '请求被限流', '单位时间内的请求次数超过了对方允许的上限', '降低请求频率并加退避重试；确有需要时向对方申请提高限额',
    { sample: 'HTTPError: 429 Too Many Requests' }),
  rule('jwt-invalid', /jwt expired|JWT expired|TokenExpiredError|[Ii]nvalid signature(?! file)|JsonWebTokenError|jwt malformed|NotBeforeError/,
    '令牌无效或已过期', '令牌过期，签发与校验用的密钥不一致，或者令牌格式被破坏', '过期就刷新令牌；签名错误时确认各环境使用同一份密钥',
    { sample: 'TokenExpiredError: jwt expired' }),
  rule('cookie-samesite', /Cookie [“"]?[\w-]+[”"]? (?:has been rejected|was blocked)|Set-Cookie.*SameSite/i,
    '跨站 Cookie 被浏览器拒绝', '前后端不在同一个站点，Cookie 没有声明跨站可用的属性', 'Cookie 设置 SameSite=None 与 Secure；能用同一主域名就用同主域名',
    { sample: 'Cookie “session” has been rejected because it is cross-site and its “SameSite” attribute is “Lax”.' }),

  /* ---------------- 数据库 ---------------- */
  rule('prisma-error', /\bcode:? ['"]?(P\d{4})['"]?|Error code: (P\d{4})/,
    'Prisma 报错', '数据库访问没有成功', '在 Prisma 文档里查这个错误码',
    { resolve: byCode(PRISMA_CODES, ['Prisma 报错', '数据库访问没有成功', '在 Prisma 文档里查这个错误码']),
      key: 1, script: 'db-check.mjs',
      sample: "PrismaClientKnownRequestError: Invalid \x60prisma.user.create()\x60 invocation, code: 'P2002'," +
        " meta: { cause: 'Unique constraint failed on the fields: (\x60email\x60)' }" }),
  rule('mongo-dup', /E11000 duplicate key error/,
    '写入了重复的唯一键', '这条记录的唯一索引值已经存在', '先查再写，或者给建了唯一索引的字段补上去重逻辑',
    { sample: 'MongoServerError: E11000 duplicate key error collection: app.users index: email_1 dup key: { email: "a@b.c" }' }),
  rule('mongo-auth', /bad auth : authentication failed|MongooseServerSelectionError/,
    'MongoDB 认证或连接失败', '账号密码不对，或者数据库地址不可达', '核对连接串里的账号密码与认证库名；确认数据库在运行',
    { script: 'db-check.mjs', sample: 'MongoServerError: bad auth : authentication failed' }),
  rule('redis-auth', /NOAUTH Authentication required|WRONGPASS|ERR max number of clients reached/,
    'Redis 认证失败或连接数已满', '没有配置 Redis 密码、密码不对，或者连接池把 Redis 的连接数占满了', '在配置里补上 Redis 密码；连接数满时检查是否有连接泄漏',
    { sample: 'ReplyError: NOAUTH Authentication required.' }),
  rule('db-auth', /Access denied for user|password authentication failed|invalid password|Login failed for user|\b28P01\b/,
    '数据库账号或密码错误', '连接串里的账号密码与数据库里的不一致', '核对连接串；确认连接的是哪个环境的数据库',
    { sample: 'error: password authentication failed for user "postgres"' }),
  rule('db-missing', /database "([^"]+)" does not exist|Unknown database '([^']+)'|\b3D000\b/,
    '数据库不存在', '连接串指向的库还没有被创建', '连上实例后创建这个库；云数据库要先在控制台建库',
    { sample: 'error: database "app" does not exist' }),
  rule('jpa-schema', /Schema-validation: (?:missing table|missing column|wrong column type)/,
    '实体与表结构不一致', '实体类改了但表结构没有同步，或者反过来', '生成并执行数据库迁移，让表结构与实体一致',
    { script: 'db-check.mjs', sample: 'org.hibernate.tool.schema.spi.SchemaManagementException: Schema-validation: missing table [users]' }),
  rule('column-missing', /column "([^"]+)" of relation|column "([^"]+)" does not exist|Unknown column '([^']+)'|no such column: (\w+)|SQLSTATE 42703/,
    '字段不存在', '实体或查询里用到的列在表里没有：迁移没跟上，或者实体定义写错了', '补上对应的迁移并执行；确认实体字段名与列名一致',
    { script: 'db-check.mjs', sample: 'error: column "nmae" of relation "users" does not exist' }),
  rule('table-missing', /relation "([^"]+)" does not exist|[Tt]able '[\w.]+' doesn't exist|no such table: (\w+)|SQLSTATE 42P01/,
    '表不存在', '迁移没有执行，或者程序连到了没有建表的库', '执行迁移；确认连接串指向的库与执行迁移的库是同一个',
    { script: 'db-check.mjs', sample: 'error: relation "users" does not exist' }),
  rule('dup-key',
    /duplicate key value violates unique constraint|ER_DUP_ENTRY|Duplicate entry '[^']+' for key|UNIQUE constraint failed|SequelizeUniqueConstraintError|\b23505\b/,
    '违反唯一约束', '写入或更新后的值与已有记录的唯一键重复', '写入前先查重，或者改用 upsert；把它转成业务层的「已存在」提示',
    { sample: 'error: duplicate key value violates unique constraint "users_email_key"' }),
  rule('deadlock', /deadlock detected|\b40P01\b|database is locked|SQLITE_BUSY|ER_LOCK_DEADLOCK/,
    '数据库锁冲突', '两个事务互相等待，或者有事务长时间持有写锁', '让多个事务按相同顺序访问数据；缩短事务；被锁时做有限次重试',
    { sample: 'error: deadlock detected (SQLSTATE 40P01)' }),
  rule('db-connections', /too many connections|remaining connection slots are reserved|ER_CON_COUNT_ERROR/,
    '数据库连接数耗尽', '连接池配置过大，或者有连接用完没有归还', '调小连接池上限；检查异常路径上是否都释放了连接',
    { sample: 'error: remaining connection slots are reserved for non-replication superuser connections' }),

  /* ---------------- Python ---------------- */
  rule('py-import', /ModuleNotFoundError: No module named '([^']+)'|ImportError: cannot import name '([^']+)' from/,
    'Python 依赖缺失或版本不符', '包没有安装、装进了别的解释器环境，或者当前版本里没有这个名字',
    '在当前解释器环境里安装该包；版本不符时按项目锁定的版本安装',
    { cmd: 'pip install -r requirements.txt', sample: "ModuleNotFoundError: No module named 'requests'" }),
  rule('py-syntax', /SyntaxError:|IndentationError:|TabError: inconsistent use of tabs/,
    'Python 语法或缩进错误', '括号没闭合，或者 Tab 与空格混用导致缩进层级错乱', '按报错的行号检查；编辑器统一成一种缩进字符',
    { sample: 'IndentationError: unexpected indent' }),
  rule('py-keyerror', /KeyError: '([^']+)'/,
    '字典里没有这个键', '读取了不存在的键：入参缺字段，或者数据结构变了', '改用 .get 并处理缺失；入参必填时先做校验',
    { sample: "KeyError: 'user'" }),
  rule('py-nonetype',
    /AttributeError: 'NoneType' object has no attribute|TypeError: 'NoneType' object is not (?:subscriptable|iterable|callable)/,
    '对空值继续取属性', '上一步的查询或解析返回了空，没有判断就继续用', '在取属性之前判断结果是否为空，并补上为空时的处理',
    { sample: "AttributeError: 'NoneType' object has no attribute 'name'" }),
  rule('py-signature', /TypeError: \w+\(\) got an unexpected keyword argument|TypeError: \w+\(\) (?:missing|takes) \d+ required? positional/,
    '函数调用与定义不一致', '传了定义里没有的参数，或者必填参数没有传', '打开函数定义核对参数名与个数',
    { sample: "TypeError: get_user() got an unexpected keyword argument 'nmae'" }),
  rule('py-convert', /ValueError: invalid literal for int\(\)|UnicodeDecodeError: /,
    '值无法转换或解码', '字符串的内容不是合法数字，或者文件不是预期的编码', '转换前校验内容；读文件时显式写明编码',
    { sample: "ValueError: invalid literal for int() with base 10: 'abc'" }),
  rule('pydantic-invalid', /pydantic\.[\w.]*ValidationError|\d+ validation error for \w+/,
    '入参不符合数据模型', '请求体的字段名、类型或必填项与模型定义不一致', '按报错里 loc 指向的字段修正入参或模型定义',
    { sample: 'pydantic.error_wrappers.ValidationError: 1 validation error for Item' }),
  rule('django-config', /django\.core\.exceptions\.ImproperlyConfigured/,
    'Django 配置不完整', 'settings 里的配置项缺失或写错，或者应用没有注册', '按报错指出的配置项补齐',
    { sample: 'django.core.exceptions.ImproperlyConfigured: settings.DATABASES is improperly configured. Please supply the ENGINE value.' }),
  rule('django-host', /DisallowedHost|Invalid HTTP_HOST header/,
    '请求的域名不在允许列表里', 'ALLOWED_HOSTS 没有包含当前访问的域名', '把实际的域名加进 ALLOWED_HOSTS',
    { sample: "django.core.exceptions.DisallowedHost: Invalid HTTP_HOST header: 'x.example'. You may need to add 'x.example' to ALLOWED_HOSTS." }),

  /* ---------------- Go / Rust / Java ---------------- */
  rule('go-undefined', /undefined: \x60?[\w./]+\x60?$/,
    'Go 标识符未定义', '没有 import 对应的包，或者名字拼错', '按提示名补 import 或改正拼写',
    { sample: './main.go:8:2: undefined: fmtl' }),
  rule('go-unused', /imported and not used|declared and not used|declared but not used|unused variable/,
    'Go 有未使用的导入或变量', 'Go 把未使用的导入和变量当作编译错误', '删掉没用到的导入与变量',
    { sample: './main.go:4:2: "fmt" imported and not used' }),
  rule('go-type', /cannot use .* as \w+ value|not enough arguments in call to|too many arguments in call to|missing return at end of function/,
    'Go 类型或参数不匹配', '实参与形参的类型或个数不一致，或者有分支没有返回值', '对照函数签名修改调用；补齐所有分支的返回',
    { sample: './main.go:10:14: cannot use name (variable of type string) as int value in argument to foo' }),
  rule('go-sum', /missing go\.sum entry|updates to go\.mod needed/,
    'Go 依赖校验记录缺失', 'go.mod 改了但 go.sum 没有同步', '在模块目录执行 go mod tidy，然后把两个文件一起提交',
    { cmd: 'go mod tidy', sample: 'github.com/x/y@v1.0.0: missing go.sum entry; to add it:' }),
  rule('go-nil', /panic: runtime error: invalid memory address or nil pointer dereference/,
    'Go 空指针解引用', '指针、切片或 map 没有初始化就被使用，或者查询返回了空指针', '使用前判断是否为空；map 与切片要先初始化',
    { sample: 'panic: runtime error: invalid memory address or nil pointer dereference' }),
  rule('rust-error', /error\[(E\d{4})\]: (.*)/,
    'Rust 编译错误', '编译器的类型或所有权检查没有通过', '按提示修改；编译器给出的 help 段通常就是改法',
    { resolve: byCode(RUST_CODES, ['Rust 编译错误', '编译器检查没有通过', '按编译器的 help 提示修改']), key: 1,
      sample: 'error[E0432]: unresolved import \x60foo::bar\x60' }),
  rule('java-symbol', /cannot find symbol|package [\w.]+ does not exist|ClassNotFoundException|NoClassDefFoundError/,
    'Java 类或包找不到', '依赖没有引入构建文件，或者源码没有参与编译', '核对构建文件里的依赖坐标；多模块项目确认模块依赖已声明',
    { sample: '[ERROR] /app/src/main/java/A.java:[5,10] cannot find symbol' }),
  rule('java-bean', /NoSuchBeanDefinitionException|UnsatisfiedDependencyException|required a bean of type/,
    'Spring 找不到需要的 Bean', '类没有注册成 Bean（缺注解或不在扫描范围内），或者它的依赖没有实现', '补上组件注解；确认类在主应用的包扫描范围之内',
    { sample: "org.springframework.beans.factory.NoSuchBeanDefinitionException: No qualifying bean of type 'com.x.Y' available" }),
  rule('java-version',
    /invalid target release|has been compiled by a more recent version of the Java Runtime|UnsupportedClassVersionError|release version \d+ not supported/,
    'JDK 版本不匹配', '编译目标版本高于运行时版本，或者用了当前 JDK 不支持的目标版本', '让编译目标版本与运行环境的 JDK 保持一致',
    { sample: 'Fatal error compiling: invalid target release: 17' }),
  rule('java-config', /Could not resolve placeholder '([^']+)'|Failed to configure a DataSource/,
    'Spring 配置项缺失', '代码引用的配置项在当前环境里没有提供', '在对应环境的配置文件或环境变量里补上这一项',
    { script: 'config-check.mjs', sample: "IllegalArgumentException: Could not resolve placeholder 'db.url' in value \"${db.url}\"" }),
  rule('jar-signature', /Invalid signature file digest for Manifest/,
    '可执行 jar 的签名文件冲突', '把已签名的依赖合并进可执行 jar 时破坏了原签名', '在打包配置里排除依赖里的签名文件',
    { sample: 'java.io.IOException: Invalid signature file digest for Manifest main attributes' }),

  /* ---------------- Git ---------------- */
  rule('merge-conflict', /CONFLICT \(content\): Merge conflict in|Automatic merge failed; fix conflicts/,
    '合并时有冲突', '两个分支改了同一处代码，Git 无法自动合并', '打开冲突文件处理冲突标记后提交；拿不准的冲突找改过这段代码的人确认',
    { sample: 'CONFLICT (content): Merge conflict in src/app.js' }),
  rule('push-rejected', /! \[rejected\].*\(fetch first\)|! \[rejected\].*\(non-fast-forward\)|failed to push some refs/,
    '推送被拒绝', '远端有本地没有的提交，不能直接覆盖', '先把远端提交拉下来合并或变基，解决冲突后再推送；不要强推',
    { sample: ' ! [rejected]        main -> origin/main (fetch first)' }),
  rule('git-dubious', /detected dubious ownership/,
    'Git 拒绝操作这个仓库', '仓库目录的属主与当前用户不一致', '确认目录可信后，把它加进 safe.directory',
    { cmd: 'git config --global --add safe.directory /path/to/repo', sample: "fatal: detected dubious ownership in repository at '/app'" }),
  rule('git-notrepo', /not a git repository/,
    '当前目录不是 Git 仓库', '命令在仓库之外执行了，或者 .git 目录损坏', '先确认当前目录；仓库损坏时从远端重新克隆后把改动搬过去',
    { sample: 'fatal: not a git repository (or any of the parent directories): .git' }),
  rule('git-overwrite', /Your local changes to the following files would be overwritten by/,
    '切换或合并会覆盖未提交的改动', '工作区里有与目标分支冲突的未提交修改', '先提交或暂存本地改动，再执行切换或合并',
    { sample: 'error: Your local changes to the following files would be overwritten by checkout:' }),
  rule('git-credentials', /Permission denied \(publickey\)|Host key verification failed|Authentication failed for 'https?:/,
    '远端认证失败', '没有配置 SSH 密钥、密钥没有权限，或者访问令牌失效', '补配 SSH 密钥或更换访问令牌后重试',
    { sample: 'git@github.com: Permission denied (publickey).' }),

  /* ---------------- Docker ---------------- */
  rule('docker-daemon', /Cannot connect to the Docker daemon|Is the docker daemon running/,
    'Docker 没有启动', 'Docker 服务或桌面端没有运行，当前用户也没有访问权限', '启动 Docker；Linux 上确认当前用户在 docker 组里',
    { script: 'docker-check.mjs',
      sample: 'Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?' }),
  rule('compose-shape', /Must be a mapping|has neither an image nor a build|must include either image or build|top-level object must be a mapping/,
    '编排文件结构写错', 'compose 文件里某一项的层级或必填字段不符合规范', '按报错指出的位置修正层级；每个服务至少要有 image 或 build 其中之一',
    { script: 'docker-check.mjs', sample: 'services.app has neither an image nor a build context specified: invalid compose project' }),
  rule('compose-env', /error while interpolating .*required variable (\w+) is missing a value/,
    '编排文件引用的环境变量没有提供', 'compose 文件里引用了变量，但同目录的 .env 文件里没有它', '在 compose 文件同目录的 .env 里补上这个变量',
    { sample: 'error while interpolating services.app.environment.DB_PASS: required variable DB_PASS is missing a value' }),
  rule('image-pull', /pull access denied for|manifest unknown|manifest for [\w./:-]+ not found/i,
    '镜像拉取失败', '镜像名或标签写错，或者私有镜像没有登录', '核对镜像名与标签；私有仓库先执行 docker login',
    { sample: "pull access denied for foo, repository does not exist or may require 'docker login'" }),
];

/* ------------------------------------------------------------------ *
 * 未收录错误的识别
 * ------------------------------------------------------------------ */
const ANSI_RE = /\u001b\[[0-9;?]*[ -/]*[@-~]/g;
/* 结构性内容：调用栈、错误码附行、包管理器的客套话。它们不是独立的错误。 */
const NOISE_RES = [
  /^\s+at /, // 调用栈帧
  /^\s*File ".*", line \d+, in /,
  /^Traceback \(most recent call last\):/,
  /^\s*(?:code|errno|syscall|path|dest): /,
  /^\s*Node\.js v\d/,
  /^\s*\^+\s*$/,
  // 包管理器的客套话与附行：说明「失败了」，但不含原因
  /This is probably not a problem with npm|likely additional logging output above|A complete log of this run can be found/,
  /Log files were not written|npm ERR! Error: command failed|npm ERR! info Visit|npm ERR! errno \d/,
  /^\s*(?:npm warn|npm WARN|yarn warn|warning|WARN(?:ING)?|DeprecationWarning|\(node:\d+\) \w*Warning)/,
];
/* 像错误但规则表没收的行：列进「未收录」，交给人判断。 */
const ERROR_LIKE_RES = [
  /^\s*(?:error|ERROR|Error)\b/,
  /\b[A-Za-z]*Error: /,
  /\b[A-Za-z]*Exception\b/,
  /\b(?:FATAL|panic): /,
  /\berror\[E\d{4}\]/,
  /npm ERR!|npm error /,
  /##\[error\]/,
  /✖|✕/,
  /status code [45]\d\d|\b[45]\d\d (?:Unauthorized|Forbidden|Not Found|Internal Server Error|Too Many Requests)/,
  /\b(?:build|compilation|compile|deploy|migration|install|push) failed\b/i,
  /\bFailed to (?:compile|resolve|fetch|install|start)\b/i,
  /Cannot (?:find|read|use|set|GET|POST|PUT|PATCH|DELETE)\b|is not defined|does not exist|[Nn]o such (?:file|module|host|table|column)/,
  /\bnot (?:registered|found|allowed|permitted|implemented|supported)\b/i,
];
const NOISE_RE = any(...NOISE_RES.map((re) => re.source));
const ERROR_LIKE_RE = any(...ERROR_LIKE_RES.map((re) => re.source));

/* 日志里的密钥会原样进入报告，而报告又常被贴进工单和聊天记录——输出前统一打码。 */
const SECRET_MASKS = [
  [/\b(?:sk|pk|rk)-(?:proj-)?[A-Za-z0-9_-]{16,}/g, 'sk-***'],
  [/\bAKIA[0-9A-Z]{16}\b/g, 'AKIA***'],
  [/\bgh[pousr]_[A-Za-z0-9]{30,}\b/g, 'gh*_***'],
  [/\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b/g, 'eyJ***'],
  [/\bAIza[0-9A-Za-z_-]{35}\b/g, 'AIza***'],
  [/\b(Bearer)\s+[A-Za-z0-9._~+/=-]{16,}/gi, '$1 ***'],
  [/((?:password|passwd|pwd|secret|token|api[_-]?key)\w*["']?\s*[:=]\s*["']?)([^\s"',;&}{]{4,})/gi, '$1***'],
  [/\b(postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?):\/\/([^:\s@"'/]+):([^@\s"']+)@/gi, '$1://$2:***@'],
  // 私钥块打码：模式串拆开构造。源码里不留连续的 PEM 字面量，
  // 否则仓库 secret-guard 会把「打码规则」本身当成真实私钥拦下提交。
  [new RegExp('-----BEGIN [A-Z ]*' + 'PRIVATE KEY-----'
    + '[\\s\\S]*?(?:END [A-Z ]*' + 'PRIVATE KEY-----|$)', 'g'),
    '-----BEGIN ' + 'PRIVATE KEY-----***'],
];
const maskSecrets = (text) => SECRET_MASKS.reduce((out, [re, to]) => out.replace(re, to), text);

const isWide = (ch) => /[\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff]/.test(ch);
/* 证据行按显示宽度截断：中文占 2 格 */
const clip = (text, max) => {
  let width = 0;
  let out = '';
  for (const ch of String(text).trim()) {
    width += isWide(ch) ? 2 : 1;
    if (width > max) return ("" + (out) + "…");
    out += ch;
  }
  return out;
};
/* 未收录错误按「去掉具体值之后的形状」归并：行号、数量、引号里的内容都不影响是同一类问题 */
const signatureOf = (line) =>
  clip(
    line.trim().replace(/'[^']*'|"[^"]*"|\x60[^\x60]*\x60|“[^”]*”/g, '…').replace(/\d+/g, 'N').replace(/\s+/g, ' '),
    110,
  );

/* 规则匹配：表内靠前的优先。返回 { rule, m } 或 null。 */
function matchRule(line) {
  for (const item of RULES) {
    const m = line.match(item.re);
    // “Found 0 errors” 这类计数为 0 的结果行不是失败，直接跳过
    if (m && !(item.kind === 'result' && m.slice(1).some((x) => x === '0'))) return { rule: item, m };
  }
  return null;
}

/** 把日志文本归类。返回 { issues, results, warnings, unmatched }。 */
function triage(text) {
  const groups = { cause: new Map(), result: new Map(), warn: new Map(), unknown: new Map() };
  String(text).split(/\r?\n/).forEach((raw, index) => {
    const line = raw.replace(ANSI_RE, '');
    if (!line.trim()) return;
    const no = index + 1;
    const hit = matchRule(line);
    if (!hit) {
      if (!ERROR_LIKE_RE.test(line) || NOISE_RE.test(line)) return;
      const signature = signatureOf(line);
      const known = groups.unknown.get(signature);
      if (known) {
        known.count += 1;
      } else {
        groups.unknown.set(signature, { signature, count: 1, firstLine: no, sample: maskSecrets(line) });
      }
      return;
    }
    const { rule: item, m } = hit;
    const key = item.key ? String(m[item.key]) : m.slice(1).filter((x) => x !== undefined).join('|');
    const group = item.kind === 'result' ? groups.result : item.level === 'warn' ? groups.warn : groups.cause;
    const known = group.get(("" + (item.id) + "|" + (key)));
    if (known) {
      known.count += 1;
      return;
    }
    const detail = item.resolve ? item.resolve(m) : item;
    group.set(("" + (item.id) + "|" + (key)), {
      id: item.id, key, title: detail.title, cause: detail.cause, fix: detail.fix,
      cmd: detail.cmd || item.cmd || '', script: item.script || '',
      level: item.level, kind: item.kind, count: 1, firstLine: no, sample: maskSecrets(line),
    });
  });
  const byLine = (list) => [...list.values()].sort((a, b) => a.firstLine - b.firstLine);
  return {
    issues: byLine(groups.cause),
    results: byLine(groups.result),
    warnings: byLine(groups.warn),
    unmatched: [...groups.unknown.values()].sort((a, b) => b.count - a.count || a.firstLine - b.firstLine),
  };
}

/* ------------------------------------------------------------------ *
 * 输入与输出
 * ------------------------------------------------------------------ */
const MAX_BYTES = 10 * 1024 * 1024;
const AUTO_LOGS = ['yarn-error.log', 'npm-debug.log', 'pnpm-debug.log'];
/* 相对路径以目标项目为基准：被 doctor 调用时 cwd 是技能目录，目标目录在 FDA_TARGET_DIR 里 */
const base = process.env.FDA_TARGET_DIR || process.cwd();

const emit = (...parts) => {
  if (JSON_OUT) return;
  console.log(...parts.map((part) => (typeof part === 'string' ? stripEmoji(part) : part)));
};

const finish = (summary, code) => {
  process.exitCode = code;
  if (!JSON_OUT) return;
  // 退出事件里才能拿到最终退出码；同步写避免管道下丢字节
  const emitPayload = (payload) => {
    // 整个 JSON 再统一过一遍打码：signature/key/title 等字段都可能带出原始日志片段
    fs.writeSync(1, ("" + (JSON.stringify(payload, (k, v) => (typeof v === 'string' ? maskSecrets(v) : v), null, 2)) + "\n"));
  };
  process.on('exit', () => {
    emitPayload({ ...summary, ok: code === 0, exitCode: code });
  });
};

function readStdin() {
  return new Promise((resolve) => {
    let text = '';
    let truncated = false;
    process.stdin.setEncoding('utf8');
    process.stdin.on('data', (chunk) => {
      if (text.length >= MAX_BYTES) {
        truncated = true;
        return;
      }
      text += chunk;
    });
    process.stdin.on('end', () => resolve({ text, truncated }));
    process.stdin.on('error', () => resolve({ text, truncated }));
  });
}

function resolveInput() {
  const given = flag('log') || args.positional.find((item) => typeof item === 'string' && !item.startsWith('-'));
  if (given && typeof given !== 'string') return { error: '--log 后面要跟日志文件路径，例如 --log build.log' };
  if (given) {
    const full = path.resolve(base, given);
    if (!fs.existsSync(full)) return { error: ("" + "日志文件不存在: " + (given)) };
    if (fs.statSync(full).isDirectory()) return { error: ("" + "--log 需要的是文件，不是目录: " + (given)) };
    return { file: full, label: given };
  }
  const found = AUTO_LOGS.map((name) => ({ name, full: path.join(base, name) }))
    .filter((item) => fs.existsSync(item.full))
    .map((item) => ({ ...item, time: fs.statSync(item.full).mtimeMs }))
    .sort((a, b) => b.time - a.time);
  if (found.length === 0) {
    return {
      error: '没有拿到日志：用 --log 指定文件，或者用管道输入并加 --stdin；也可以把日志贴进一个文件',
    };
  }
  return { file: found[0].full, label: found[0].name };
}

function report(input, text, truncated) {
  const lines = text.split(/\r?\n/).length;
  const { issues, results, warnings, unmatched } = triage(text);
  const total = issues.length + results.length + warnings.length + unmatched.length;
  const top = Number(flag('top')) || 8;
  const summary = {
    input, lines, truncated, issues, results, warnings, unmatched,
    // 未收录的错误同样是失败证据，必须计入
    failed: issues.length + results.length + unmatched.length,
  };
  emit(c.bold('🧭 报错定位'));
  emit('='.repeat(64));
  emit(("" + (icon('info')) + " 输入: " + (input) + "（" + (lines) + " 行）" + (truncated ? '，超过上限只分析了前 10MB' : '')));
  emit(("" + (icon('info')) + " 问题 " + (issues.length) + " 种（" + (sum(issues)) + " 处）· 失败结果 " + (results.length) + " 条 · 未收录 " + (unmatched.length) + " 种"));
  if (warnings.length) emit(("" + (icon('info')) + " 警告类 " + (sum(warnings)) + " 处（默认折叠，--all 查看）"));

  if (issues.length > 1) {
    const typed = issues[0].id === 'ts-error';
    emit('');
    emit(
      typed
        ? '先修第 1 条：类型错误互相独立，同一种已归并到一起'
        : '先修第 1 条：构建与启动日志里，后面的错误多半是它引起的连锁反应',
    );
  }
  issues.slice(0, top).forEach((item, index) => {
    emit('');
    emit(("" + (index + 1) + ". " + (c.bold(item.title))));
    emit(("" + "   出现   " + (item.count) + " 处，首次在第 " + (item.firstLine) + " 行"));
    emit(("" + "   证据   " + (c.gray(clip(item.sample, 150)))));
    emit(("" + "   根因   " + (item.cause)));
    emit(("" + "   修复   " + (item.fix)));
    if (item.cmd) emit(("" + "   命令   " + (item.cmd)));
    if (item.script) emit(("" + "   接着查 " + (item.script)));
  });
  if (issues.length > top) emit(("" + "\n" + "… 另有 " + (issues.length - top) + " 种问题，--top " + (issues.length) + " 查看全部"));

  if (results.length) {
    emit('');
    emit(c.bold('失败结果（说明失败了，原因见上）'));
    for (const item of results.slice(0, 3)) {
      emit(("" + "   " + (clip(item.sample, 120)) + "  ×" + (item.count) + "  第 " + (item.firstLine) + " 行"));
    }
    if (results.length > 3) emit(("" + "   … 另有 " + (results.length - 3) + " 条"));
  }
  if (unmatched.length) {
    emit('');
    emit(c.bold('未收录（规则表没有命中，需要人工判断）'));
    for (const item of unmatched.slice(0, 5)) {
      emit(("" + "   ×" + (item.count) + "  第 " + (item.firstLine) + " 行  " + (clip(item.sample, 130))));
    }
    if (unmatched.length > 5) emit(("" + "   … 另有 " + (unmatched.length - 5) + " 种，--json 查看全部"));
  }
  if (hasFlag('all')) {
    warnings.forEach((item) => emit(("" + "   [警告] " + (item.title) + "  ×" + (item.count) + "  第 " + (item.firstLine) + " 行")));
  }
  emit('');
  emit(c.gray('范围：按规则表对日志逐行归类，不执行命令、不读项目文件；未命中不代表没有错误。'));
  return summary;
}
const sum = (list) => list.reduce((total, item) => total + item.count, 0);
const icon = (name) => ({ info: 'ℹ️ ', ok: '✅ ' })[name] || '';

/* ---------------- 主流程 ---------------- */
// --list-rules：把规则表按机器可读的形式列出来，selftest 用它逐条验证样例，文档用它核对条数
if (hasFlag('list-rules')) {
  const list = RULES.map((item) => ({
    id: item.id, title: item.title, level: item.level, kind: item.kind,
    script: item.script || '', sample: item.sample,
  }));
  process.stdout.write(("" + (JSON.stringify(list, null, hasFlag('json') ? 2 : 0)) + "\n"));
  process.exit(0);
}
if (hasFlag('stdin') && flag('log')) {
  console.error('❌ --stdin 与 --log 只能二选一');
  process.exit(2);
}
const input = hasFlag('stdin') ? null : resolveInput();
if (input && input.error) {
  emit(c.bold('🧭 报错定位'));
  emit('='.repeat(64));
  console.error(("" + "❌ " + (input.error)));
  finish({ error: input.error }, 2);
} else {
  const source = input
    ? (() => {
        const raw = fs.readFileSync(input.file, 'utf8');
        return { text: raw.slice(0, MAX_BYTES), truncated: raw.length > MAX_BYTES, label: input.label };
      })()
    : await readStdin().then((data) => ({ ...data, label: '标准输入' }));
  if (source.truncated) source.text = source.text.slice(0, MAX_BYTES);
  const summary = report(source.label, source.text, source.truncated);
  if (summary.failed > 0) {
    finish(summary, 1);
  } else if (summary.warnings.length > 0) {
    emit('只有警告类内容，没有看到错误。');
    finish(summary, 0);
  } else {
    // 文案里带「不适用」：doctor 据此把退出码 2 记成「不适用」而不是「未验证」
    emit('日志里没有看到错误特征，本项不适用。这只能说明这段日志没有报错，不代表项目没有问题。');
    finish(summary, 2);
  }
}
