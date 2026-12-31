/**
 * CLI 闸门：--version / --doctor / dry-run（不发起上传与计费任务）。
 */
const https = require("https");
const constants = require("../config/constants");
const { isValidToken } = require("./token");
const { META_FLAGS, EARLY_FLAGS, flagName } = require("./args");

function skillVersion() {
  return constants.VERSION || "unknown";
}

function printVersion() {
  process.stdout.write(`${skillVersion()}\n`);
}

function beijingTimestamp(date = new Date()) {
  return date.toLocaleString("zh-CN", { timeZone: "Asia/Shanghai", hour12: false });
}

/**
 * dry-run / doctor 共用的轻量信封（正式转写结果仍为纯文案 stdout）。
 */
function buildGateEnvelope({
  status,
  errorCode,
  message,
  request,
  results = null,
  startTime,
}) {
  const started = typeof startTime === "number" ? startTime : Date.now();
  return {
    status,
    error_code: errorCode,
    message,
    timestamp: beijingTimestamp(),
    request: request || {},
    metadata: {
      skill_version: skillVersion(),
      runtime_version: process.versions.node,
      execution_time: Date.now() - started,
    },
    results,
  };
}

function writeJsonAndExit(payload, exitCode) {
  process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`);
  process.exit(exitCode);
}

/**
 * 找出 --version / -V / --doctor。
 * @param {string[]} args
 * @returns {string[]}
 */
function earlyFlagNames(args) {
  return args.map(flagName).filter((n) => EARLY_FLAGS.includes(n));
}

/**
 * --version / --doctor 只能单独使用，避免其它参数被静默忽略。
 * @param {string[]} args
 * @returns {string} 错误说明；无冲突时为空串
 */
function earlyFlagConflict(args) {
  const names = earlyFlagNames(args);
  if (names.length === 0 || args.length === 1) return "";
  return `${names[0]} 只能单独使用，不可与其它参数混用`;
}

/**
 * 在 parseArgs 之前处理 --version / --doctor。
 * @param {string[]} args
 * @returns {Promise<boolean>} true 表示已处理并应结束 main
 */
async function handleEarlyFlags(args) {
  const conflict = earlyFlagConflict(args);
  if (conflict) throw new Error(conflict);
  const names = earlyFlagNames(args);
  if (names.length === 0) return false;
  if (names.some((n) => META_FLAGS.version.includes(n))) {
    printVersion();
    process.exit(0);
    return true;
  }
  if (names.some((n) => META_FLAGS.doctor.includes(n))) {
    const report = await runDoctor();
    const ok = report.ok === true;
    writeJsonAndExit(
      buildGateEnvelope({
        status: ok ? "ok" : "error",
        errorCode: ok ? "DOCTOR_OK" : "DOCTOR_FAIL",
        message: ok
          ? "本地闸门检查通过（未创建计费任务，未验证 TOKEN 有效性、余额或接口权限）"
          : "本地闸门检查未通过",
        request: { command: "video2text", mode: "doctor" },
        results: report,
        startTime: Date.now(),
      }),
      ok ? 0 : 1,
    );
    return true;
  }
  return false;
}

/**
 * @returns {Promise<{ok:boolean,checks:object}>}
 */
async function runDoctor() {
  const required = ">=16.14.0";
  const nodeOk = passesNodeEngine(process.versions.node, 16, 14);
  const tokenRaw = process.env.GUAIKEI_API_TOKEN;
  const tokenConfigured = !!(tokenRaw && String(tokenRaw).trim());
  const tokenFormatOk = tokenConfigured && isValidToken(String(tokenRaw).trim());
  const httpsCheck = await probeHttps(constants.BASE_URL);

  const checks = {
    command: "video2text",
    node: {
      ok: nodeOk,
      version: process.versions.node,
      required,
    },
    token: {
      ok: tokenFormatOk,
      configured: tokenConfigured,
      format_ok: tokenConfigured ? tokenFormatOk : false,
      verified: false,
    },
    https: {
      ok: httpsCheck.ok,
      host: constants.BASE_URL,
      detail: httpsCheck.detail,
    },
  };
  const ok = checks.node.ok && checks.token.ok && checks.https.ok;
  return { ok, checks };
}

function passesNodeEngine(version, majorMin, minorMin) {
  const m = String(version).match(/^(\d+)\.(\d+)/);
  if (!m) return false;
  const major = Number(m[1]);
  const minor = Number(m[2]);
  if (major > majorMin) return true;
  if (major < majorMin) return false;
  return minor >= minorMin;
}

function probeHttps(host) {
  return new Promise((resolve) => {
    const req = https.request(
      {
        host,
        path: "/",
        method: "HEAD",
        timeout: 8000,
      },
      (res) => {
        res.resume();
        resolve({
          ok: true,
          detail: `HTTP ${res.statusCode}`,
        });
      },
    );
    req.on("timeout", () => {
      req.destroy();
      resolve({ ok: false, detail: "timeout" });
    });
    req.on("error", (err) => {
      resolve({ ok: false, detail: err.message || "error" });
    });
    req.end();
  });
}

/**
 * dry-run：参数与本地文件已校验后调用；不检查 TOKEN、不上传、不轮询。
 * @param {object} request
 * @param {number} startTime
 */
function emitDryRun(request, startTime, warnings = []) {
  const envelope = buildGateEnvelope({
    status: "dry_run",
    errorCode: "DRY_RUN_OK",
    message: "参数校验通过；未上传、未创建解析任务、未消耗额度",
    request: request || { command: "video2text" },
    startTime,
    results: null,
  });
  // 警告放进信封，避免合并采集 stdout/stderr 时污染 JSON
  if (warnings.length > 0) envelope.metadata.warnings = warnings;
  writeJsonAndExit(envelope, 0);
}

module.exports = {
  skillVersion,
  printVersion,
  buildGateEnvelope,
  writeJsonAndExit,
  handleEarlyFlags,
  earlyFlagConflict,
  runDoctor,
  emitDryRun,
  passesNodeEngine,
  probeHttps,
};
