/**
 * stdout 信封。成功/错误/空结果均 write + drain 后再结束。
 * 成功路径：先落盘（可选）→ 刷 stdout → stderr 提示 → exit(0)。空结果同样可落盘。
 */
const constants = require("../config/constants");
const log = require("./log");
const utils = require("./utils");
const { formatBeijingTime } = require("./time");
const { publicErrorCode } = require("./errors");

/**
 * @param {object} payload
 * @returns {Promise<void>}
 */
function writeJson(payload) {
  const text = JSON.stringify(payload, null, 2) + "\n";
  return new Promise((resolve) => {
    const done = (err) => {
      if (err && err.code !== "EPIPE") {
        try {
          process.stderr.write(`stdout 写入失败: ${err.message}\n`);
        } catch (_) {
          /* ignore */
        }
      }
      resolve();
    };
    process.stdout.once("error", done);
    process.stdout.write(text, done);
  });
}

/**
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
  cost,
}) {
  const envelope = {
    status,
    error_code: publicErrorCode(errorCode),
    message,
    timestamp: formatBeijingTime(new Date()),
    request,
    metadata: {
      skill_version: constants.VERSION,
      runtime_version: process.versions.node,
      execution_time: startTime == null ? 0 : Date.now() - startTime,
    },
    results,
  };
  // 顶层可选 cost（estimate）；无效或缺失则省略
  if (typeof cost === "number" && Number.isFinite(cost)) {
    envelope.cost = cost;
  }
  return envelope;
}

function buildSuccessEnvelope(message, startTime, request, results, cost) {
  return buildEnvelope({
    status: "success",
    errorCode: "OK",
    message,
    request,
    startTime,
    results,
    cost,
  });
}

/**
 * @param {object} payload
 * @param {{ logFilename?: string, stderrMessage?: string, save?: boolean }} [opts]
 */
async function finishSuccess(payload, opts = {}) {
  const { logFilename, stderrMessage, save } = opts;
  if (logFilename) {
    await log.taskWrite(logFilename, JSON.stringify(payload, null, 2), save);
  }
  await writeJson(payload);
  if (stderrMessage) {
    utils.printSuccess(stderrMessage);
  }
  process.exit(0);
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
 * @param {string} message
 * @param {number} startTime
 * @param {object} request
 * @param {number} [cost]
 * @param {{ logFilename?: string, save?: boolean }} [opts]
 */
async function emitEmpty(message, startTime, request, cost, opts = {}) {
  const envelope = buildEnvelope({
    status: "empty",
    errorCode: "NO_MATCH",
    message,
    request,
    startTime,
    cost,
  });
  if (opts.logFilename) {
    await log.taskWrite(
      opts.logFilename,
      JSON.stringify(envelope, null, 2),
      opts.save,
    );
  }
  writeJsonAndExit(envelope, 0);
}

function emitUncaught(command, error) {
  writeJsonAndExit(
    buildEnvelope({
      status: "error",
      errorCode: publicErrorCode(error && error.code),
      message: (error && error.message) || "未知错误",
      request: { command },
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
  emitError,
  emitEmpty,
  emitUncaught,
};
