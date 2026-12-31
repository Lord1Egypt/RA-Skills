/**
 * CLI 闸门：--version / --doctor / dry-run 信封（不发起计费任务）。
 */
const https = require("https");
const constants = require("../config/constants");
const { isValidToken } = require("./key");
const { writeJsonAndExit, buildEnvelope } = require("./output");
const { META_FLAGS, EARLY_FLAGS, flagName, isJsonArgsFlag } = require("./args");

/**
 * 不消费后续 argv 值的 flag（boolean / early meta）。
 * --dry-run / --save 在此列出是为了 flagNamesOnly 跳过值；它们由 runCommand 正常解析，不在 handleEarlyFlags 处理。
 */
const VALUELESS_FLAGS = new Set([
  ...META_FLAGS.help,
  ...EARLY_FLAGS,
  "--dry-run",
  "--save",
]);

/**
 * 只收集 flag 名，跳过参数值（含看起来像 flag 的值，如 --keyword --version）。
 * @param {string[]} args
 * @param {Set<string>} [extraValueless]
 * @returns {string[]}
 */
function flagNamesOnly(args, extraValueless) {
  const names = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--") break;
    if (!a.startsWith("-")) continue;
    const name = flagName(a);
    names.push(name);
    if (name !== a) continue;
    if (
      VALUELESS_FLAGS.has(name) ||
      (extraValueless && extraValueless.has(name))
    ) {
      continue;
    }
    // 取值型 flag：下一 token 是值，即使以 - 开头也不参与 meta 匹配
    if (i + 1 < args.length) i++;
  }
  return names;
}

function collectBooleanFlags(schema) {
  const set = new Set();
  if (!schema || !schema.flags) return set;
  for (const [flag, def] of Object.entries(schema.flags)) {
    if (def && def.type === "boolean") {
      set.add(flag);
      if (def.alias) set.add(def.alias);
    }
  }
  return set;
}

function skillVersion() {
  return constants.VERSION || "unknown";
}

function printVersion() {
  process.stdout.write(`${skillVersion()}\n`);
}

/**
 * --version / --doctor 只能单独使用，避免其它参数被静默忽略。
 * @param {string[]} args
 * @param {object} [schema]
 * @returns {string} 错误说明；无冲突时为空串
 */
function earlyFlagConflict(args, schema) {
  const names = flagNamesOnly(args, collectBooleanFlags(schema));
  const meta = names.find((n) => EARLY_FLAGS.includes(n));
  if (!meta || args.length === 1) return "";
  if (names.some(isJsonArgsFlag)) {
    return "--json-args 不可与其它参数混用（含 --version / --doctor）；请改用传统 flag，或把 dry_run 等字段一并写入 JSON";
  }
  return `${meta} 只能单独使用，不可与其它参数混用`;
}

async function handleEarlyFlags(args, command, schema) {
  const names = flagNamesOnly(args, collectBooleanFlags(schema));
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
        status: "doctor",
        errorCode: ok ? "DOCTOR_OK" : "DOCTOR_FAIL",
        message: ok
          ? "本地闸门检查通过（未创建计费任务，未验证 TOKEN 有效性、余额或接口权限）"
          : "本地闸门检查未通过",
        request: { command, mode: "doctor" },
        startTime,
        // 与统一信封对齐：results 为数组；检查详情放在唯一元素里
        results: [report],
      }),
      ok ? 0 : 1,
    );
    return true;
  }
  return false;
}

async function runDoctor(command) {
  const required = ">=16.14.0";
  const nodeOk = passesNodeEngine(process.versions.node, 16, 14);
  const tokenRaw = process.env.GUAIKEI_API_TOKEN;
  const tokenConfigured = !!(tokenRaw && String(tokenRaw).trim());
  const tokenFormatOk = tokenConfigured && isValidToken(String(tokenRaw).trim());
  const httpsCheck = await probeHttps(
    constants.BASE_URL,
    constants.DOCTOR_PROBE_PATH,
  );

  const checks = {
    command,
    node: { ok: nodeOk, version: process.versions.node, required },
    token: {
      ok: tokenFormatOk,
      configured: tokenConfigured,
      format_ok: tokenConfigured ? tokenFormatOk : false,
      // 只校验格式；有效性、余额与接口权限须由真实请求确认
      verified: false,
    },
    https: {
      ok: httpsCheck.ok,
      host: constants.BASE_URL,
      path: constants.DOCTOR_PROBE_PATH,
      detail: httpsCheck.detail,
    },
  };
  return { ok: checks.node.ok && checks.token.ok && checks.https.ok, checks };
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

/**
 * 接口探测是否算「服务可用」：2xx/3xx 与鉴权/限流类 4xx 表示路径存在；
 * 404/410/5xx 视为接口不可用（站点根路径 404 不能当连通成功）。
 * @param {number} status
 * @returns {boolean}
 */
function httpsStatusOk(status) {
  if (!Number.isInteger(status)) return false;
  if (status >= 200 && status < 400) return true;
  return status === 401 || status === 403 || status === 405 || status === 429;
}

function probeHttps(host, path) {
  const probePath = path || "/";
  return new Promise((resolve) => {
    const req = https.request(
      { host, path: probePath, method: "GET", timeout: 8000 },
      (res) => {
        res.resume();
        const status = res.statusCode;
        resolve({
          ok: httpsStatusOk(status),
          detail: `HTTP ${status}`,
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
  flagNamesOnly,
  earlyFlagConflict,
  handleEarlyFlags,
  emitDryRun,
  passesNodeEngine,
  httpsStatusOk,
};
