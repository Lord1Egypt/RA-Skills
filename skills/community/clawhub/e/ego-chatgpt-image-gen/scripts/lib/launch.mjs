import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn, spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import {
  RESULT_TAG,
  USAGE,
  egoMissingSummary,
  enrich,
  extractTaggedJson,
  formatResult,
  parseCheckArgs,
  parseCleanupArgs,
  parseEnrichArgs,
  parseGenerateArgs,
  pollPlan,
  resolveProcessExit,
} from "./pure.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));

const RUNNERS = {
  check: { exportName: "executeCheck", command: "check-login" },
  generate: { exportName: "executeGenerate", command: "generate" },
  cleanup: { exportName: "executeCleanup", command: "cleanup" },
};

function parseKind(kind, argv) {
  if (kind === "check") return parseCheckArgs(argv);
  if (kind === "cleanup") return parseCleanupArgs(argv);
  if (kind === "enrich") return parseEnrichArgs(argv);
  if (kind === "generate") return parseGenerateArgs(argv);
  throw new Error(`Unknown command: ${kind}`);
}

export function whichEgo(spawnSyncImpl = spawnSync, env = process.env) {
  const probe = spawnSyncImpl("ego-browser", ["--help"], { encoding: "utf8" });
  if (!(probe && probe.error)) return "ego-browser";
  const home = env && (env.HOME || env.USERPROFILE);
  if (!home) return null;
  const fallback = path.join(home, ".local", "bin", "ego-browser");
  const again = spawnSyncImpl(fallback, ["--help"], { encoding: "utf8" });
  if (again && again.error) return null;
  return fallback;
}

export function renderEntry({ config, runHref, depsHref, exportName }) {
  return [
    `import { ${exportName} } from ${JSON.stringify(runHref)};`,
    `import { createEgoBrowser } from ${JSON.stringify(depsHref)};`,
    `const config = ${JSON.stringify(config)};`,
    `const summary = await ${exportName}(config, { browser: createEgoBrowser() });`,
    `console.log(${JSON.stringify(RESULT_TAG)} + JSON.stringify(summary));`,
    `if (summary.exitCode) process.exitCode = summary.exitCode;`,
    "",
  ].join("\n");
}

function planSummary(command, expanded, args) {
  return {
    skill: "chatgpt-image-gen",
    command,
    ok: Boolean(expanded.generate === false || command === "enrich"),
    exitCode: command === "enrich" || expanded.generate === false ? 0 : 3,
    confirmation_required: command === "generate" && expanded.generate !== false,
    submitted: false,
    generate: expanded.generate,
    domain: expanded.domain,
    words: expanded.words,
    prompt: expanded.prompt,
    svg: expanded.svg,
    svg_notes: expanded.svg_notes,
    directions: expanded.directions,
    axes: expanded.axes,
    out: args.out || "",
    message: expanded.message || "",
  };
}

