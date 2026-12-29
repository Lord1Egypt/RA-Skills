/**
 * CLI 闸门：--version / --doctor / dry-run 信封（不发起计费任务）。
 */
const https = require("https");
const constants = require("../config/constants");
const { isValidToken } = require("./token");
const { writeJsonAndExit, buildEnvelope } = require("./output");
const { META_FLAGS, EARLY_FLAGS, flagName, isJsonArgsFlag } = require("./args");

/** doctor 探测各命令的查询接口，不带 TOKEN、不创建任务。 */
const DOCTOR_PROBE_PATHS = {
  search: "/api/douyin/general-search/info",
  user_search: "/api/douyin/user-search/info",
  post: "/api/douyin/post/info",
  comment: "/api/douyin/comment/info",
  detail: "/api/douyin/detail/info",
  hot: "/api/douyin/hot/info",
};

/**
 * HTTP 2xx / 3xx 视为接口可用。404 / 5xx 等失败。
 * @param {number} statusCode
 * @returns {boolean}
 */
function httpsStatusOk(statusCode) {
  return statusCode >= 200 && statusCode < 400;
}

function skillVersion() {
  return constants.VERSION || "unknown";
}

function printVersion() {
  process.stdout.write(`${skillVersion()}\n`);
}

/**
 * 找出 `--` 之前的 --version / -V / --doctor。
 * @param {string[]} args
 * @returns {string[]}
 */
function earlyFlagNames(args) {
  const end = args.indexOf("--");
  return (end >= 0 ? args.slice(0, end) : args)
    .map(flagName)
    .filter((n) => EARLY_FLAGS.includes(n));
}

/**
 * --version / --doctor 只能单独使用，避免其它参数被静默忽略。
 * @param {string[]} args
 * @returns {string} 错误说明；无冲突时为空串
 */
function earlyFlagConflict(args) {
  const names = earlyFlagNames(args);
  if (names.length === 0 || args.length === 1) return "";
  const hasJsonArgs = args.some((a) => isJsonArgsFlag(flagName(a)));
  if (hasJsonArgs) {
    return "--json-args 不可与其它参数混用；请把全部业务字段放进 JSON，或改用传统 flag";
  }
  return `${names[0]} 只能单独使用，不可与其它参数混用`;
}

/**
 * 在 parseArgs 之前处理 --version / --doctor。
 * @param {string[]} args
 * @param {string} command
 * @returns {Promise<boolean>} true 表示已处理并应结束 main
 */
async function handleEarlyFlags(args, command) {
  const names = earlyFlagNames(args);
  if (names.length === 0) return false;
  if (names.some((n) => META_FLAGS.version.includes(n))) {
    printVersion();
    process.exit(0);
    return true;
  }
  if (names.some((n) => META_FLAGS.doctor.includes(n))) {
    const startTime = Date.now();
    const report = await runDoctor(command);
    const ok = report.ok === true;
    writeJsonAndExit(
      buildEnvelope({
        status: ok ? "success" : "error",
        errorCode: ok ? "OK" : "DOCTOR_FAIL",
        message: ok
          ? "本地闸门检查通过（未创建计费任务，未验证 TOKEN 有效性、余额或接口权限）"
          : "本地闸门检查未通过",
        request: { command, mode: "doctor" },
        startTime,
        results: null,
        metadataExtra: { doctor: report },
      }),
      ok ? 0 : 1,
    );
    return true;
  }
  return false;
}

/**
 * @param {string} command
 * @returns {Promise<{ok:boolean,checks:object}>}
 */
async function runDoctor(command) {
  const required = ">=16.14.0";
  const nodeOk = passesNodeEngine(process.versions.node, 16, 14);
  const tokenRaw = process.env.GUAIKEI_API_TOKEN;
  const tokenConfigured = !!(tokenRaw && String(tokenRaw).trim());
  const tokenFormatOk = tokenConfigured && isValidToken(String(tokenRaw).trim());
  const probePath =
    DOCTOR_PROBE_PATHS[command] || "/api/douyin/general-search/info";
  const httpsCheck = await probeHttps(constants.BASE_URL, probePath);

  const checks = {
    command,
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
      path: probePath,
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

function probeHttps(host, reqPath) {
  return new Promise((resolve) => {
    const req = https.request(
      {
        host,
        path: reqPath || "/api/douyin/general-search/info",
        method: "GET",
        timeout: 8000,
      },
      (res) => {
        res.resume();
        resolve({
          ok: httpsStatusOk(res.statusCode),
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
 * dry-run：参数已校验后调用；不检查 TOKEN、不 Create。
 * @param {string} command
 * @param {object} request
 * @param {number} startTime
 */
function emitDryRun(command, request, startTime) {
  writeJsonAndExit(
    buildEnvelope({
      status: "dry_run",
      errorCode: "DRY_RUN_OK",
      message: "参数校验通过；未创建任务、未消耗额度",
      request: request || { command },
      startTime,
      results: null,
    }),
    0,
  );
}

module.exports = {
  skillVersion,
  printVersion,
  handleEarlyFlags,
  earlyFlagConflict,
  runDoctor,
  emitDryRun,
  passesNodeEngine,
  probeHttps,
  httpsStatusOk,
  DOCTOR_PROBE_PATHS,
};
