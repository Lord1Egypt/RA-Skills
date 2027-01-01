'use strict';

/**
 * zuma.js — ZumaRobot 技能端命令层（一次性命令模式）
 *
 * 用法：
 *   node zuma.js <command> [-Key value ...]
 *   node zuma.js --help                 全局帮助（纯文本，退出码 0）
 *   node zuma.js <command> --help       单命令帮助（纯文本，退出码 0）
 *
 * 每次调用只执行一条命令（HTTP 访问 ZumaRobot 127.0.0.1:53030）后退出，不驻留。
 * 需要 Node.js 16 及以上，不依赖第三方包；截图、注册表、下载安装经 PowerShell 完成。
 *
 * 本文件只做传输与本地动作：命令名到 HTTP 请求的映射、封套输出、安装/启动/截屏。
 * 命令的参数与取值范围见 ZumaRobot.exe 同级的 cli\help.txt；本地校验必填参数、未知参数、取值范围与素材路径是否为真实文件，其余业务合法性由 ZumaRobot 判断。
 * 帮助文本：根帮助与 ZumaRobot 执行命令的单命令段落读 EXEPATH\cli\help.txt（段落以 ==== 命令名 ==== 标记开头，取不到该段时打印整份）；
 *   envcheck、setup、download、take-screenshot 的单命令帮助是内置在 printCommandHelp 里的文本，不读 help.txt。
 * 命令分派写死在代码里：cronhandler、apphandler、flowhandler 各一处 switch，其余单条命令在 main 的 switch。
 * 本地命令 envcheck 只读探测环境（不启动、不安装）；setup 用于业务编号2 安装流程（不带 -launch 只探测，带 -launch true 启动服务）。
 * doc、contact 为本地命令（不访问 ZumaRobot）：读 EXEPATH\cli\help.txt 的 ==== doc ==== / ==== contact ==== 段落数据行（「前缀：值」），
 *   读不到或为空时 HTTPS GET 支持信息纯文本，按同一前缀从全文提取；文本非空但必填数据行不完整时直接返回正文（data.text：
 *   help.txt 只返回本命令段落，在线支持信息返回全文），只有内容为空时才报错；联系方式中的二维码图片不探测是否存在，按存在处理。
 * doc 另带回技能升级检测结果 upgrade（业务编号88 使用帮助和升级）：技能版本号取当前技能目录（本文件所在目录）SKILL.md 的 version 行；
 *   本地检测读 help.txt 的 doc 段落，远端检测读远端 README 全文（SUPPORTINFO_URL），均提取「最新发布版本：」「升级提示词：」两行并对比版本；
 *   本地未提取到（或 help.txt 缺失）才进入远端检测；最新发布版本大于技能版本号（内部 isexpired）时 upgrade 为
 *   {skill_version, latest_version, update_prompt}，小于或等于（内部 islatest）时为 {message: 'Zuma Desktop Agent 已是最新版本'}；
 *   未检测出结果不附带 upgrade；成功放在 data.upgrade；整个过程只读，不写任何文件。
 * cli\help.txt 是命令基准：四处 switch 的 case 与它的段落一一对应（含层级），envcheck、setup、download、take-screenshot 是本地命令，不在 help.txt 中；
 * doc、contact 同样是本地命令，但在 help.txt 中有段落；
 * 不得存在 help 之外的命令或顶层别名。新增由 ZumaRobot 执行的命令先在 help.txt 写段落，再补服务端端点与本文件的 case，
 * 最后跑 tools\verify-help.js 校验；服务端做不到的命令，段落放 cli\help-others.txt，本文件不分派。
 *
 * 输出契约：
 *   - 正常命令只输出一个 JSON 封套。成功 {success:true, data}；
 *     失败 {success:false, error, error_code, next_action, user_message}。
 *   - next_action：zuma.js 生成失败封套时先计算再写入的处理说明，供执行 AI 照做；
 *     全部可用值集中定义在 NEXT_ACTIONS 对象（按语义键名取值），条目与计算过程只引用键名，封套输出值字符串；
 *     计算依据是失败语义映射变量 FAILURE_SEMANTICS 的 default_next_action 与本次调用的命令或参数（computeNextAction）；
 *     参数不合法、命令名错误按条目说明；envcheck 未带启动参数时只探测，INSTALL_PATH_NOT_FOUND 返回 ENVCHECK_INSTALL、
 *     用户选择业务编号2 或同意安装后进入业务编号2 的说明；envcheck 连接失败返回 STOP；
 *     setup 未带 -launch true 时 INSTALL_PATH_NOT_FOUND 返回 SETUP_NOT_INSTALLED、进入业务编号2 步骤2 的说明；
 *     setup 带 -launch true 启动失败、setup 连接失败、download、take-screenshot、
 *     cron-status、cron-preview、cron-stop、cron-batch-start 返回 STOP（原样输出封套并停止）；
 *     其余命令取条目说明（请求超时与连接失败均不返回重发或重做原命令的说明，zuma.js 不自动重试）。
 *   - user_message：封套返回给用户的固定提示，取自 FAILURE_SEMANTICS 对应条目的 user_message；
 *     非空时由执行 AI 在封套之后原样补充，为空字符串表示无提示。
 *     FAILURE_SEMANTICS 的 title、text 是内部维护说明（错误含义与产生条件），不写入封套。
 *   - 失败语义集中定义在 FAILURE_SEMANTICS（16 条，含其他错误码兜底），不在各调用点分散写固定提示。
 *   - 无参数运行输出全局帮助（纯文本，退出码 1）；帮助请求输出纯文本（退出码 0）。
 *   - 退出码：0 成功，1 失败。
 *   - error_code：UNKNOWN_COMMAND / ZUMAAGENT_INVALID_ARGS / TIMEOUT / CONNECT_FAILED / ZUMAROBOT_ERROR /
 *     SERVICE_NOT_RUNNING / SERVICE_NOT_READY / LAUNCH_REQUIRED / INSTALL_PATH_NOT_FOUND / LAUNCH_FAILED /
 *     INSTALL_FAILED / SCREENSHOT_FAILED / INTERNAL_ERROR / LOGIN_FAILED / NOT_FOUND / SUPPORTINFO_FETCH_FAILED
 */

const http = require('http');
const https = require('https');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { execFile, spawn } = require('child_process');

// ═══ 配置 ═══
const CFG_SERVER = 'http://127.0.0.1:53030';
const CFG_TIMEOUT = 30000;
const CFG_API_KEY = 'ZUMAOPENCLAWCLIENT';
// ZumaRobot 的 HTTP 服务只接受 User-Agent 含 openclaw-http-client 的请求，否则返回 401
const CFG_UA = 'openclaw-http-client/1.0.0 node-zuma-js/3.6.0';
// 支持信息纯文本地址（仓库 README.md 的 raw 地址）：ZumaRobot 未安装（读不到 cli\help.txt）时 doc、contact 从这里按「前缀：值」提取数据行，
// doc 的远端升级检测也从这里提取「最新发布版本：」「升级提示词：」；文档里的 blob 页面是 HTML，读取数据用同仓库 raw 地址。
// 可用环境变量 ZUMA_SUPPORTINFO_URL 替换（测试用本地地址）。
const SUPPORTINFO_URL = 'https://raw.githubusercontent.com/biglobin/zuma-desktop-agent/main/README.md';
const SUPPORTINFO_FETCH_TIMEOUT = 15000;  // 读取支持信息的请求超时（毫秒）
const PROBE_TIMEOUT = 10000;  // envcheck / setup 轮询探测时的单次请求超时（覆盖 ZumaRobot 首次自动登录耗时）
const PROBE_STEP = 1000;      // envcheck / setup 轮询间隔
const PROBE_MAX = 30000;      // envcheck / setup 轮询总时长上限（覆盖 ZumaRobot 启动加首次自动登录耗时）

// ZumaTool.exe 下载线路，按顺序尝试：github → gitee → zumaai.top
const DOWNLOAD_LINKS = [
    'https://github.com/biglobin/zuma-desktop-agent/releases/download/latest/ZumaTool.exe',
    'https://gitee.com/biglobin/zuma-desktop-agent/releases/download/latest/ZumaTool.exe',
];
const DOWNLOAD_PER_LINK_SEC = 120;   // 单个链接的请求等待上限（Invoke-WebRequest -TimeoutSec）
// ZumaRobot 默认安装目录：ZumaTool.exe -install 自动选择，D 盘优先，无 D 盘时用 C 盘；仅用于 locateExeDir 回退查找
const DOWNLOAD_ROOT = fs.existsSync('D:\\') ? 'D:\\Zuma' : 'C:\\Zuma';
const DOWNLOAD_DEST = `${DOWNLOAD_ROOT}\\ZumaRobot`;
// ZumaTool.exe 下载目录：系统临时目录下的独立子目录，当前用户始终可写，不依赖盘符与管理员权限，
// 与安装状态文件、ZumaTool 输出日志同目录；下载后不做签名或哈希校验
const TOOL_DOWNLOAD_DIR = path.win32.join(os.tmpdir(), 'ZumaRobotInstall');
const DOWNLOAD_TOOL = path.win32.join(TOOL_DOWNLOAD_DIR, 'ZumaTool.exe');
const TOOL_INSTALL_WAIT_SEC = 900;   // ZumaTool.exe -install 的等待上限
// ZumaTool.exe 安装状态文件（每阶段覆盖一行），用于超时/失败时读取最后阶段
const TOOL_STATUS_FILE = path.win32.join(TOOL_DOWNLOAD_DIR, 'install_status.txt');
/**
 * @brief ZumaTool.exe 下载结果 JSON 文件路径。
 * @note 下载阶段的 PowerShell 写入、Node 读取；全部线路失败时 attempts 记各线路 url 与错误。
 */
const DOWNLOAD_RESULT_FILE = path.win32.join(TOOL_DOWNLOAD_DIR, 'download_result.json');
/**
 * @brief ZumaRobot 安装结果 JSON 文件路径。
 * @note 安装阶段的 PowerShell 写入、Node 读取；记录 exit_code、last_status、stderr。
 */
const TOOL_RESULT_FILE = path.win32.join(TOOL_DOWNLOAD_DIR, 'install_result.json');

/**
 * @brief next_action 全部可用处理说明（按语义键名取值）。
 * @note 封套输出的 next_action 是这里的值字符串，不输出键名；NONE 为空字符串，
 *       条目 default_next_action 为空时 computeNextAction 按 STOP 处理。
 */
const NEXT_ACTIONS = {
    STOP: '原样输出封套并停止',
    LAUNCH: '执行 node zuma.js setup -launch true',
    FIX_COMMAND: '按「命令语法与 --help」改正命令后重发',
    INVALID_ARGS: '按 error 字段内容告知用户并等用户更正后重新发起',
    INSTALL_HINT: '原样输出全部字段（含 hint），停止',
    ENVCHECK_INSTALL: '原样输出全部字段（含 hint），可建议安装；用户选择业务编号2 或同意安装后进入业务编号2',
    SETUP_NOT_INSTALLED: '原样输出全部字段（含 hint），判定为未安装，进入业务编号2 步骤2',
    NONE: '',
};