export async function runCli(kind, argv, deps = {}) {
  const io = {
    fs: deps.fs || fs,
    spawn: deps.spawn || spawn,
    spawnSync: deps.spawnSync || spawnSync,
    stdout: deps.stdout || process.stdout,
    stderr: deps.stderr || process.stderr,
    whichEgo: deps.whichEgo || ((impl) => whichEgo(impl, deps.env || process.env)),
    mkdtemp: deps.mkdtemp || ((prefix) => fs.promises.mkdtemp(prefix)),
    tmp: deps.tmp || os.tmpdir(),
    env: deps.env || process.env,
    runModule: deps.runModule || path.join(here, "flow.mjs"),
    egoModule: deps.egoModule || path.join(here, "ego-deps.mjs"),
  };
  if (!RUNNERS[kind] && kind !== "enrich") {
    io.stderr.write(`Unknown command: ${kind}\n${USAGE}`);
    return 1;
  }
  let args;
  try {
    args = parseKind(kind, argv);
  } catch (error) {
    io.stderr.write(`${error.message}\n${USAGE}`);
    return 1;
  }
  if (args.help) {
    io.stdout.write(USAGE);
    return 0;
  }

  if (kind === "enrich" || kind === "generate") {
    const expanded = enrich(args);
    if (!expanded.ok) {
      io.stdout.write(formatResult({
        ok: false,
        exitCode: 1,
        command: kind,
        submitted: false,
        code: expanded.code,
        error: expanded.error,
        words: expanded.words,
      }, { asJson: true }));
      return 1;
    }
    if (kind === "enrich" || !args.yes || expanded.generate === false) {
      const summary = planSummary(kind, expanded, args);
      io.stdout.write(formatResult(summary, { asJson: Boolean(args.json) }));
      return summary.exitCode;
    }
  }

  const runner = RUNNERS[kind];
  const egoBin = io.whichEgo(io.spawnSync);
  if (!egoBin) {
    const summary = egoMissingSummary(runner.command);
    io.stdout.write(formatResult(summary, { asJson: true }));
    return 2;
  }

  const expanded = kind === "generate" ? enrich(args) : null;
  const polls = kind === "generate" ? pollPlan(args.timeoutMs) : {};
  const config = {
    command: runner.command,
    keep: Boolean(args.keep),
    taskName: args.taskName,
    out: args.out || "",
    force: Boolean(args.force),
    domain: expanded ? expanded.domain : "",
    message: expanded ? expanded.message : "",
    ...polls,
  };
  const dir = await io.mkdtemp(path.join(io.tmp, "ego-chatgpt-image-gen-"));
  const entry = path.join(dir, "entry.mjs");
  const writeFile = io.fs.promises && io.fs.promises.writeFile
    ? io.fs.promises.writeFile.bind(io.fs.promises)
    : io.fs.writeFile;
  const removeDir = io.fs.promises && io.fs.promises.rm
    ? io.fs.promises.rm.bind(io.fs.promises)
    : io.fs.rm;
  let stdoutBuf = "";
  let stderrBuf = "";
  let code = 1;
  try {
    await writeFile(entry, renderEntry({
      config,
      runHref: pathToFileURL(io.runModule).href,
      depsHref: pathToFileURL(io.egoModule).href,
      exportName: runner.exportName,
    }));
    const href = pathToFileURL(entry).href;
    const child = io.spawn(egoBin, ["nodejs", "-e", `await import(${JSON.stringify(href)})`], {
      stdio: ["ignore", "pipe", "pipe"],
    });
    child.stdout.on("data", (chunk) => { stdoutBuf += chunk; });
    child.stderr.on("data", (chunk) => { stderrBuf += chunk; });
    code = await new Promise((resolve) => {
      child.on("error", (error) => {
        stderrBuf += String(error.message || error);
        resolve(1);
      });
      child.on("close", (status) => resolve(status ?? 1));
    });
  } catch (error) {
    stderrBuf += String(error && error.message ? error.message : error);
    code = 1;
  } finally {
    if (removeDir) await removeDir(dir, { recursive: true, force: true }).catch(() => {});
  }

  const combined = `${stdoutBuf}\n${stderrBuf}`;
  const summary = extractTaggedJson(combined);
  if (summary && typeof summary === "object") {
    io.stdout.write(formatResult(summary, { asJson: Boolean(args.json) }));
  } else if (stdoutBuf) {
    io.stdout.write(stdoutBuf.endsWith("\n") ? stdoutBuf : `${stdoutBuf}\n`);
  }
  const noise = stderrBuf
    .split(/\n/)
    .filter((line) => line && !line.includes(RESULT_TAG.trim()))
    .join("\n");
  if (noise) io.stderr.write(noise.endsWith("\n") ? noise : `${noise}\n`);
  if (summary && typeof summary.exitCode === "number") return summary.exitCode;
  return resolveProcessExit(combined, code);
}
