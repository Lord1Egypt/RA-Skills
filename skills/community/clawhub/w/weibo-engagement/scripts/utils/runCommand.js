/**
 * 公共 CLI 编排：early flags / 解析 / dry-run / TOKEN / create+poll / 信封。
 * 各命令只提供 schema、prepare、execute 与空结果/落盘差异。
 */

const token = require("./token");
const utils = require("./utils");
const {
  emitError,
  emitEmpty,
  buildSuccessEnvelope,
  finishSuccess,
  emitUncaught,
} = require("./output");
const { handleEarlyFlags, emitDryRun } = require("./cliGates");
const { parseCliArgs } = require("./args");

const AUTH_MESSAGE =
  "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符";

class CliFail extends Error {
  /**
   * @param {string} code
   * @param {string} message
   * @param {number} exitCode
   * @param {object} [request]
   * @param {{ stderr?: boolean }} [opts]
   */
  constructor(code, message, exitCode, request, opts = {}) {
    super(message);
    this.name = "CliFail";
    this.code = code;
    this.exitCode = exitCode;
    this.request = request;
    this.stderr = opts.stderr !== false;
  }
}

/**
 * @typedef {object} Prepared
 * @property {object} request
 * @property {object} [ctx] 命令私有字段（落盘名、execute 参数等）
 */

/**
 * @param {object} spec
 * @param {string} spec.name
 * @param {object} spec.schema
 * @param {() => void} spec.printHelp
 * @param {boolean} [spec.requireArgs=true]
 * @param {(parsed: object) => Prepared|Promise<Prepared>} spec.prepare
 * @param {(token: string, prepared: Prepared) => Promise<{ results: any, cost?: number }>} spec.execute
 * @param {(results: any) => boolean} spec.isEmpty
 * @param {string|((prepared: Prepared, results: any) => string)} spec.emptyMessage
 * @param {string|((prepared: Prepared, results: any) => string)} spec.successMessage
 * @param {(prepared: Prepared, results: any) => number|undefined} [spec.successTotal]
 * @param {(prepared: Prepared, startTime: number, results: any) => string} spec.logFilename
 * @param {string|((prepared: Prepared, results: any, envelope: object) => string)} spec.stderrMessage
 * @param {string} [spec.failLabel]
 */
async function runCommand(spec) {
  const {
    name,
    schema,
    printHelp,
    requireArgs = true,
    prepare,
    execute,
    isEmpty,
    emptyMessage,
    successMessage,
    successTotal,
    logFilename,
    stderrMessage,
    failLabel = "任务失败",
  } = spec;

  const startTime = Date.now();
  const args = process.argv.slice(2);

  try {
    if (await handleEarlyFlags(args, name)) return;

    if (requireArgs && args.length === 0) {
      printHelp();
      emitError(name, "INVALID_ARGS", "缺少命令参数", 2, startTime);
      return;
    }

    let parsed;
    try {
      parsed = parseCliArgs(args, schema);
    } catch (error) {
      utils.printError(`参数解析错误: ${error.message}`);
      printHelp();
      emitError(
        name,
        "INVALID_ARGS",
        `参数解析错误: ${error.message}`,
        2,
        startTime,
      );
      return;
    }

    if (parsed._help) {
      printHelp();
      return;
    }

    utils.printBanner();

    let prepared;
    try {
      prepared = await prepare(parsed);
    } catch (error) {
      if (error instanceof CliFail) {
        if (error.stderr) utils.printError(error.message);
        emitError(
          name,
          error.code,
          error.message,
          error.exitCode,
          startTime,
          error.request,
        );
        return;
      }
      throw error;
    }

    if (!prepared || !prepared.request) {
      throw new Error(`${name}: prepare() 须返回 { request }`);
    }

    if (parsed.dry_run === true) {
      emitDryRun(name, prepared.request, startTime);
      return;
    }

    const tokenValue = token.skillToken(process.env.GUAIKEI_API_TOKEN);
    if (tokenValue === "") {
      emitError(name, "AUTH_REQUIRED", AUTH_MESSAGE, 3, startTime, prepared.request);
      return;
    }

    let results;
    let cost;
    try {
      ({ results, cost } = await execute(tokenValue, prepared));
    } catch (error) {
      utils.printError(`${failLabel}: ${error.message}`);
      emitError(
        name,
        error.code || "UNKNOWN",
        error.message,
        error.name === "AuthError" ? 3 : 1,
        startTime,
        prepared.request,
      );
      return;
    }

    if (isEmpty(results)) {
      const msg =
        typeof emptyMessage === "function"
          ? emptyMessage(prepared, results)
          : emptyMessage;
      utils.printInfo(msg);
      emitEmpty(msg, startTime, prepared.request, cost);
      return;
    }

    const message =
      typeof successMessage === "function"
        ? successMessage(prepared, results)
        : successMessage;
    const total =
      typeof successTotal === "function"
        ? successTotal(prepared, results)
        : successTotal;
    const envelope = buildSuccessEnvelope(
      message,
      startTime,
      prepared.request,
      results,
      total,
      cost,
    );
    const stderr =
      typeof stderrMessage === "function"
        ? stderrMessage(prepared, results, envelope)
        : stderrMessage;

    await finishSuccess(envelope, {
      logFilename: logFilename(prepared, startTime, results),
      stderrMessage: stderr,
      save: parsed.save === true,
    });
  } catch (error) {
    utils.printError(error.message || String(error));
    emitUncaught(name, error);
  }
}

module.exports = {
  runCommand,
  CliFail,
  AUTH_MESSAGE,
};
