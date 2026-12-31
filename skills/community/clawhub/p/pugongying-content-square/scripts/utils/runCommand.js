/**
 * 公共 CLI 编排：early flags / 解析 / --id 续查 / dry-run / TOKEN / create+poll / 信封。
 * 各命令只提供 schema、prepare、create+getById（或 execute）与空结果/落盘差异。
 */

const constants = require("../config/constants");
const key = require("./key");
const { normalizeTaskId } = require("./cost");
const { withWaitBudget } = require("./retry");
const utils = require("./utils");
const {
  emitError,
  emitEmpty,
  buildSuccessEnvelope,
  finishSuccess,
  emitUncaught,
} = require("./output");
const { earlyFlagConflict, handleEarlyFlags, emitDryRun } = require("./cliGates");
const { parseCliArgs, flagName, isJsonArgsFlag } = require("./args");
const { publicErrorCode, SkillError } = require("./errors");
const { keepObjectItems } = require("./results");

const AUTH_MESSAGE =
  "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符";

const RESUME_KEYS = new Set(["id", "max_wait", "save", "dry_run"]);
const RESUME_HINT_CODES = new Set(["TIMEOUT", "NETWORK_ERROR"]);

/**
 * 已有任务 id 时，TIMEOUT / NETWORK_ERROR 提示用 --id 续查。
 * @param {string} code 对外 error_code
 * @param {string} message
 * @param {{ command?: string, id?: string }} [request]
 * @param {number} [maxWait] 非默认等待上限会一并写进续查提示
 * @returns {string}
 */
function withResumeHint(code, message, request, maxWait) {
  const text = message ? String(message) : "";
  const id = request && request.id;
  if (!id || !RESUME_HINT_CODES.has(code)) return text;
  const wait =
    maxWait !== undefined && maxWait !== constants.MAX_WAIT_DEFAULT
      ? ` --max-wait ${maxWait}`
      : "";
  const target = request.command ? `${request.command}-cli.js` : "同一命令";
  const hint = `请用 ${target} 加 --id ${id}${wait} 续查，不要改参重做`;
  if (code === "TIMEOUT") return `任务仍在处理中。${hint}`;
  return `${text}。${hint}`;
}

/**
 * 列出本次调用显式给出的参数键。默认值不算显式。
 * @param {string[]} args
 * @param {object} schema
 * @returns {string[]}
 */
function explicitSchemaKeys(args, schema) {
  const jsonIdx = args.findIndex((a) => isJsonArgsFlag(flagName(a)));
  if (jsonIdx >= 0) {
    const arg = args[jsonIdx];
    const eq = arg.indexOf("=");
    const raw = eq > 0 ? arg.slice(eq + 1) : args[jsonIdx + 1] || "";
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
  let noMoreFlags = false;
  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (!noMoreFlags && arg === "--") {
      noMoreFlags = true;
      continue;
    }
    if (!noMoreFlags && arg.startsWith("-")) {
      const name = flagName(arg);
      for (const [flag, def] of Object.entries(schema.flags || {})) {
        if (name !== flag && name !== def.alias) continue;
        keys.push(def.key);
        if (def.type !== "boolean" && name === arg) i++;
        break;
      }
    } else if (schema.positionalKey) {
      keys.push(schema.positionalKey);
    }
  }
  return keys;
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
 * @param {(token: string, prepared: Prepared) => Promise<{ results: any, cost?: number }>} [spec.execute] 同步命令
 * @param {(token: string, prepared: Prepared) => Promise<string>} [spec.create] 异步任务：创建并返回 uuid
 * @param {(token: string, id: string) => Promise<{ results: any, cost?: number }>} [spec.getById] 异步任务：按 uuid 轮询
 * @param {string} [spec.createOk]
 * @param {(results: any) => boolean} spec.isEmpty
 * @param {string|((prepared: Prepared, results: any) => string)} spec.emptyMessage
 * @param {string|((prepared: Prepared, results: any) => string)} spec.successMessage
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
    create,
    getById,
    createOk = "任务创建成功, 正在拉取...",
    isEmpty,
    emptyMessage,
    successMessage,
    logFilename,
    stderrMessage,
    failLabel = "任务失败",
  } = spec;

  const startTime = Date.now();
  const args = process.argv.slice(2);

  try {
    const conflict = earlyFlagConflict(args, schema);
    if (conflict) {
      utils.printError(`参数解析错误: ${conflict}`);
      emitError(name, "INVALID_ARGS", `参数解析错误: ${conflict}`, 2, startTime);
      return;
    }
    if (await handleEarlyFlags(args, name, schema)) return;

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

    if (parsed.dry_run === true) utils.setQuietInfo(true);
    else utils.printBanner();

    const isTask = typeof create === "function" && typeof getById === "function";
    let prepared;
    if (isTask && parsed.id !== undefined) {
      const id = normalizeTaskId(parsed.id);
      if (!id) {
        const msg = "--id 须为 36 位任务 uuid";
        utils.printError(msg);
        emitError(name, "INVALID_ARGS", msg, 2, startTime, {
          command: name,
          id: String(parsed.id),
        });
        return;
      }
      const extra = explicitSchemaKeys(args, schema).filter(
        (k) => !RESUME_KEYS.has(k),
      );
      if (extra.length > 0) {
        const msg = `--id 不可与业务参数混用（收到: ${[...new Set(extra)].join(", ")}）；续查只传 --id（可加 --max-wait / --save / --dry-run）`;
        utils.printError(msg);
        emitError(name, "INVALID_ARGS", msg, 2, startTime, { command: name, id });
        return;
      }
      prepared = { request: { command: name, id }, ctx: { resume: true } };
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

    if (parsed.dry_run === true) {
      emitDryRun(name, prepared.request, startTime);
      return;
    }

    const token = key.skillKey(process.env.GUAIKEI_API_TOKEN);
    if (token === "") {
      emitError(name, "AUTH_REQUIRED", AUTH_MESSAGE, 3, startTime, prepared.request);
      return;
    }

    let results;
    let cost;
    const maxWait =
      parsed.max_wait !== undefined ? parsed.max_wait : constants.MAX_WAIT_DEFAULT;
    try {
      if (isTask) {
        const deadline = startTime + maxWait * 1000;
        ({ results, cost } = await withWaitBudget(deadline, async () => {
          if (!prepared.request.id) {
            const id = normalizeTaskId(await create(token, prepared));
            if (!id) {
              throw new SkillError(
                "API_ERROR",
                "创建任务成功但未返回合法任务 id，已中止查询",
                true,
              );
            }
            prepared.request.id = id;
            utils.printSuccess(createOk);
          }
          return getById(token, prepared.request.id);
        }));
      } else {
        ({ results, cost } = await execute(token, prepared));
      }
      results = keepObjectItems(results);
    } catch (error) {
      const code = publicErrorCode(error.code);
      const message = isTask
        ? withResumeHint(code, error.message, prepared.request, maxWait)
        : error.message;
      utils.printError(`${failLabel}: ${message}`);
      emitError(
        name,
        code,
        message,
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
      await emitEmpty(msg, startTime, prepared.request, cost, {
        logFilename: logFilename(prepared, startTime, results),
        save: parsed.save === true,
      });
      return;
    }

    const message =
      typeof successMessage === "function"
        ? successMessage(prepared, results)
        : successMessage;
    const envelope = buildSuccessEnvelope(
      message,
      startTime,
      prepared.request,
      results,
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
  explicitSchemaKeys,
  withResumeHint,
};