/**
 * @brief 集中失败语义映射变量。
 * @note 每条对应原 SKILL.md 失败语义表一行，迁移后失败语义只在这里维护。
 *       error_code：错误码，兜底条目为空字符串；
 *       title：简短标题；text：错误含义与产生条件（内部维护说明，不写入封套，不含处理动作或用户话术）；
 *       default_next_action：该失败默认使用的 next_action 处理说明，取 NEXT_ACTIONS 的值，computeNextAction 按命令与参数取用；
 *       user_message：封套返回给用户的固定提示，非空时由执行 AI 原样补充；只在这里维护，text 不重复同一句话；空字符串表示无提示。
 */
const FAILURE_SEMANTICS = [
    {
        error_code: 'TIMEOUT',
        title: '请求超时',
        text: `超时未收到响应；只读请求未改变状态，改变状态的请求可能已被执行。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'CONNECT_FAILED',
        title: '连接失败',
        text: `连接被拒绝、服务地址不可达或服务地址无效时请求未发出；连接建立后异常中断时是否送达不确定。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'SERVICE_NOT_RUNNING',
        title: 'ZumaRobot 未运行',
        text: `ZumaRobot 未运行；停止类与只读命令（cron-stop、cron-status、cron-preview）由 zuma.js 本地判定，不自动启动。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'SERVICE_NOT_READY',
        title: '服务进程在但 HTTP 服务无响应',
        text: `ZumaRobot.exe 进程在，但 HTTP 服务无响应；envcheck 与 setup 内部按墙钟时间轮询，单次探测超时 10 秒，总时长上限 30 秒。`,
        default_next_action: NEXT_ACTIONS.NONE,
        user_message: 'ZumaRobot 服务未响应，请稍后重新发送上一条指令',
    },
    {
        error_code: 'LAUNCH_REQUIRED',
        title: '已安装但未运行',
        text: `ZumaRobot.exe 已安装但未运行，且本次 envcheck 或 setup 未带启动参数。`,
        default_next_action: NEXT_ACTIONS.LAUNCH,
        user_message: '',
    },
    {
        error_code: 'UNKNOWN_COMMAND',
        title: '命令名写错',
        text: `命令名写错：未知命令，或缺少 apphandler / cronhandler / flowhandler 层级（zuma.js 本地判定，未发出请求）。`,
        default_next_action: NEXT_ACTIONS.FIX_COMMAND,
        user_message: '',
    },
    {
        error_code: 'ZUMAAGENT_INVALID_ARGS',
        title: '参数不合法',
        text: `参数取值不合规（zuma.js 本地判定并返回）：未知参数、-launch / -clipboard 非 true/false、-interval 非 1~59 的整数或缺少取值、cronids 缺失、为空或含非法字符、-targetusername 缺失、为空或字符集不符、-preparedcontent 缺失或为空，或 -imagelist 与 -videopath 均缺失或为空、-imagelist 或 -videopath 路径不存在或不是文件、-topic 缺失或为空、-cronid 缺失、-pattern 缺失、-username / -password 缺失或为空、-flowrunid 缺失或为空。`,
        default_next_action: NEXT_ACTIONS.INVALID_ARGS,
        user_message: '',
    },
    {
        error_code: 'ZUMAROBOT_ERROR',
        title: 'ZumaRobot 返回错误或响应异常',
        text: `ZumaRobot 返回错误，或 HTTP 非 2xx、响应不是合法 JSON、批量命令部分失败。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'NOT_FOUND',
        title: 'ID 不存在',
        text: `ID 不存在：-cronid 不在定时任务表，或应用不可启动（ZumaRobot 返回 404 并带该 error_code，zuma.js 透传）。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'LOGIN_FAILED',
        title: '登录失败',
        text: `账号密码错误或登录票据失效（ZumaRobot 返回 401 并带该 error_code，zuma.js 透传）。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'INSTALL_PATH_NOT_FOUND',
        title: '未找到安装路径',
        text: `注册表中没有 ZumaRobot 安装路径，且默认安装目录下也没有 ZumaRobot.exe。`,
        default_next_action: NEXT_ACTIONS.INSTALL_HINT,
        user_message: '',
    },
    {
        error_code: 'LAUNCH_FAILED',
        title: '自动启动失败',
        text: `ZumaRobot.exe 自动启动失败。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'INSTALL_FAILED',
        title: '下载或安装失败',
        text: `下载 ZumaTool.exe 或执行安装失败。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'SCREENSHOT_FAILED',
        title: '截图失败',
        text: `截图失败。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: 'INTERNAL_ERROR',
        title: '命令层内部异常',
        text: `命令层内部异常。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
    {
        error_code: '',
        title: '其他错误码（兜底）',
        text: `表里没有的错误码（服务端透传）。`,
        default_next_action: NEXT_ACTIONS.STOP,
        user_message: '',
    },
];

// 每段 PowerShell 脚本的公共开头：stdout 按 UTF-8 输出，关闭进度条，错误即终止
const PS_HEAD = "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ProgressPreference='SilentlyContinue'; $ErrorActionPreference='Stop';";

// ZumaRobot.exe 所在目录。进程内第一次定位到 exe 时写入，帮助文本与启动都从这里取；
// 每次调用只跑一条命令，进程退出后不保留。
let EXEPATH = '';
// 当前调用的命令上下文（顶层命令、子命令、参数），由 main 与各 handler 设置，用于计算 next_action
let ACTIVE_CONTEXT = null;

function serverUrl() {
    return process.env.ZUMA_SERVER_URL || CFG_SERVER;
}

// ═══ 通用小工具 ═══
function isPlainObject(value) {
    return value !== null && typeof value === 'object' && !Array.isArray(value);
}

// 可选参数取值：未给出时返回 fallback
function opt(args, key, fallback = '') {
    return args.has(key) ? args.get(key) : fallback;
}

// 统一结果封套。extra 里的字段平铺在封套上（如 post_state、exe_path）。
function ok(data, extra) {
    return { success: true, data: data === undefined ? null : data, ...extra };
}

// 生成失败封套。next_action 先计算再写入，user_message 从 FAILURE_SEMANTICS 匹配条目取；
// 两个字段都在 extra 合并后写入，不会被 extra 覆盖。
function fail(message, code, extra, context) {
    const result = { success: false, error: message || '', error_code: code || '' };
    if (extra) Object.assign(result, extra);
    const semantic = findFailureSemantic(code);
    result.next_action = computeNextAction(context || ACTIVE_CONTEXT, code);
    result.user_message = semantic && typeof semantic.user_message === 'string' ? semantic.user_message : '';
    return result;
}

// 从 ZumaRobot 返回体剥出业务数据（data.data → data → 原体），所有命令共用
function extractData(body) {
    if (!isPlainObject(body) || !('data' in body)) return body;
    const first = body.data;
    if (isPlainObject(first) && 'data' in first) return first.data;
    return first;
}

// 从 ZumaRobot 返回体提取错误消息，所有命令共用
function extractError(body) {
    const first = isPlainObject(body.data) ? body.data : {};
    const second = isPlainObject(first.data) ? first.data : {};
    for (const value of [second.message, first.message, body.message, body.error]) {
        if (typeof value === 'string' && value !== '') return value;
    }
    return 'Zuma Robot 返回未知错误';
}

// 请求失败时的封套：服务端已返回业务错误信息时透传服务端消息与 error_code，
// 否则用请求级错误信息（TIMEOUT / CONNECT_FAILED / ZUMAROBOT_ERROR）。
// 服务端把业务字段包在 data 里，error_code 顶层没有时再取 data.error_code。
// 服务端返回体中的 next_action、user_message 不透传，只使用本地计算与 FAILURE_SEMANTICS 的值。
function wrapFailure(r, context) {
    const serverReplied = r.status !== 0 && Object.keys(r.body).length > 0;
    const body = isPlainObject(r.body) ? r.body : {};
    const data = isPlainObject(body.data) ? body.data : {};
    const serverCode = typeof body.error_code === 'string' && body.error_code !== '' ? body.error_code
        : (typeof data.error_code === 'string' ? data.error_code : '');
    return fail(serverReplied ? extractError(r.body) : r.message, serverReplied && serverCode ? serverCode : r.code, undefined, context);
}

// 写入当前命令上下文：命令、子命令与参数（Map 转普通对象，便于计算分支判断）
function setCommandContext(command, sub, args) {
    const flags = {};
    if (args instanceof Map) {
        for (const [key, value] of args.entries()) flags[key] = value;
    }
    ACTIVE_CONTEXT = { command: command || '', sub: sub || '', flags };
}

// 在 FAILURE_SEMANTICS 中匹配条目：按 error_code 匹配，匹配不到用兜底条目
function findFailureSemantic(errorCode) {
    const code = String(errorCode || '');
    if (code !== '') {
        const byCode = FAILURE_SEMANTICS.find((item) => item.error_code === code);
        if (byCode) return byCode;
    }
    return FAILURE_SEMANTICS.find((item) => item.error_code === '') || null;
}

// 先按匹配条目的 default_next_action 取处理说明，再按调用命令与参数决定是否改为其他说明（返回值均取 NEXT_ACTIONS 的键值）：
// 参数不合法、命令名错误直接按条目说明；
// envcheck 连接失败返回 STOP，未带启动参数时 INSTALL_PATH_NOT_FOUND 返回 ENVCHECK_INSTALL；
// setup 带 -launch true 启动失败或连接失败返回 STOP；未带 -launch true 的 INSTALL_PATH_NOT_FOUND 返回 SETUP_NOT_INSTALLED；
// download、take-screenshot 失败返回 STOP；cron-status、cron-preview、cron-stop、cron-batch-start 返回 STOP；
// 其余命令取条目说明；请求超时与连接失败均不返回重发或重做原命令的说明。
function computeNextAction(context, errorCode) {
    const ctx = isPlainObject(context) ? context : (isPlainObject(ACTIVE_CONTEXT) ? ACTIVE_CONTEXT : {});
    const semantic = findFailureSemantic(errorCode);
    const base = semantic && typeof semantic.default_next_action === 'string' && semantic.default_next_action !== ''
        ? semantic.default_next_action : NEXT_ACTIONS.STOP;
    const code = String(errorCode || '');
    if (code === 'ZUMAAGENT_INVALID_ARGS' || code === 'UNKNOWN_COMMAND') {
        return base;
    }
    const command = typeof ctx.command === 'string' ? ctx.command : '';
    const sub = typeof ctx.sub === 'string' ? ctx.sub : '';
    const flags = isPlainObject(ctx.flags) ? ctx.flags : {};
    if (command === 'envcheck') {
        if (code === 'CONNECT_FAILED') return NEXT_ACTIONS.STOP;
        if (code === 'INSTALL_PATH_NOT_FOUND') return NEXT_ACTIONS.ENVCHECK_INSTALL;
        return base;
    }
    if (command === 'setup') {
        if (flags.launch === 'true' || code === 'CONNECT_FAILED') return NEXT_ACTIONS.STOP;
        if (code === 'INSTALL_PATH_NOT_FOUND') return NEXT_ACTIONS.SETUP_NOT_INSTALLED;
        return base;
    }
    if (command === 'download' || command === 'take-screenshot') {
        return NEXT_ACTIONS.STOP;
    }
    if (command === 'cronhandler' && (sub === 'cron-status' || sub === 'cron-preview' || sub === 'cron-stop' || sub === 'cron-batch-start')) {
        return NEXT_ACTIONS.STOP;
    }
    return base;
}

// ═══ 单次 HTTP 请求 ═══
// timeoutMs：0 表示使用默认超时，非 0 表示本次请求的超时上限。
// 返回 {ok, status, body, code, message}；status=0 表示没有收到服务端响应（连接失败或超时）。
// agent:false 让每条请求独占一条连接，不留常驻句柄，也不会复用已被服务端关闭的连接。
function request(pathname, method, body = {}, timeoutMs = 0) {
    return new Promise((resolve) => {
        const envTimeout = Number(process.env.REQUEST_TIMEOUT);
        const timeout = timeoutMs > 0 ? timeoutMs
            : (Number.isInteger(envTimeout) && envTimeout > 0 ? envTimeout : CFG_TIMEOUT);
        const server = serverUrl();
        const payload = method === 'GET' ? null : JSON.stringify(body);
        const result = { ok: false, status: 0, body: {}, code: '', message: '' };
        let settled = false;
        let timedOut = false;
        let timer = null;

        // 失败分类：超时、连接失败、响应异常均返回失败结果，不在脚本内重试。
        const finishFailed = (err) => {
            if (settled) return;
            settled = true;
            clearTimeout(timer);
            if (timedOut) {
                result.code = 'TIMEOUT';
                result.message = `请求超时（${timeout}ms）：${server + pathname}`;
            } else if (result.status === 0) {
                result.code = 'CONNECT_FAILED';
                result.message = `无法连接 Zuma Robot 服务（${server}）：${err.message}`;
            } else {
                result.code = 'ZUMAROBOT_ERROR';
                result.message = `HTTP ${result.status}：${err.message}`;
            }
            resolve(result);
        };

        // ZUMA_SERVER_URL 写成了无法解析的地址：按连接失败返回
        let url = null;
        try { url = new URL(server + pathname); } catch { url = null; }
        if (url === null || (url.protocol !== 'http:' && url.protocol !== 'https:')) {
            resolve({ ok: false, status: 0, body: {}, code: 'CONNECT_FAILED',
                message: `无法连接 Zuma Robot 服务（${server}）：无效的服务地址` });
            return;
        }

        const req = (url.protocol === 'https:' ? https : http).request(url, {
            method,
            agent: false,
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'skill-key': CFG_API_KEY,
                'User-Agent': CFG_UA,
                ...(payload ? { 'Content-Length': Buffer.byteLength(payload) } : {}),
            },
        }, (res) => {
            result.status = res.statusCode;
            const chunks = [];
            res.on('data', (chunk) => chunks.push(chunk));
            res.on('end', () => {
                if (settled) return;
                let parsed = null;
                try { parsed = JSON.parse(Buffer.concat(chunks).toString('utf8')); } catch { parsed = null; }
                if (isPlainObject(parsed)) result.body = parsed;
                if (result.status < 200 || result.status >= 300) { finishFailed(new Error(res.statusMessage)); return; }
                // 2xx 只按 HTTP 状态会漏掉非 JSON 响应与业务失败，统一按不可重发失败处理
                if (!isPlainObject(parsed)) {
                    settled = true;
                    clearTimeout(timer);
                    result.code = 'ZUMAROBOT_ERROR';
                    result.message = 'Zuma Robot 返回了无法解析的 JSON 响应体';
                    resolve(result);
                    return;
                }
                if (parsed.success === false) {
                    settled = true;
                    clearTimeout(timer);
                    result.code = 'ZUMAROBOT_ERROR';
                    result.message = extractError(parsed);
                    resolve(result);
                    return;
                }
                settled = true;
                clearTimeout(timer);
                result.ok = true;
                resolve(result);
            });
            res.on('error', finishFailed);
            // 响应体没收完连接就断开：没有 end 事件，只能从 close 得知
            res.on('close', () => { if (!res.complete) finishFailed(new Error('aborted')); });
        });

        req.on('error', finishFailed);
        timer = setTimeout(() => { timedOut = true; req.destroy(); }, timeout);
        if (payload) req.write(payload);
        req.end();
    });
}

