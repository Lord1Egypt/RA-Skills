/**
 * 公共 CLI 编排：early flags / 解析 / --id 续查 / dry-run / TOKEN / Create / 只按 id 轮询 / 信封。
 * 各命令只提供 schema、业务 prepare、create、getById 与空结果/落盘差异。
 */

const token = require("./token");
const utils = require("./utils");
const { normalizeTaskId } = require("./cost");
const {
  emitError,
  emitEmpty,
  buildSuccessEnvelope,
  finishSuccess,
  emitUncaught,
} = require("./output");
const {
  handleEarlyFlags,
  earlyFlagConflict,
  emitDryRun,
} = require("./cliGates");
const {
  parseCliArgs,
  EARLY_FLAGS,
  flagName,
  isHelpFlag,
  isJsonArgsFlag,
} = require("./args");
const constants = require("../config/constants");
const { withWaitBudget } = require("./waitBudget");

const AUTH_MESSAGE =
  "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符";

const RESUME_KEYS = new Set(["id", "max_wait", "save", "dry_run"]);
const RESUME_HINT_CODES = new Set(["TIMEOUT", "NETWORK_ERROR"]);

/**
 * 已有任务 id 时，TIMEOUT / NETWORK_ERROR 提示用 --id 续查。
 * @param {{ code?: string, message?: string }} error
 * @param {{ id?: string }} [liveRequest]
 * @param {number} [maxWait] 非默认等待上限会一并写进续查提示
 * @returns {string}
 */
function withResumeHint(error, liveRequest, maxWait) {
  const message = error && error.message ? String(error.message) : "";
  const id = liveRequest && liveRequest.id;
  if (!id || !error || !RESUME_HINT_CODES.has(error.code)) {
    return message;
  }
  const wait =
    maxWait !== undefined && maxWait !== constants.MAX_WAIT_DEFAULT
      ? ` --max-wait ${maxWait}`
      : "";
  const hint = `请用同一命令加 --id ${id}${wait} 续查，不要改参重做`;
  if (error.code === "TIMEOUT") {
    return `任务仍在处理中。${hint}`;
  }
  return `${message}。${hint}`;
}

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
 * 列出本次调用显式给出的 schema 键（含位置参数）。默认值不算显式。
 * @param {string[]} args
 * @param {object} schema
 * @returns {string[]}
 */
function explicitSchemaKeys(args, schema) {
  const jsonIdx = args.findIndex((a) => isJsonArgsFlag(flagName(a)));
  if (jsonIdx >= 0) {
    const arg = args[jsonIdx];
    const eq = arg.indexOf("=");
    const raw =
      eq > 0
        ? arg.slice(eq + 1)
        : args[jsonIdx + 1] !== undefined
          ? args[jsonIdx + 1]
          : "";
    try {
      const obj = JSON.parse(raw);
      if (obj && typeof obj === "object" && !Array.isArray(obj)) {
        return Object.keys(obj);
      }
    } catch (_) {
      return [];
    }
    return [];
  }

  const keys = [];
  let i = 0;
  let noMoreFlags = false;
  while (i < args.length) {
    const arg = args[i];
    if (!noMoreFlags && arg === "--") {
      noMoreFlags = true;
      i++;
      continue;
    }
    const eq = !noMoreFlags ? arg.indexOf("=") : -1;
    const argName = eq > 0 ? arg.slice(0, eq) : arg;
    const inlineValue = eq > 0 ? arg.slice(eq + 1) : undefined;

    if (!noMoreFlags && (isHelpFlag(argName) || EARLY_FLAGS.includes(argName))) {
      i++;
      continue;
    }

    let matched = null;
    if (!noMoreFlags) {
      for (const [flag, def] of Object.entries(schema.flags || {})) {
        if (argName === flag || (def.alias && argName === def.alias)) {
          matched = { flag, def };
          break;
        }
      }
    }

    if (matched) {
      keys.push(matched.def.key);
      if (matched.def.type !== "boolean" && inlineValue === undefined) {
        i++;
      }
    } else if (noMoreFlags || !arg.startsWith("-")) {
      if (schema.positionalKey) keys.push(schema.positionalKey);
    }
    i++;
  }
  return keys;
}

function resumeRequest(name, id) {
  return { command: name, id };
}

/**
 * @typedef {object} Prepared
 * @property {object} request
 * @property {object} [ctx]
 */

