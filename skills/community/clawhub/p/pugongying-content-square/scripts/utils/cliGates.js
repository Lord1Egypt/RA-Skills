/**
 * CLI 闸门：--version / --doctor / dry-run 信封（不发起计费任务）。
 */
const https = require("https");
const constants = require("../config/constants");
const { isValidToken } = require("./key");
const { writeJsonAndExit, buildEnvelope } = require("./output");

/**
 * 不消费后续 argv 值的 flag（boolean / early meta）。
 * --dry-run / --save 在此列出是为了 flagNamesOnly 跳过值；它们由 runCommand 正常解析，不在 handleEarlyFlags 处理。
 */
const VALUELESS_FLAGS = new Set([
  "--help",
  "-h",
  "--version",
  "-V",
  "--doctor",
  "--dry-run",
  "--save",
]);

/**
 * 只收集 flag 名，跳过参数值（含看起来像 flag 的值，如 --keyword --version）。
 * @param {string[]} args
 * @returns {string[]}
 */
function flagNamesOnly(args) {
  const names = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "--") break;
    if (!a.startsWith("-")) continue;
    const eq = a.indexOf("=");
    const name = eq > 0 ? a.slice(0, eq) : a;
    names.push(name);
    if (eq > 0) continue;
    if (VALUELESS_FLAGS.has(name)) continue;
    // 取值型 flag：下一 token 是值，即使以 - 开头也不参与 meta 匹配
    if (i + 1 < args.length) i++;
  }
  return names;
}

function skillVersion() {
  return constants.VERSION || "unknown";
}

function printVersion() {
  process.stdout.write(`${skillVersion()}\n`);
}

async function handleEarlyFlags(args, command) {
  const names = flagNamesOnly(args);
  if (names.includes("--version") || names.includes("-V")) {
    printVersion();
    process.exit(0);
    return true;
  }
  if (names.includes("--doctor")) {
    const startTime = Date.now();
    const report = await runDoctor(command);
    const ok = report.ok === true;
    writeJsonAndExit(
      buildEnvelope({
        status: "doctor",
        errorCode: ok ? "DOCTOR_OK" : "DOCTOR_FAIL",
        message: ok
          ? "本地闸门检查通过（未创建计费任务）"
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
  const httpsCheck = await probeHttps(constants.BASE_URL);

  const checks = {
    command,
    node: { ok: nodeOk, version: process.versions.node, required },
    token: {
      ok: tokenFormatOk,
      configured: tokenConfigured,
      format_ok: tokenConfigured ? tokenFormatOk : false,
    },
    https: { ok: httpsCheck.ok, host: constants.BASE_URL, detail: httpsCheck.detail },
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

function probeHttps(host) {
  return new Promise((resolve) => {
    const req = https.request(
      { host, path: "/", method: "HEAD", timeout: 8000 },
      (res) => {
        res.resume();
        resolve({ ok: true, detail: `HTTP ${res.statusCode}` });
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
  VALUELESS_FLAGS,
  flagNamesOnly,
  skillVersion,
  printVersion,
  handleEarlyFlags,
  runDoctor,
  emitDryRun,
  passesNodeEngine,
  probeHttps,
};