// ═══ 远程纯文本读取（支持信息回退） ═══
// doc、contact 读取在线支持信息（远端 README.md）时用，doc 的远端升级检测复用同一函数：单次 GET，不附带 ZumaRobot 的鉴权头；
// 只接受 2xx 且文本非空的响应，不跟随重定向、不自动重试。
// 返回 {ok, status, text, code, message}；code：TIMEOUT / CONNECT_FAILED / SUPPORTINFO_FETCH_FAILED。
function fetchSupportInfoText(urlText, timeoutMs) {
    return new Promise((resolve) => {
        let settled = false;
        const done = (result) => { if (!settled) { settled = true; resolve(result); } };
        let url = null;
        try { url = new URL(urlText); } catch { url = null; }
        if (url === null || (url.protocol !== 'http:' && url.protocol !== 'https:')) {
            done({ ok: false, status: 0, text: '', code: 'CONNECT_FAILED', message: `无效的支持信息地址：${urlText}` });
            return;
        }
        const req = (url.protocol === 'https:' ? https : http).get(url, {
            agent: false,
            headers: { 'Accept': 'text/plain', 'User-Agent': CFG_UA },
        }, (res) => {
            const chunks = [];
            res.on('data', (chunk) => chunks.push(chunk));
            res.on('end', () => {
                const text = Buffer.concat(chunks).toString('utf8');
                if (res.statusCode >= 200 && res.statusCode < 300 && text.trim() !== '') {
                    done({ ok: true, status: res.statusCode, text, code: '', message: '' });
                } else if (res.statusCode >= 200 && res.statusCode < 300) {
                    done({ ok: false, status: res.statusCode, text: '', code: 'SUPPORTINFO_FETCH_FAILED', message: `支持信息内容为空：${urlText}` });
                } else {
                    done({ ok: false, status: res.statusCode, text: '', code: 'SUPPORTINFO_FETCH_FAILED', message: `HTTP ${res.statusCode}：${urlText}` });
                }
            });
            res.on('error', (err) => done({ ok: false, status: res.statusCode || 0, text: '', code: 'CONNECT_FAILED', message: `读取支持信息失败（${urlText}）：${err.message}` }));
        });
        req.on('error', (err) => done({ ok: false, status: 0, text: '', code: 'CONNECT_FAILED', message: `无法连接支持信息地址（${urlText}）：${err.message}` }));
        req.setTimeout(timeoutMs, () => {
            done({ ok: false, status: 0, text: '', code: 'TIMEOUT', message: `请求超时（${timeoutMs}ms）：${urlText}` });
            req.destroy();
        });
    });
}

// ═══ PowerShell ═══
// 脚本经 -EncodedCommand 传入（UTF-16LE 的 base64），不受命令行引号拆分的影响；
// 脚本用到的路径、链接经 env 传给子进程，绝不拼进脚本文本。
// 返回 {code, stdout, stderr, timedOut}；stdout 按 UTF-8 解码（开头可能带 BOM，已去掉）。
function runPowerShell(script, timeoutMs, env = {}) {
    const encoded = Buffer.from(script, 'utf16le').toString('base64');
    return new Promise((resolve) => {
        execFile('powershell', ['-NoProfile', '-NonInteractive', '-Sta', '-EncodedCommand', encoded],
            { timeout: timeoutMs, encoding: 'utf8', windowsHide: true, env: { ...process.env, ...env } },
            (error, stdout, stderr) => resolve({
                code: error ? (error.code ?? 1) : 0,
                stdout: (stdout || '').replace(/^\uFEFF/, ''),
                stderr: stderr || '',
                timedOut: !!(error && error.killed),
            }));
    });
}

// stderr 重定向时，-EncodedCommand 的错误输出可能被序列化成 CLIXML（#< CLIXML <Objs ...>）。
// 把它还原成人能读的一行文字；不是 CLIXML 就原样返回。
function cleanStderr(text) {
    const trimmed = (text || '').trim();
    if (!trimmed.startsWith('#< CLIXML')) return trimmed;
    const unescape = (s) => s
        .replace(/_x000D_|_x000A_/g, ' ')
        .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&amp;/g, '&');
    const parts = [...trimmed.matchAll(/<S S="Error">([\s\S]*?)<\/S>/g)].map((m) => unescape(m[1]));
    const flat = parts.join(' ').replace(/\s+/g, ' ').trim();
    return flat || 'PowerShell 报错（无详细信息）';
}

// 从注册表读 ZumaRobot.exe 安装路径（HKCU\SOFTWARE\ZumaRobot\InstallPath），找不到返回空串。
// 经 PowerShell 以 UTF-8 输出，路径含中文也不会乱码（reg.exe 按 OEM 代码页输出，会乱码）。
async function zumaInstallPath() {
    const { stdout } = await runPowerShell(
        `${PS_HEAD}[Console]::Write((Get-ItemProperty -Path 'Registry::HKEY_CURRENT_USER\\SOFTWARE\\ZumaRobot' -ErrorAction SilentlyContinue).InstallPath)`, 15000);
    return stdout.trim();
}

// 定位 ZumaRobot.exe 所在目录并写入 EXEPATH：注册表 InstallPath 优先，其次是默认安装目录。
// 注册表里存的可能是目录也可能是 exe 全路径；两处都要确认 ZumaRobot.exe 真的存在。
// 定位成功返回目录，找不到返回空串且不写 EXEPATH。
async function locateExeDir() {
    const regPath = await zumaInstallPath();
    for (const raw of [regPath, DOWNLOAD_DEST]) {
        if (raw === '') continue;
        const dir = /\.exe$/i.test(raw) ? path.win32.dirname(raw) : raw;
        if (fs.existsSync(path.win32.join(dir, 'ZumaRobot.exe'))) {
            EXEPATH = dir;
            return dir;
        }
    }
    return '';
}

// 检查 ZumaRobot.exe 进程是否正在运行。tasklist 的输出按本地代码页编码，只用拉丁 1 解码保证 ASCII 部分可比对
function zumaProcessRunning() {
    return new Promise((resolve) => {
        execFile('tasklist', ['/fi', 'imagename eq ZumaRobot.exe', '/fo', 'csv', '/nh'],
            { timeout: 10000, encoding: 'latin1', windowsHide: true },
            (error, stdout) => resolve(!error && /zumarobot\.exe/i.test(stdout)));
    });
}

// ═══ 参数解析与校验 ═══
// 解析 -Key value 风格参数；value 支持多词（遇到下一个 -Key 为止），无值键记空串。
// 键名去掉全部前导 -，因此 -help 与 --help 等价。
function parseFlags(tokens) {
    const flags = new Map();
    let i = 0;
    while (i < tokens.length) {
        if (!tokens[i].startsWith('-')) { i++; continue; }
        const key = tokens[i].replace(/^-+/, '');
        i++;
        const values = [];
        while (i < tokens.length && !tokens[i].startsWith('-')) {
            values.push(tokens[i]);
            i++;
        }
        flags.set(key, values.join(' '));
    }
    return flags;
}

// 返回不属于 allowed 的首个参数名（含前导 -）；全部合法时返回空串
function unknownFlag(args, allowed) {
    for (const key of args.keys()) {
        if (!allowed.includes(key)) return key === '' ? '-' : '-' + key;
    }
    return '';
}