/**
 * @param {object} spec
 * @param {string} spec.name
 * @param {object} spec.schema
 * @param {() => void} spec.printHelp
 * @param {boolean} [spec.requireArgs=true]
 * @param {(parsed: object) => Prepared|Promise<Prepared>} spec.prepare
 * @param {(token: string, prepared: Prepared) => Promise<string>} spec.create
 * @param {(token: string, id: string) => Promise<{ results: any, cost?: number }>} spec.getById
 * @param {(results: any) => boolean} spec.isEmpty
 * @param {string|((prepared: Prepared, results: any) => string)} spec.emptyMessage
 * @param {string|((prepared: Prepared, results: any) => string)} spec.successMessage
 * @param {(prepared: Prepared, results: any) => number|undefined} [spec.successTotal]
 * @param {(prepared: Prepared, startTime: number, results: any) => string} spec.logFilename
 * @param {string|((prepared: Prepared, results: any, envelope: object) => string)} spec.stderrMessage
 * @param {string} [spec.failLabel]
 * @param {string} [spec.createOk]
 */
async function runCommand(spec) {
  const {
    name,
    schema,
    printHelp,
    requireArgs = true,
    prepare,
    create,
    getById,
    isEmpty,
    emptyMessage,
    successMessage,
    successTotal,
    logFilename,
    stderrMessage,
    failLabel = "任务失败",
    createOk = "任务创建成功, 正在获取中...",
  } = spec;

  const startTime = Date.now();
  const args = process.argv.slice(2);
  let liveRequest = { command: name };

  try {
    const conflict = earlyFlagConflict(args);
    if (conflict) {
      utils.printError(`参数解析错误: ${conflict}`);
      emitError(name, "INVALID_ARGS", `参数解析错误: ${conflict}`, 2, startTime);
      return;
    }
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

    if (parsed.dry_run !== true) utils.printBanner();

    let prepared;
    const resumeRaw =
      parsed.id !== undefined && parsed.id !== null ? String(parsed.id) : "";
    if (resumeRaw !== "") {
      const id = normalizeTaskId(resumeRaw);
      if (!id) {
        emitError(
          name,
          "INVALID_ARGS",
          "--id 须为 36 位任务 uuid",
          2,
          startTime,
          { command: name, id: resumeRaw },
        );
        return;
      }
      const extra = explicitSchemaKeys(args, schema).filter(
        (k) => !RESUME_KEYS.has(k),
      );
      if (extra.length > 0) {
        emitError(
          name,
          "INVALID_ARGS",
          "--id 不可与业务参数混用；续查只传 --id（可加 --max-wait / --save / --dry-run）",
          2,
          startTime,
          { command: name, id },
        );
        return;
      }
      prepared = { request: resumeRequest(name, id), ctx: { resume: true } };
      utils.printInfo(`续查任务 id: ${id}`);
    } else {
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
    }

    if (!prepared || !prepared.request) {
      throw new Error(`${name}: prepare() 须返回 { request }`);
    }
    liveRequest = prepared.request;

    if (parsed.dry_run === true) {
      emitDryRun(name, prepared.request, startTime);
      return;
    }

    const tokenValue = token.skillToken(process.env.GUAIKEI_API_TOKEN);
    if (tokenValue === "") {
      emitError(name, "AUTH_REQUIRED", AUTH_MESSAGE, 3, startTime, liveRequest);
      return;
    }

    let results;
    let cost;
    const maxWait =
      parsed.max_wait !== undefined
        ? parsed.max_wait
        : constants.MAX_WAIT_DEFAULT;
    const deadline = startTime + maxWait * 1000;
    try {
      if (!liveRequest.id) {
        const createdId = await withWaitBudget(deadline, () =>
          create(tokenValue, prepared),
        );
        const id = normalizeTaskId(createdId);
        if (!id) {
          throw new CliFail(
            "API_ERROR",
            "创建任务成功但未返回合法任务 id，已中止查询",
            1,
            liveRequest,
          );
        }
        liveRequest.id = id;
        prepared.request = liveRequest;
        utils.printSuccess(createOk);
      }
      ({ results, cost } = await withWaitBudget(deadline, () =>
        getById(tokenValue, liveRequest.id),
      ));
    } catch (error) {
      if (error instanceof CliFail) {
        if (error.stderr) utils.printError(error.message);
        emitError(
          name,
          error.code,
          error.message,
          error.exitCode,
          startTime,
          liveRequest,
        );
        return;
      }
      const message = withResumeHint(error, liveRequest, maxWait);
      utils.printError(`${failLabel}: ${message}`);
      emitError(
        name,
        error.code || "UNKNOWN",
        message,
        error.name === "AuthError" ? 3 : 1,
        startTime,
        liveRequest,
      );
      return;
    }

    if (isEmpty(results)) {
      const msg =
        typeof emptyMessage === "function"
          ? emptyMessage(prepared, results)
          : emptyMessage;
      utils.printInfo(msg);
      await emitEmpty(msg, startTime, liveRequest, cost, {
        logFilename: logFilename(prepared, startTime, results),
        save: parsed.save === true,
      });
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
      liveRequest,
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
    emitUncaught(name, error, liveRequest);
  }
}

module.exports = {
  runCommand,
  CliFail,
  AUTH_MESSAGE,
  explicitSchemaKeys,
  withResumeHint,
};
