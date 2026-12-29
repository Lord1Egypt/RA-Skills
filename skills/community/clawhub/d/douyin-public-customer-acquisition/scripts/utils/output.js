/**
 * stdout 信封。成功/错误/空结果均 write + drain 后再结束。
 * 成功路径：先落盘（可选）→ 刷 stdout → stderr 提示 → exit(0)。
 */
const constants = require("../config/constants");
const log = require("./log");
const utils = require("./utils");
const { formatBeijingTime } = require("./time");

/**
 * 把 JSON 写到 stdout，在 drain/写完回调后 resolve。
 * 管道已关闭（EPIPE）时仍 resolve，避免未捕获异常。
 * @param {object} payload
 * @returns {Promise<void>}
 */
function writeJson(payload) {
  const text = JSON.stringify(payload, null, 2) + "\n";
  return new Promise((resolve) => {
    process.stdout.write(text, (err) => {
      if (err && err.code !== "EPIPE") {
        try {
          process.stderr.write(`stdout 写入失败: ${err.message}\n`);
        } catch (_) {
          /* ignore */
        }
      }
      resolve();
    });
  });
}

/**
 * 把 JSON 写到 stdout，刷出后再按退出码结束。
 * @param {object} payload
 * @param {number} exitCode
 */
function writeJsonAndExit(payload, exitCode) {
  writeJson(payload).then(() => {
    process.exit(exitCode);
  });
}

function buildEnvelope({
  status,
  errorCode,
  message,
  request,
  startTime,
  results = null,
  total,
  cost,
  metadataExtra,
}) {
  const metadata = {
    skill_version: constants.VERSION,
    runtime_version: process.versions.node,
    execution_time: startTime == null ? 0 : Date.now() - startTime,
  };
  if (total !== undefined) {
    metadata.total = total;
  }
  if (metadataExtra && typeof metadataExtra === "object") {
    Object.assign(metadata, metadataExtra);
  }
  const envelope = {
    status,
    error_code: errorCode,
    message,
    timestamp: formatBeijingTime(new Date()),
    request,
    metadata,
    results,
  };
  // 顶层可选 cost（estimate）；无效或缺失则省略
  if (typeof cost === "number" && Number.isFinite(cost)) {
    envelope.cost = cost;
  }
  return envelope;
}

function buildSuccessEnvelope(
  message,
  startTime,
  request,
  results,
  total,
  cost,
) {
  return buildEnvelope({
    status: "success",
    errorCode: "OK",
    message,
    request,
    startTime,
    results,
    total,
    cost,
  });
}

/**
 * 成功收尾：可选先写日志，再 flush stdout，再 stderr 提示，最后 exit(0)。
 * @param {object} payload
 * @param {{ logFilename?: string, stderrMessage?: string, save?: boolean }} [opts]
 */
async function finishSuccess(payload, opts = {}) {
  const { logFilename, stderrMessage, save } = opts;
  if (logFilename) {
    await log.writeResultLog(
      logFilename,
      JSON.stringify(payload, null, 2),
      save,
    );
  }
  await writeJson(payload);
  if (stderrMessage) {
    utils.printSuccess(stderrMessage);
  }
  process.exit(0);
}

/** 信封 error_code 的稳定取值，与 output_envelope.schema.json 保持一致。 */
const ERROR_CODES = [
  "OK",
  "NO_MATCH",
  "DRY_RUN_OK",
  "DOCTOR_FAIL",
  "INVALID_KEYWORD",
  "INVALID_URL",
  "INVALID_ARGS",
  "AUTH_REQUIRED",
  "AUTH_ERROR",
  "PLAN_LIMIT",
  "INSUFFICIENT_BALANCE",
  "RATE_LIMITED",
  "DAILY_LIMIT",
  "TASK_FAILED",
  "TIMEOUT",
  "NETWORK_ERROR",
  "HTTP_5xx",
  "API_ERROR",
  "API_SCHEMA_CHANGED",
  "UNKNOWN",
];
const ERROR_CODE_SET = new Set(ERROR_CODES);
const HTTP_CODE_PATTERN = "^HTTP_[1-5][0-9]{2}$";
const HTTP_CODE_RE = new RegExp(HTTP_CODE_PATTERN);

/**
 * 收敛信封 error_code：内部数字码（如轮询用的 "1"）→ API_ERROR；
 * 未登记的码（如 Node 的 ENOENT）→ UNKNOWN。
 * @param {unknown} code
 * @returns {string}
 */
function publicErrorCode(code) {
  if (code == null || code === "") return "UNKNOWN";
  const value = String(code);
  if (/^\d+$/.test(value)) return "API_ERROR";
  if (ERROR_CODE_SET.has(value) || HTTP_CODE_RE.test(value)) return value;
  return "UNKNOWN";
}

function emitError(command, code, message, exitCode, startTime, request) {
  writeJsonAndExit(
    buildEnvelope({
      status: "error",
      errorCode: publicErrorCode(code),
      message,
      request: request || { command },
      startTime,
    }),
    exitCode,
  );
}

/**
 * 空结果收尾：与成功路径一样可选先落盘，再刷 stdout。
 * @param {object} [opts] 同 finishSuccess
 */
async function emitEmpty(message, startTime, request, cost, opts = {}) {
  await finishSuccess(
    buildEnvelope({
      status: "empty",
      errorCode: "NO_MATCH",
      message,
      request,
      startTime,
      cost,
    }),
    opts,
  );
}

function emitUncaught(command, error, request) {
  writeJsonAndExit(
    buildEnvelope({
      status: "error",
      errorCode: publicErrorCode(error && error.code),
      message: (error && error.message) || "未知错误",
      request: request || { command },
    }),
    error && error.name === "AuthError" ? 3 : 1,
  );
}

module.exports = {
  writeJson,
  writeJsonAndExit,
  buildEnvelope,
  buildSuccessEnvelope,
  finishSuccess,
  publicErrorCode,
  ERROR_CODES,
  HTTP_CODE_PATTERN,
  emitError,
  emitEmpty,
  emitUncaught,
};