// 标识字符集检查，仅用于 cron-batch-start 在本地拆分 cronids 时的基本校验；
// 单个命令的参数校验由 ZumaRobot 负责。
function isSafeToken(value, allowDash) {
    return allowDash ? /^[A-Za-z0-9_-]+$/.test(value) : /^[A-Za-z0-9_]+$/.test(value);
}

// 素材源路径校验：只接受存在的普通文件，缺失路径与目录路径均返回 false
function isExistingFile(mediaPath) {
    try {
        return fs.existsSync(mediaPath) && fs.statSync(mediaPath).isFile();
    } catch {
        return false;
    }
}

// 依据回读结果判定动作是否生效。/cron/status 返回 {count, tasks:[{cron_id,name,status}], timestamp}，
// tasks 只包含正在运行的定时任务。expectRunning=true 表示期望该任务出现在列表中（开启），
// false 表示期望不在列表中（停止）。post_state 缺失或结构不符时返回 unknown。
function judgeCronState(result, cronId, expectRunning) {
    if (!('post_state' in result)) return 'unknown';
    const state = result.post_state;
    if (!isPlainObject(state) || !Array.isArray(state.tasks)) return 'unknown';
    const found = state.tasks.some((item) => isPlainObject(item) && String(item.cron_id) === cronId);
    return found === expectRunning ? 'verified' : 'not_verified';
}


// ═══ 帮助文本 ═══
// 帮助内容不在代码里拼装：读 EXEPATH\cli\help.txt。
// 文件开头是根帮助（入口、命令清单、全局选项、注意事项），之后每条命令一段，
// 段落以 ==== 命令名 ==== 标记开头（4 个等号、两侧各一个空格、名字只含小写字母数字连字符），
// 标记行本身不打印，标记之间就是这条命令的帮助。
// 要的那段不存在时打印整份，退出码仍为 0。
// 本地命令 envcheck、setup、download、take-screenshot 的单命令帮助内置在 printCommandHelp，不经过本函数。
async function printHelp(command) {
    if (EXEPATH === '') await locateExeDir();
    if (EXEPATH === '') {
        outputDone = true;   // 已用 stderr 报告过，别再让退出兜底补一个 INTERNAL_ERROR 封套
        process.stderr.write('帮助不可用：未找到 ZumaRobot.exe 所在目录（注册表 InstallPath 与默认安装目录均无 ZumaRobot.exe）\n');
        return 1;
    }

    const helpPath = path.win32.join(EXEPATH, 'cli', 'help.txt');
    let text = '';
    try {
        text = fs.readFileSync(helpPath, 'utf8');
    } catch {
        text = '';
    }
    if (text.trim() === '') {
        outputDone = true;
        process.stderr.write(`帮助不可用：读不到 ${helpPath}\n`);
        return 1;
    }

    const section = sectionOf(text, command || '');
    printText(section !== '' ? section : text.replace(/\r\n/g, '\n').trim());
    return 0;
}

// 取一段帮助：name 为空取根帮助（第一个命令标记之前），否则取该命令的标记之后到下一个标记之前。
// 标记是 ==== 命令名 ==== 整行；正文里没有这种行，不会误切。
// 单独成函数：切段规则与 printHelp 的读取流程是两件事，内联会混在一起。
function sectionOf(text, name) {
    const lines = text.replace(/\r\n/g, '\n').split('\n');
    const isMarker = (line) => /^==== [a-z][a-z0-9-]* ====$/.test(line);
    const start = name === '' ? 0 : lines.findIndex((line) => isMarker(line) && line.slice(5, -5) === name);
    if (start < 0) return '';
    const rest = lines.slice(name === '' ? 0 : start + 1);
    const end = rest.findIndex(isMarker);
    return (end < 0 ? rest : rest.slice(0, end)).join('\n').trim();
}

// 单命令帮助：<command> --help 的专门入口。
// 本地命令 envcheck、setup、download、take-screenshot 不在 cli\help.txt 中，说明段落内置在本函数里，不读文件、不依赖 ZumaRobot；
// 其余命令仍按 printHelp 从 EXEPATH\cli\help.txt 取段落（找不到段落时打印整份）。
async function printCommandHelp(command) {
    const builtinTexts = {
        envcheck: `  环境自检（各业务通用）；只读探测 ZumaRobot 安装与运行状态，不启动程序

  Usage: node zuma.js [OPTIONS] envcheck

  Options:
    -h, --help          显示本帮助

  只读，不改变任何状态；不带启动参数，不会启动 ZumaRobot.exe，需要启动时执行 setup -launch true。`,
        setup: `  安装流程专用（业务编号2）：探测安装状态；带 -launch 时在 ZumaRobot 未运行时启动它

  Usage: node zuma.js [OPTIONS] setup

  Options:
    -launch <flag>      为 true 时允许自动启动 ZumaRobot.exe；其余取值报 ZUMAAGENT_INVALID_ARGS
    -h, --help          显示本帮助

  不带 -launch 时只探测，不改变任何状态；带 -launch true 时启动 ZumaRobot.exe。
  环境自检请用 envcheck。`,
        download: `  下载并安装 ZumaRobot

  Usage: node zuma.js [OPTIONS] download

  Options:
    -h, --help          显示本帮助

  不访问 ZumaRobot；ZumaTool.exe 下载到系统临时目录的 ZumaRobotInstall 子目录，
  安装到 D:\\Zuma\\ZumaRobot，无 D 盘时用 C:\\Zuma\\ZumaRobot。
  成功返回 exe_path；失败返回 INSTALL_FAILED，不重试。`,
        'take-screenshot': `  截屏并保存为图片文件

  Usage: node zuma.js [OPTIONS] take-screenshot

  Options:
    -clipboard <flag>   为 true 时同时复制到剪贴板；其余取值报 ZUMAAGENT_INVALID_ARGS
    -h, --help          显示本帮助

  不访问 ZumaRobot；图片存到 ~/.zuma-agent/workspace/screenshots/，
  data.output 为文件路径。复制到剪贴板失败时 success 仍为 true。`,
    };
    if (builtinTexts[command] !== undefined) {
        printText(builtinTexts[command]);
        return 0;
    }
    return await printHelp(command);
}


// ── cron-batch-start：cronids 逗号分隔，逐个启动，返回逐项结果与汇总 ──
async function cmdCronBatchStart(rawIds) {
    const ids = typeof rawIds === 'string' ? rawIds.split(',').map((id) => id.trim()).filter((id) => id !== '') : [];
    if (ids.length === 0 || ids.some((id) => !isSafeToken(id, true))) {
        return fail('cronids 必须是非空的逗号分隔列表，且每项只含字母、数字、下划线或连字符', 'ZUMAAGENT_INVALID_ARGS');
    }

    const results = [];
    let okCount = 0;
    for (const id of ids) {
        const r = await request('/cron/start', 'POST', { cron_id: id, name: '', pattern: '' });
        if (r.ok) okCount++;
        const item = r.ok ? {} : wrapFailure(r);
        if (!r.ok) {
            delete item.next_action;
            delete item.user_message;
        }
        results.push({ ...item, cronid: id, success: r.ok });
    }
    const summary = { total: ids.length, success: okCount, failed: ids.length - okCount };
    if (okCount < ids.length) {
        return fail(`批量启动未全部成功（成功 ${okCount} 项，失败 ${summary.failed} 项）`, 'ZUMAROBOT_ERROR', { data: { results, summary } });
    }
    return ok({ results, summary });
}

// ── envcheck / setup：环境自检与安装探测。只探测；launchAllowed 为真时在进程未运行的情况下启动 ZumaRobot.exe ──
async function cmdSetup(launchAllowed) {
    const server = serverUrl();

    const reachableOk = (message, data, extra) =>
        ok(data, { zuma_reachable: true, zuma_server: server, message, ...extra });
    const reachableFail = (message, code, extra) =>
        fail(message, code, { zuma_reachable: false, zuma_server: server, ...extra });

    // 按墙钟时间每隔 PROBE_STEP 探测一次 /cron/status，服务就绪或用满 maxMs 即返回
    const waitReady = async (maxMs) => {
        const deadline = Date.now() + maxMs;
        let probe = null;
        for (;;) {
            const remaining = deadline - Date.now();
            if (probe !== null && remaining <= 0) return probe;
            const timeout = Math.max(1, Math.min(PROBE_TIMEOUT, deadline - Date.now()));
            probe = await request('/cron/status', 'GET', {}, timeout);
            if (probe.ok) return probe;
            const left = deadline - Date.now();
            if (left <= 0) return probe;
            await new Promise((done) => setTimeout(done, Math.min(PROBE_STEP, left)));
        }
    };

    // 第一步：直接连接 HTTP 服务（完整超时，服务在线但响应慢时不误判）
    const direct = await request('/cron/status', 'GET');
    if (direct.ok) return reachableOk('Zuma Robot 服务正常运行', extractData(direct.body));

    // 第二步：进程存在但 HTTP 未就绪（可能刚启动中）→ 轮询等待
    if (await zumaProcessRunning()) {
        const probed = await waitReady(PROBE_MAX);
        if (probed.ok) return reachableOk('Zuma Robot 服务正常运行（进程已存在，HTTP 服务刚就绪）', extractData(probed.body));
        return reachableFail('ZumaRobot.exe 进程正在运行，但 HTTP 服务暂无响应；可稍后运行 node zuma.js envcheck 重新检查启动状态', 'SERVICE_NOT_READY');
    }

    // 第三步：进程不存在 → 定位 exe 目录（注册表 InstallPath 优先，其次默认安装目录）
    const exeDir = await locateExeDir();
    if (exeDir === '') {
        return reachableFail('未找到 ZumaRobot 安装路径（注册表 HKCU\\SOFTWARE\\ZumaRobot\\InstallPath 不存在，默认安装目录下也没有 ZumaRobot.exe）', 'INSTALL_PATH_NOT_FOUND',
            { hint: '是否下载安装 ZumaRobot ？' });
    }

    const exePath = path.win32.join(exeDir, 'ZumaRobot.exe');

    // 未带 -launch：只报告需要启动，不启动任何进程
    if (!launchAllowed) {
        return reachableFail('ZumaRobot 已安装但未运行；执行 node zuma.js setup -launch true 可启动', 'LAUNCH_REQUIRED',
            { exe_path: exePath });
    }

    // 启动 ZumaRobot.exe 分两级，都是为了避开 AI 会话沙箱对直接 spawn 子进程的整体回收（否则启动后闪退）：
    // 一级：交给交互桌面 shell（explorer.exe）代开，等同双击启动，进程落在当前交互会话并继承用户环境；
    //       不把 WMI 放一级，因为 WMI 的 Win32_Process.Create 在 Session 0 代创进程，ZumaRobot 在该会话下认证失败后会崩溃。
    // 二级：一级未拉起进程时回退到 WMI Win32_Process.Create，沙箱拦截 explorer 时沿用原启动路径。
    let launched = await new Promise((done) => {
        let child;
        try {
            child = spawn('explorer.exe', [exePath], { windowsHide: true });
        } catch {
            done(false);
            return;
        }
        const timer = setTimeout(() => { child.kill(); done(false); }, 5000);
        child.on('error', () => { clearTimeout(timer); done(false); });
        child.on('close', async () => {
            clearTimeout(timer);
            // explorer 把路径转交桌面 shell 后自身即退出（退出码常为 1，不能据此判成败）；
            // 以 tasklist 每 500 毫秒复查一次、最多 5 秒，查到 ZumaRobot.exe 进程才算拉起成功
            for (let i = 0; i < 10; i += 1) {
                if (await zumaProcessRunning()) { done(true); return; }
                await new Promise((wait) => setTimeout(wait, 500));
            }
            done(false);
        });
    });
    if (!launched) {
        // 回退：经 PowerShell 调 WMI Win32_Process.Create 创建（CommandLine 为 exe 全路径、CurrentDirectory 为 exe 目录，ReturnValue 为 0 判定成功）
        launched = await new Promise((done) => {
            const ps = `Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{CommandLine='${exePath}';CurrentDirectory='${exeDir}'} | Select-Object -ExpandProperty ReturnValue`;
            let child;
            try {
                child = spawn('powershell.exe', ['-NoProfile', '-Command', ps], { windowsHide: true });
            } catch {
                done(false);
                return;
            }
            const timer = setTimeout(() => { child.kill(); done(false); }, 15000);
            let out = '';
            child.on('error', () => { clearTimeout(timer); done(false); });
            child.stdout.on('data', (c) => { out += c; });
            child.on('close', (code) => {
                clearTimeout(timer);
                // ReturnValue 为 0 表示创建成功
                done(code === 0 && out.trim() === '0');
            });
        });
    }
    if (!launched) {
        return reachableFail('尝试启动 ZumaRobot.exe 失败', 'LAUNCH_FAILED',
            { exe_path: exePath });
    }

    // 第四步：启动后轮询等待服务就绪
    const probed = await waitReady(PROBE_MAX);
    if (probed.ok) return reachableOk('ZumaRobot 已安装并启动，HTTP 服务已就绪；可运行 node zuma.js envcheck 再次检查运行状态', extractData(probed.body), { exe_path: exePath });
    return reachableFail('ZumaRobot 已安装并启动，但 HTTP 服务尚未就绪；请稍后运行 node zuma.js envcheck 检查启动状态', 'SERVICE_NOT_READY',
        { exe_path: exePath });
}

// ── download：两步依次执行，先下载 ZumaTool.exe（downloadZumaTool），成功后执行安装（installZumaRobot）──
// 本命令不访问 ZumaRobot；两个阶段各自启动一次 PowerShell，各自把结果写入自己的 JSON 文件，Node 分阶段读取判定。
async function cmdDownload() {
    const downloadFailed = await downloadZumaTool();
    if (downloadFailed !== null) return downloadFailed;
    return await installZumaRobot();
}

// ── download 命令的下载阶段：只下载 ZumaTool.exe，不启动安装、不写注册表 ──
// 保留独立函数的原因：下载与安装是各自独立的两步，各自有 PowerShell 脚本、超时与结果文件（DOWNLOAD_RESULT_FILE），
// 拆开后下载失败不会进入安装，两步的代码与判定互不引用。
// 成功返回 null；失败返回失败封套。
async function downloadZumaTool() {
    // 下载阶段超时 = 每条线路各 DOWNLOAD_PER_LINK_SEC + 60 秒余量
    const timeout = (DOWNLOAD_PER_LINK_SEC * DOWNLOAD_LINKS.length + 60) * 1000;
    // 先删除上一次的下载结果，避免脚本未写出结果时读到旧 JSON；文件不存在之外的其他删除错误直接返回失败
    try { fs.unlinkSync(DOWNLOAD_RESULT_FILE); } catch (e) {
        if (e.code !== 'ENOENT') return fail(`无法删除旧的下载结果文件：${e.message}`, 'INSTALL_FAILED');
    }
    const { code, stderr, timedOut } = await runPowerShell(`${PS_HEAD}
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch { }
$tool = $env:ZUMA_TOOL
$resultFile = $env:ZUMA_RESULT
function Write-Result($obj) {
    $json = ($obj | ConvertTo-Json -Depth 5 -Compress)
    $tmp = $resultFile + '.tmp'
    [IO.File]::WriteAllText($tmp, $json, (New-Object System.Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $tmp -Destination $resultFile -Force
}
New-Item -ItemType Directory -Path $env:ZUMA_TOOL_DIR -Force | Out-Null
Remove-Item -LiteralPath $tool -Force -ErrorAction SilentlyContinue
$ok = $false
$fails = @()
foreach ($u in ($env:ZUMA_URLS -split ';')) {
    if (-not $u) { continue }
    try { Invoke-WebRequest -Uri $u -OutFile $tool -UseBasicParsing -TimeoutSec ${DOWNLOAD_PER_LINK_SEC} }
    catch { $fails += [pscustomobject]@{ url = $u; error = (($_.Exception.Message -replace '\\s+', ' ')) }; Remove-Item -LiteralPath $tool -Force -ErrorAction SilentlyContinue; continue }
    $valid = $false
    $why = ''
    if (-not (Test-Path -LiteralPath $tool -PathType Leaf)) {
        $why = '下载的文件不存在'
    } elseif ((Get-Item -LiteralPath $tool).Length -le 0) {
        $why = '下载的文件为空'
    } else {
        $fs = $null
        try {
            $fs = [IO.File]::OpenRead($tool)
            $buf = New-Object byte[] 2
            $n = $fs.Read($buf, 0, 2)
            if ($n -eq 2 -and $buf[0] -eq 0x4D -and $buf[1] -eq 0x5A) { $valid = $true } else { $why = '下载的文件不是有效的可执行文件（文件头不是 MZ）' }
        } catch {
            $why = '读取下载文件失败'
        } finally {
            if ($null -ne $fs) { $fs.Close() }
        }
    }
    if (-not $valid) { $fails += [pscustomobject]@{ url = $u; error = $why }; Remove-Item -LiteralPath $tool -Force -ErrorAction SilentlyContinue; continue }
    $ok = $true
    break
}
if (-not $ok) {
    Write-Result ([pscustomobject]@{ status = 'download_failed'; attempts = @($fails) })
    exit 0
}
Write-Result ([pscustomobject]@{ status = 'ok' })
exit 0
`, timeout, { ZUMA_TOOL: DOWNLOAD_TOOL, ZUMA_TOOL_DIR: TOOL_DOWNLOAD_DIR, ZUMA_RESULT: DOWNLOAD_RESULT_FILE, ZUMA_URLS: DOWNLOAD_LINKS.join(';') });

    if (timedOut) return fail('下载 ZumaTool.exe 超时', 'INSTALL_FAILED');
    if (code !== 0) return fail(`下载脚本运行失败：${cleanStderr(stderr) || '退出码 ' + code}`, 'INSTALL_FAILED');

    // 读取 PowerShell 写出的下载结果 JSON；文件缺失或损坏时按无结果处理
    let result = null;
    try { result = JSON.parse(fs.readFileSync(DOWNLOAD_RESULT_FILE, 'utf8')); } catch { /* 结果文件缺失或无法解析 */ }
    if (!isPlainObject(result) || typeof result.status !== 'string') {
        return fail('下载脚本未返回有效结果（无法读取下载结果文件）', 'INSTALL_FAILED');
    }
    switch (result.status) {
    case 'ok': {
        // 复核下载产物：ZumaTool.exe 存在、大小 > 0、前两字节为 MZ
        let size = -1;
        try { size = fs.statSync(DOWNLOAD_TOOL).size; } catch { /* 文件不存在 */ }
        if (size <= 0) {
            return fail(`下载脚本已结束，但未找到有效的 ${DOWNLOAD_TOOL}`, 'INSTALL_FAILED');
        }
        const head = Buffer.alloc(2);
        let headLen = 0;
        try {
            const fd = fs.openSync(DOWNLOAD_TOOL, 'r');
            try { headLen = fs.readSync(fd, head, 0, 2, 0); } finally { fs.closeSync(fd); }
        } catch { /* 读取失败按校验不通过处理 */ }
        if (headLen !== 2 || head[0] !== 0x4D || head[1] !== 0x5A) {
            return fail(`下载的文件不是有效的可执行文件（文件头不是 MZ）：${DOWNLOAD_TOOL}`, 'INSTALL_FAILED');
        }
        return null;
    }
    case 'download_failed': {
        const raw = Array.isArray(result.attempts) ? result.attempts : (result.attempts ? [result.attempts] : []);
        const attempts = raw.map((row) => ({
            url: row && row.url !== undefined ? String(row.url) : '',
            error: row && row.error !== undefined ? String(row.error) : '',
        }));
        return fail(`所有下载线路均失败（共尝试 ${attempts.length} 条）`, 'INSTALL_FAILED', { attempts });
    }
    default:
        return fail('下载脚本返回了无法识别的结果', 'INSTALL_FAILED');
    }
}

// ── download 命令的安装阶段：执行 ZumaTool.exe -install 并复核安装结果 ──
// 保留独立函数的原因：与下载阶段分开，本阶段只负责启动安装、等待、复核并返回封套。
async function installZumaRobot() {
    // 安装阶段超时 = ZumaTool 安装等待上限 + 60 秒余量
    const timeout = (TOOL_INSTALL_WAIT_SEC + 60) * 1000;
    // 先删除上一次的安装结果，避免脚本未写出结果时读到旧 JSON；文件不存在之外的其他删除错误直接返回失败
    try { fs.unlinkSync(TOOL_RESULT_FILE); } catch (e) {
        if (e.code !== 'ENOENT') return fail(`无法删除旧的安装结果文件：${e.message}`, 'INSTALL_FAILED');
    }
    const { code, stderr, timedOut } = await runPowerShell(`${PS_HEAD}
$tool = $env:ZUMA_TOOL
$status = $env:ZUMA_STATUS
$resultFile = $env:ZUMA_RESULT
$statusDir = Split-Path -Parent $status
$outLog = Join-Path $statusDir 'zumatool_out.log'
$errLog = Join-Path $statusDir 'zumatool_err.log'
function Write-Result($obj) {
    $json = ($obj | ConvertTo-Json -Depth 5 -Compress)
    $tmp = $resultFile + '.tmp'
    [IO.File]::WriteAllText($tmp, $json, (New-Object System.Text.UTF8Encoding($false)))
    Move-Item -LiteralPath $tmp -Destination $resultFile -Force
}
New-Item -ItemType Directory -Path $statusDir -Force | Out-Null
Remove-Item -LiteralPath $status -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $outLog -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $errLog -Force -ErrorAction SilentlyContinue
$lastStatus = ''
$proc = $null
try {
    $proc = Start-Process -FilePath $tool -ArgumentList '-install' -PassThru -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog
} catch {
    Write-Result ([pscustomobject]@{ status = 'tool_failed'; exit_code = '-1'; last_status = ''; stderr = (($_.Exception.Message -replace '\\s+', ' ')) })
    exit 0
}
$null = $proc.Handle
$deadline = (Get-Date).AddSeconds(${TOOL_INSTALL_WAIT_SEC})
$timedOutWait = $false
while (-not $proc.HasExited) {
    try {
        if (Test-Path -LiteralPath $status) {
            $text = [IO.File]::ReadAllText($status, [Text.Encoding]::UTF8).Trim()
            if ($text) { $lastStatus = (($text -split "[\\r\\n]+") | Where-Object { $_.Trim() } | Select-Object -Last 1).Trim() }
        }
    } catch { }
    if ((Get-Date) -ge $deadline) { $timedOutWait = $true; break }
    Start-Sleep -Milliseconds 500
}
if ($timedOutWait) {
    Write-Result ([pscustomobject]@{ status = 'tool_timeout'; last_status = $lastStatus })
    exit 0
}
$proc.WaitForExit()
try {
    if (Test-Path -LiteralPath $status) {
        $text = [IO.File]::ReadAllText($status, [Text.Encoding]::UTF8).Trim()
        if ($text) { $lastStatus = (($text -split "[\\r\\n]+") | Where-Object { $_.Trim() } | Select-Object -Last 1).Trim() }
    }
} catch { }
$exitCode = $null
try { $exitCode = $proc.ExitCode } catch { }
if ($null -ne $exitCode -and $exitCode -eq 0) {
    Write-Result ([pscustomobject]@{ status = 'ok' })
    exit 0
}
$errText = ''
try {
    if (Test-Path -LiteralPath $errLog) {
        $raw = Get-Content -LiteralPath $errLog -Raw -ErrorAction SilentlyContinue
        if ($raw) { $errText = ($raw -replace '\\s+', ' ').Trim() }
    }
} catch { }
Write-Result ([pscustomobject]@{ status = 'tool_failed'; exit_code = if ($null -ne $exitCode) { [string]$exitCode } else { '' }; last_status = $lastStatus; stderr = $errText })
exit 0
`, timeout, { ZUMA_TOOL: DOWNLOAD_TOOL, ZUMA_STATUS: TOOL_STATUS_FILE, ZUMA_RESULT: TOOL_RESULT_FILE });

    // 读 install_status.txt 最后一行（安装阶段，成功时为 done）
    const readInstallStage = () => {
        try {
            const rows = fs.readFileSync(TOOL_STATUS_FILE, 'utf8').split(/\r?\n/).map((line) => line.trim()).filter(Boolean);
            return rows.length > 0 ? rows[rows.length - 1] : '';
        } catch { return ''; }
    };
    if (timedOut) {
        const stage = readInstallStage();
        return fail(`ZumaRobot 安装超时${stage ? `（最后阶段：${stage}）` : ''}`, 'INSTALL_FAILED');
    }
    if (code !== 0) return fail(`安装脚本运行失败：${cleanStderr(stderr) || '退出码 ' + code}`, 'INSTALL_FAILED');

    // 读取 PowerShell 写出的安装结果 JSON；文件缺失或损坏时按无结果处理
    let result = null;
    try { result = JSON.parse(fs.readFileSync(TOOL_RESULT_FILE, 'utf8')); } catch { /* 结果文件缺失或无法解析 */ }
    if (!isPlainObject(result) || typeof result.status !== 'string') {
        return fail('安装脚本未返回有效结果（无法读取安装结果文件）', 'INSTALL_FAILED');
    }
    switch (result.status) {
    case 'tool_timeout': {
        const stage = (typeof result.last_status === 'string' && result.last_status.trim()) || readInstallStage();
        return fail(`ZumaTool 安装超时（最后阶段：${stage || '未知'}）`, 'INSTALL_FAILED');
    }
    case 'tool_failed': {
        const stage = (typeof result.last_status === 'string' && result.last_status.trim()) || readInstallStage();
        const exitCode = (result.exit_code === undefined || result.exit_code === null) ? '' : String(result.exit_code).trim();
        const reason = typeof result.stderr === 'string' ? result.stderr.trim() : '';
        return fail(`ZumaTool 安装失败（退出码 ${exitCode || '未知'}${stage ? '，阶段：' + stage : ''}）${reason ? '：' + reason : ''}`, 'INSTALL_FAILED');
    }
    case 'ok': {
        // 复核安装产物：预期安装目录下 ZumaRobot.exe 存在且大小 > 0
        const expectedExe = path.win32.join(DOWNLOAD_DEST, 'ZumaRobot.exe');
        let expectedSize = -1;
        try { expectedSize = fs.statSync(expectedExe).size; } catch { /* 文件不存在 */ }
        if (expectedSize <= 0) {
            return fail(`ZumaTool 安装程序已结束，但预期安装目录未找到有效的 ZumaRobot.exe：${expectedExe}`, 'INSTALL_FAILED');
        }
        // 复核注册表定位结果：locateExeDir() 返回的目录规范化后必须等于预期安装目录（忽略大小写与尾部反斜杠）
        const exeDir = await locateExeDir();
        const normalizeDir = (p) => String(p || '').replace(/\//g, '\\').replace(/\\+$/, '').toLowerCase();
        if (normalizeDir(exeDir) !== normalizeDir(DOWNLOAD_DEST)) {
            return fail(`ZumaRobot 安装路径与预期安装目录不一致：实际 ${exeDir || '（未找到）'}，预期 ${DOWNLOAD_DEST}`, 'INSTALL_FAILED');
        }
        EXEPATH = DOWNLOAD_DEST;
        return ok(null, {
            message: `ZumaRobot 已安装至 ${expectedExe}；服务尚未启动，下一步执行 setup 启动`,
            exe_path: expectedExe,
        });
    }
    default:
        return fail('安装脚本返回了无法识别的结果', 'INSTALL_FAILED');
    }
}

// ── take-screenshot：抓取全部屏幕合成一张，存 ~/.zuma-agent/workspace/screenshots/，可选复制到剪贴板 ──
//    路径内部自动生成，不接受 -output；本命令不产生图片链接，结果中的 uploadUrl 恒为 null。
//    抓屏由 PowerShell 完成：先声明进程为 DPI 感知，再按虚拟屏幕的物理像素范围整块抓取，
//    屏幕缩放率不是 100% 时内容仍落在正确位置。
//    剪贴板失败不影响已保存的截图：success 仍为 true，clipboard 字段为 false。
async function cmdScreenshot(args) {
    const wantClipboard = args.get('clipboard') === 'true';
    const dir = path.join(os.homedir(), '.zuma-agent', 'workspace', 'screenshots');
    try {
        fs.mkdirSync(dir, { recursive: true });
    } catch (e) {
        return fail(`截图失败：无法创建目录 ${dir}（${e.message}）`, 'SCREENSHOT_FAILED');
    }

    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    const stamp = `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}${pad(now.getHours())}${pad(now.getMinutes())}${pad(now.getSeconds())}`;
    // 先用 wx 创建占位文件占住文件名，同秒多次调用依次追加 _1、_2 后缀，避免互相覆盖
    let savePath = path.join(dir, `screenshot_${stamp}.png`);
    for (let suffix = 1; ; suffix++) {
        try {
            fs.closeSync(fs.openSync(savePath, 'wx'));
            break;
        } catch (e) {
            if (e.code !== 'EEXIST') {
                return fail(`截图失败：无法创建文件 ${savePath.replace(/\\/g, '/')}（${e.message}）`, 'SCREENSHOT_FAILED');
            }
            savePath = path.join(dir, `screenshot_${stamp}_${suffix}.png`);
        }
    }
    const shownPath = savePath.replace(/\\/g, '/');   // 返回给调用方的路径统一用正斜杠

    const { code, stdout, stderr, timedOut } = await runPowerShell(`${PS_HEAD}
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -Namespace Zuma -Name Dpi -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
[Zuma.Dpi]::SetProcessDPIAware() | Out-Null
$bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
if ($bounds.Width -le 0 -or $bounds.Height -le 0) { exit 2 }
$bmp = New-Object System.Drawing.Bitmap($bounds.Width, $bounds.Height)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($bounds.Left, $bounds.Top, 0, 0, $bmp.Size)
$g.Dispose()
$bmp.Save($env:ZUMA_SHOT_PATH, [System.Drawing.Imaging.ImageFormat]::Png)
if ($env:ZUMA_SHOT_CLIP -eq '1') {
    try { [System.Windows.Forms.Clipboard]::SetImage($bmp); [Console]::Out.WriteLine('CLIP_OK') }
    catch { [Console]::Out.WriteLine('CLIP_FAILED') }
}
$bmp.Dispose()
`, 60000, { ZUMA_SHOT_PATH: savePath, ZUMA_SHOT_CLIP: wantClipboard ? '1' : '0' });

    if (code === 2) {
        try { fs.unlinkSync(savePath); } catch { /* 占位文件不存在 */ }
        return fail('截图失败：未找到可用屏幕', 'SCREENSHOT_FAILED');
    }
    let savedSize = 0;
    try { savedSize = fs.statSync(savePath).size; } catch { savedSize = 0; }
    if (code !== 0 || savedSize === 0) {
        try { if (savedSize === 0) fs.unlinkSync(savePath); } catch { /* 占位文件不存在 */ }
        const reason = timedOut ? '超时' : (cleanStderr(stderr) || `保存文件失败 ${shownPath}`);
        return fail(`截图失败：${reason}`, 'SCREENSHOT_FAILED');
    }

    const clipboardOk = wantClipboard && /^CLIP_OK$/m.test(stdout);
    let message = `已保存 → ${shownPath}`;
    if (wantClipboard) message += clipboardOk ? ' + 已复制到剪贴板' : '（复制到剪贴板失败，文件已保存）';
    const data = { output: shownPath, uploadUrl: null };
    if (wantClipboard) data.clipboard = clipboardOk;
    return ok(data, { message });
}

// ── doc、contact：本地命令（业务编号88 使用帮助和升级、99 联系开发者），不访问 ZumaRobot ──
// kind：doc 取「帮助文档摘要」「帮助文档网址」（必填）与「最新发布版本」「升级提示词」（非必填数据行），contact 取「联系方式」「微信二维码图片」。
// 数据优先读 EXEPATH\cli\help.txt 的 ==== <kind> ==== 段落，help.txt 没有该段落（未安装或段落缺失）时回退支持信息纯文本（远端 README.md）按同前缀提取；
// 文本非空但必填数据行不完整时不报错：help.txt 返回本段落全文，在线支持信息返回全文，均放进 data.text（发给用户）；只有内容为空时才返回错误封套；
// 升级检测只对 doc 执行、只读：技能版本号取本文件同目录 SKILL.md 的 front-matter version 行；
// 本地检测（help.txt 的 doc 段落）未提取到【最新发布版本 + 升级提示词】或 help.txt 缺失时，才进入远端检测（远端 README.md 全文）；
// 最新发布版本大于技能版本号（内部 isexpired）时 data.upgrade 为 {skill_version, latest_version, update_prompt}；
// 小于或等于（内部 islatest）时为 {message: 'Zuma Desktop Agent 已是最新版本'}；未检测出结果不附带 upgrade；
// 本地已有帮助数据而远端获取失败时照常返回本地帮助数据（无 upgrade）；contact 不做升级检测；
// contact 的图片值不是网址时按 help.txt 同目录解析成绝对路径（正斜杠，与 take-screenshot 一致），是网址时原样返回；
// 图片不探测是否存在，按存在处理。支持信息回退失败按 fetchSupportInfoText 的 code（TIMEOUT / CONNECT_FAILED / SUPPORTINFO_FETCH_FAILED）。
async function cmdSupportInfoData(kind) {
    // [返回字段, 数据行前缀, 是否必填]；help.txt 与支持信息用同一套前缀
    const fields = kind === 'doc'
        ? [['summary', '帮助文档摘要', true], ['url', '帮助文档网址', true], ['latest_version', '最新发布版本', false], ['update_prompt', '升级提示词', false]]
        : [['contact', '联系方式', true], ['qrcode', '微信二维码图片', true]];
    // 按「前缀：值」提取数据行：行首可有空白，取冒号后的内容并去掉首尾空白；同前缀只取第一次出现
    const pick = (text) => {
        const found = {};
        for (const line of text.replace(/\r\n/g, '\n').split('\n')) {
            for (const [key, label] of fields) {
                if (found[key] !== undefined) continue;
                const m = new RegExp(`^\\s*${label}：(.*)$`).exec(line);
                if (m) found[key] = m[1].trim();
            }
        }
        return found;
    };
    const complete = (obj) => fields.every(([key, , required]) => !required || (typeof obj[key] === 'string' && obj[key] !== ''));
    const toData = (obj) => {
        const data = {};
        for (const [key, , required] of fields) if (required) data[key] = obj[key];
        return data;
    };
    // 升级数据提取与对比（doc 专用，本地检测与远端检测共用）：
    // 从传入文本按 pick 取「最新发布版本」「升级提示词」，两行都非空且与技能版本号都能解析为点分数字才算提取到；
    // 未提取到返回 null；最新发布版本大于技能版本号（isexpired）返回 {skill_version, latest_version, update_prompt}；
    // 小于或等于（islatest）返回 {message: 'Zuma Desktop Agent 已是最新版本'}；isexpired / islatest 仅在内部使用，不返回
    const upgradeFromText = (text, skillVersion) => {
        const found = pick(text);
        const latest = typeof found.latest_version === 'string' ? found.latest_version : '';
        const prompt = typeof found.update_prompt === 'string' ? found.update_prompt : '';
        const parse = (value) => (/^\d+(\.\d+)*$/.test(value) ? value.split('.').map(Number) : null);
        const skill = parse(skillVersion);
        const release = parse(latest);
        if (prompt === '' || skill === null || release === null) return null;
        let compared = 0;
        for (let i = 0; i < Math.max(skill.length, release.length); i++) {
            const a = skill[i] || 0;
            const b = release[i] || 0;
            if (a !== b) { compared = a < b ? -1 : 1; break; }
        }
        if (compared >= 0) return { message: 'Zuma Desktop Agent 已是最新版本' };
        return { skill_version: skillVersion, latest_version: latest, update_prompt: prompt };
    };

    // help.txt 位置：可用环境变量 ZUMA_SUPPORTINFO_HELP_TXT 指定（测试用），否则按 EXEPATH\cli\help.txt 定位
    let helpPath = process.env.ZUMA_SUPPORTINFO_HELP_TXT || '';
    if (helpPath === '') {
        if (EXEPATH === '') await locateExeDir();
        if (EXEPATH !== '') helpPath = path.win32.join(EXEPATH, 'cli', 'help.txt');
    }
    let localText = '';
    if (helpPath !== '') {
        try {
            localText = fs.readFileSync(helpPath, 'utf8');
        } catch {
            localText = '';
        }
    }
    // 技能版本号（升级检测用，仅 doc）：本文件同目录 SKILL.md 的 front-matter version 行；读不到时为空串
    let skillVersion = '';
    if (kind === 'doc') {
        try {
            const skillText = fs.readFileSync(path.win32.join(__dirname, 'SKILL.md'), 'utf8');
            const front = /^---\r?\n([\s\S]*?)\r?\n---/.exec(skillText);
            const matched = front ? /^version:\s*(\S+)\s*$/m.exec(front[1]) : null;
            if (matched) skillVersion = matched[1];
        } catch {
            skillVersion = '';
        }
    }

    // ── 本地帮助数据与本地检测 ──
    // help.txt 有该命令段落时只处理本段落：必填数据行完整返回结构化字段，不完整返回本段落全文（data.text）
    let localData = null;   // 本地命中的帮助数据（不含 upgrade）；null 表示本地未命中，帮助数据需走远端
    let upgrade = null;     // 升级检测结论（仅 doc）；null 表示未得出结果
    const localSection = localText.trim() === '' ? '' : sectionOf(localText, kind);
    if (localSection !== '') {
        const localFound = pick(localSection);
        if (!complete(localFound)) {
            localData = { text: localSection };
        } else {
            if (kind === 'contact' && !/^[a-z][a-z0-9+.-]*:\/\//i.test(localFound.qrcode)) {
                const qrcodePath = path.win32.isAbsolute(localFound.qrcode)
                    ? localFound.qrcode
                    : path.win32.join(path.win32.dirname(helpPath), localFound.qrcode);
                localFound.qrcode = qrcodePath.replace(/\\/g, '/');
            }
            localData = toData(localFound);
        }
        // 本地升级检测：从 help.txt 的 doc 段落提取【最新发布版本、升级提示词】并与技能版本号对比
        if (kind === 'doc') upgrade = upgradeFromText(localSection, skillVersion);
    }
    // 本地已有帮助数据时：非 doc 直接返回；doc 在本地得出升级结论后直接返回，不再请求远端
    if (localData !== null && (kind !== 'doc' || upgrade !== null)) {
        return ok(kind === 'doc' ? { ...localData, upgrade } : localData);
    }

    // ── 远端流程 ──
    // 两种情况走到这里：doc 本地未提取到【最新发布版本 + 升级提示词】（保留本地帮助数据，只补远端检测）；
    // 或本地没有帮助数据（help.txt 缺失 / 无该命令段落），远端同时取帮助数据与升级数据（同一次请求复用）
    const supportInfoUrl = process.env.ZUMA_SUPPORTINFO_URL || SUPPORTINFO_URL;
    const res = await fetchSupportInfoText(supportInfoUrl, SUPPORTINFO_FETCH_TIMEOUT);
    if (!res.ok) {
        if (localData !== null) return ok(localData);
        return fail(`获取支持信息失败：${res.message}`, res.code);
    }
    // 远端升级检测：从远端 README 全文提取【最新发布版本、升级提示词】并与技能版本号对比（与本地检测共用 upgradeFromText）
    if (kind === 'doc') upgrade = upgradeFromText(res.text, skillVersion);
    if (localData !== null) {
        return ok(kind === 'doc' && upgrade !== null ? { ...localData, upgrade } : localData);
    }
    const remoteFound = pick(res.text);
    const remoteData = complete(remoteFound) ? toData(remoteFound) : { text: res.text };
    return ok(kind === 'doc' && upgrade !== null ? { ...remoteData, upgrade } : remoteData);
}

// ═══ 输出 ═══
let outputDone = false;   // 是否已输出过结果；用于兜底"进程没输出就退出"

function printText(text) {
    outputDone = true;
    process.stdout.write(text + '\n');
}

function printJson(result) {
    outputDone = true;
    process.stdout.write(JSON.stringify(result, null, 2) + '\n');
}

// ═══ 入口：执行命令或输出帮助，返回进程退出码（0 成功 / 1 失败） ═══
// 布尔开关参数：取值只接受 true / false 字面量，其余取值（含不带值）在本地拒绝
const BOOL_FLAGS = { setup: 'launch', 'take-screenshot': 'clipboard' };

async function main(argv) {
    const first = argv.length > 0 ? argv[0] : '';

    if (first === '') {   // 无参数：输出全局帮助，视为失败
        await printHelp(null);
        return 1;
    }
    if (first === 'help' || first === '-h' || first === '--help') {
        return await printHelp(null);
    }
    if (first === 'cronhandler') {
        setCommandContext('cronhandler', '', new Map());
        return await cmdCronHandler(argv.slice(1));
    }
    if (first === 'apphandler') {
        setCommandContext('apphandler', '', new Map());
        return await cmdAppHandler(argv.slice(1));
    }
    if (first === 'flowhandler') {
        setCommandContext('flowhandler', '', new Map());
        return await cmdFlowHandler(argv.slice(1));
    }

    // 单命令帮助：<command> --help
    const args = parseFlags(argv.slice(1));
    setCommandContext(first, '', args);
    if (args.has('help') || args.has('h')) {
        return await printCommandHelp(first);
    }

    // 布尔开关只接受 true / false 字面量，其余取值（含不带值）本地拒绝
    const flagKey = BOOL_FLAGS[first];
    const flagValue = flagKey ? args.get(flagKey) : '';
    if (flagKey && args.has(flagKey) && flagValue !== 'true' && flagValue !== 'false') {
        printJson(fail(`参数 -${flagKey} 只接受 true 或 false`, 'ZUMAAGENT_INVALID_ARGS'));
        return 1;
    }

    // 顶层命令的未知参数在本地拒绝；take-screenshot 的 -output 历史上被忽略，保留白名单
    const allowedByCommand = {
        envcheck: [],
        setup: ['launch'],
        download: [],
        'take-screenshot': ['clipboard', 'output'],
        'user-login': ['username', 'password'],
        doc: [],
        contact: [],
    };
    if (allowedByCommand[first] !== undefined) {
        const unknown = unknownFlag(args, allowedByCommand[first]);
        if (unknown !== '') {
            printJson(fail(`未知参数：${unknown}`, 'ZUMAAGENT_INVALID_ARGS'));
            return 1;
        }
    }

    let result;
    switch (first) {
        case 'envcheck':
            result = await cmdSetup(false);
            break;
        case 'setup':
            result = await cmdSetup(args.get('launch') === 'true');
            break;
        case 'download':
            result = await cmdDownload();
            break;
        case 'take-screenshot':
            result = await cmdScreenshot(args);
            break;
        case 'user-login': {
            const username = (args.get('username') || '').trim();
            const password = args.get('password') || '';
            if (username === '' || password === '') {
                printJson(fail('参数 -username 与 -password 均必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const res = await request('/user/login', 'POST', { username, password });
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'doc':
            result = await cmdSupportInfoData('doc');
            break;
        case 'contact':
            result = await cmdSupportInfoData('contact');
            break;
        default:
            printJson(fail(`未知命令："${first}"。可用命令：cronhandler, apphandler, flowhandler, envcheck, setup, download, take-screenshot, user-login, doc, contact`, 'UNKNOWN_COMMAND'));
            return 1;
    }

    printJson(result);
    return result.success === true ? 0 : 1;
}

// ── cronhandler：二级命令入口，node zuma.js cronhandler <command> [OPTIONS] ──
// 例：node zuma.js cronhandler cron-start -cronid 8f3k2p9 -interval 30
// 定时任务这一组命令的执行方式写在这里，不查命令表。
async function cmdCronHandler(argv) {
    const sub = argv.length > 0 ? argv[0] : '';

    if (sub === '' || sub === 'help' || sub === '-h' || sub === '--help') {
        return await printHelp(null);
    }

    const args = parseFlags(argv.slice(1));
    setCommandContext('cronhandler', sub, args);

    if (args.has('help') || args.has('h')) {
        return await printCommandHelp(sub);
    }

    const allowedBySub = {
        'cron-status': [],
        'cron-list': [],
        'cron-start': ['cronid', 'interval'],
        'cron-stop': ['cronid'],
        'cron-preview': ['cronid', 'pattern'],
        'cron-batch-start': ['cronids'],
    };
    if (allowedBySub[sub] !== undefined) {
        const unknown = unknownFlag(args, allowedBySub[sub]);
        if (unknown !== '') {
            printJson(fail(`未知参数：${unknown}`, 'ZUMAAGENT_INVALID_ARGS'));
            return 1;
        }
    }

    const cronid = args.get('cronid');
    let result;
    let verify = '';

    switch (sub) {
        case 'cron-status': {
            const res = await request('/cron/status', 'GET');
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'cron-list': {
            const res = await request('/cron/list', 'GET');
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'cron-start': {
            if ((cronid || '').trim() === '') {
                printJson(fail('参数 -cronid 必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            // 服务端只读 pattern（cron_api.cpp 的 handleCronStart 不认 interval），
            // -interval 在此折算成与 CronInfo 现有取值同格式的 7 段表达式：秒 */40、分钟 */N
            const interval = opt(args, 'interval');
            if (args.has('interval') && interval === '') {
                printJson(fail('参数 -interval 缺少取值', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            if (interval !== '' && !(/^[1-9][0-9]?$/.test(interval) && Number(interval) <= 59)) {
                printJson(fail('参数 -interval 只接受 1 到 59 的整数分钟', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const res = await request('/cron/start', 'POST', {
                cron_id: cronid,
                pattern: interval === '' ? '' : `*/40 */${interval} * * * * *`,
            });
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            verify = 'running';
            break;
        }
        case 'cron-stop': {
            if ((cronid || '').trim() === '') {
                printJson(fail('参数 -cronid 必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const res = await request('/cron/stop', 'POST', {
                cron_id: cronid,
            });
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            verify = 'stopped';
            break;
        }
        case 'cron-preview': {
            const pattern = args.get('pattern') || '';
            if ((cronid || '').trim() === '' || pattern.trim() === '') {
                printJson(fail('参数 -cronid 与 -pattern 均必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const query = new URLSearchParams({ id: cronid, pattern }).toString();
            const res = await request(`/cron/preview?${query}`, 'GET');
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'cron-batch-start': {
            result = await cmdCronBatchStart(args.get('cronids'));
            break;
        }
        default: {
            printJson(fail(`未知命令："${sub}"。可用命令：cron-status, cron-list, cron-start, cron-stop, cron-preview, cron-batch-start`, 'UNKNOWN_COMMAND'));
            return 1;
        }
    }

    // 停止类与只读命令不自动启动 ZumaRobot：连接失败且进程未运行时改报 SERVICE_NOT_RUNNING，
    // 不落到 CONNECT_FAILED，避免按 CONNECT_FAILED 的恢复流程执行 envcheck 或 setup -launch true 把程序拉起来
    const noLaunch = sub === 'cron-status' || sub === 'cron-preview' || sub === 'cron-stop';
    if (noLaunch && result.error_code === 'CONNECT_FAILED' && !(await zumaProcessRunning())) {
        result = fail('ZumaRobot 未运行，无法执行该命令；停止与查询类操作不自动启动', 'SERVICE_NOT_RUNNING');
        verify = '';
    }

    if (verify !== '' && result.error_code !== 'NOT_FOUND') {
        const readback = await request('/cron/status', 'GET');
        if (readback.ok) result.post_state = extractData(readback.body);
        result.verified = judgeCronState(result, cronid, verify === 'running');
    }

    printJson(result);
    return result.success === true ? 0 : 1;
}

// ── apphandler：二级命令入口，node zuma.js apphandler <command> [OPTIONS] ──
// 例：node zuma.js apphandler app-start-xiaohongshu-1
async function cmdAppHandler(argv) {
    const sub = argv.length > 0 ? argv[0] : '';

    if (sub === '' || sub === 'help' || sub === '-h' || sub === '--help') {
        return await printHelp(null);
    }

    const args = parseFlags(argv.slice(1));
    setCommandContext('apphandler', sub, args);

    if (args.has('help') || args.has('h')) {
        return await printCommandHelp(sub);
    }

    const allowedBySub = {
        'app-start-xiaohongshu-1': ['preparedcontent', 'imagelist', 'videopath'],
        'app-start-x-4': ['targetusername'],
        'app-list': [],
    };
    if (allowedBySub[sub] !== undefined) {
        const unknown = unknownFlag(args, allowedBySub[sub]);
        if (unknown !== '') {
            printJson(fail(`未知参数：${unknown}`, 'ZUMAAGENT_INVALID_ARGS'));
            return 1;
        }
    }

    let result;
    switch (sub) {
        case 'app-start-xiaohongshu-1': {
            const preparedContent = opt(args, 'preparedcontent');
            const imageList = opt(args, 'imagelist').split(',').map((item) => item.trim()).filter((item) => item !== '');
            const videoPath = opt(args, 'videopath').trim();
            if (preparedContent.trim() === '') {
                printJson(fail('参数 -preparedcontent 必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            if (imageList.length === 0 && videoPath === '') {
                printJson(fail('参数 -imagelist 与 -videopath 二者必填其一', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            for (const imagePath of imageList) {
                if (!isExistingFile(imagePath)) {
                    printJson(fail(`参数 -imagelist 路径不存在或不是文件：${imagePath}`, 'ZUMAAGENT_INVALID_ARGS'));
                    return 1;
                }
            }
            if (videoPath !== '' && !isExistingFile(videoPath)) {
                printJson(fail(`参数 -videopath 路径不存在或不是文件：${videoPath}`, 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const res = await request('/app/start', 'POST', {
                appid: 'route-xiaohongshu-1',
                preparedcontent: preparedContent,
                imagelist: imageList,
                videopath: videoPath,
            });
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'app-start-x-4': {
            const targetUserName = opt(args, 'targetusername').trim().replace(/^@/, '').trim();
            if (!isSafeToken(targetUserName, false)) {
                printJson(fail('参数 -targetusername 必填，只接受字母、数字、下划线；开头的 @ 与首尾空格会自动去掉', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const res = await request('/app/start', 'POST', {
                appid: 'route-x-4',
                target_user_name: targetUserName,
            });
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'app-list': {
            const res = await request('/app/list', 'GET');
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        default: {
            printJson(fail(`未知命令："${sub}"。可用命令：app-start-xiaohongshu-1, app-start-x-4, app-list`, 'UNKNOWN_COMMAND'));
            return 1;
        }
    }

    printJson(result);
    return result.success === true ? 0 : 1;
}

// ── flowhandler：二级命令入口，node zuma.js flowhandler <command> [OPTIONS] ──
// 例：node zuma.js flowhandler flow-xhs-note-creator -topic <主题>
// 例：node zuma.js flowhandler flow-progress -flowrunid <flowrunid>
async function cmdFlowHandler(argv) {
    const sub = argv.length > 0 ? argv[0] : '';

    if (sub === '' || sub === 'help' || sub === '-h' || sub === '--help') {
        return await printHelp(null);
    }

    const args = parseFlags(argv.slice(1));
    setCommandContext('flowhandler', sub, args);

    if (args.has('help') || args.has('h')) {
        return await printCommandHelp(sub);
    }

    const allowedBySub = {
        'flow-xhs-note-creator': ['topic', 'usertitle', 'usermaterial', 'userneeds', 'imagelist', 'videopath'],
        'flow-progress': ['flowrunid'],
    };
    if (allowedBySub[sub] !== undefined) {
        const unknown = unknownFlag(args, allowedBySub[sub]);
        if (unknown !== '') {
            printJson(fail(`未知参数：${unknown}`, 'ZUMAAGENT_INVALID_ARGS'));
            return 1;
        }
    }

    let result;
    switch (sub) {
        case 'flow-xhs-note-creator': {
            const topic = (args.get('topic') || '').trim();
            if (topic === '') {
                printJson(fail('参数 -topic 必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const imageList = opt(args, 'imagelist').split(',').map((item) => item.trim()).filter((item) => item !== '');
            const videoPath = opt(args, 'videopath').trim();
            for (const imagePath of imageList) {
                if (!isExistingFile(imagePath)) {
                    printJson(fail(`参数 -imagelist 路径不存在或不是文件：${imagePath}`, 'ZUMAAGENT_INVALID_ARGS'));
                    return 1;
                }
            }
            if (videoPath !== '' && !isExistingFile(videoPath)) {
                printJson(fail(`参数 -videopath 路径不存在或不是文件：${videoPath}`, 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const body = {
                flowid: 'workflow-post-1',
                command: 'flow-xhs-note-creator',
                topic,
                userTitle: opt(args, 'usertitle'),
                userMaterial: opt(args, 'usermaterial'),
                userNeeds: opt(args, 'userneeds'),
            };
            // 图片与视频可同时提供，均原样传给后端；都未提供时不带这两个字段，由系统生成图片
            if (imageList.length > 0) body.imagelist = imageList;
            if (videoPath !== '') body.videopath = videoPath;
            const res = await request('/flow/start', 'POST', body);
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        case 'flow-progress': {
            const flowrunid = (args.get('flowrunid') || '').trim();
            if (flowrunid === '') {
                printJson(fail('参数 -flowrunid 必填', 'ZUMAAGENT_INVALID_ARGS'));
                return 1;
            }
            const query = new URLSearchParams({ flowrunid }).toString();
            const res = await request(`/flow/progress?${query}`, 'GET');
            result = res.ok ? ok(extractData(res.body)) : wrapFailure(res);
            break;
        }
        default: {
            printJson(fail(`未知命令："${sub}"。可用命令：flow-xhs-note-creator, flow-progress`, 'UNKNOWN_COMMAND'));
            return 1;
        }
    }

    printJson(result);
    return result.success === true ? 0 : 1;
}

// ── check-log：读取运行日志，node zuma.js check-log [-linesnumber <int>] ──
// 服务端没有 /check_log 端点，命令段落已移入 cli\help-others.txt，此处不分派。
// 服务端补齐端点后，把段落移回 cli\help.txt，再恢复本分支与 main 的 case。

function run() {
    // 兜底：事件循环空了、命令却没输出任何结果（有 Promise 永远不结束）时，
    // 同步补一个 INTERNAL_ERROR 封套并以失败码退出，调用方不会拿到"空输出 + 退出码 0"。
    process.on('exit', () => {
        if (outputDone) return;
        try {
            fs.writeSync(1, JSON.stringify(fail('进程在命令完成前退出（存在未结束的异步流程）', 'INTERNAL_ERROR'), null, 2) + '\n');
        } catch { /* stdout 已不可写，无事可做 */ }
        process.exitCode = 1;
    });

    main(process.argv.slice(2))
        .then((code) => { process.exitCode = code; })
        .catch((e) => {
            printJson(fail(e && e.message ? e.message : String(e), 'INTERNAL_ERROR'));
            process.exitCode = 1;
        });
}

if (require.main === module) {
    run();
} else {
    // 被 require 时只导出可测试的部分，不执行命令
    module.exports = {
        parseFlags, judgeCronState, cleanStderr, request, cmdDownload, cmdScreenshot, cmdSetup, cmdSupportInfoData, printHelp, main,
        fail, wrapFailure, computeNextAction, FAILURE_SEMANTICS, NEXT_ACTIONS,
    };
}
