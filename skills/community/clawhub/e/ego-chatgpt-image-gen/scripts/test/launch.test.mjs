import assert from "node:assert/strict";
import { EventEmitter } from "node:events";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { RESULT_TAG } from "../lib/pure.mjs";
import { renderEntry, runCli, whichEgo } from "../lib/launch.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const libDir = path.resolve(here, "../lib");

function capture() {
  let text = "";
  return { text: () => text, write(chunk) { text += chunk; } };
}

function childWith({ stdout = "", stderr = "", code = 0, error, close } = {}) {
  const child = new EventEmitter();
  child.stdout = new EventEmitter();
  child.stderr = new EventEmitter();
  queueMicrotask(() => {
    if (error) {
      child.emit("error", error);
      return;
    }
    if (stdout) child.stdout.emit("data", stdout);
    if (stderr) child.stderr.emit("data", stderr);
    child.emit("close", close === undefined ? code : close);
  });
  return child;
}

function io(extra = {}) {
  return {
    stdout: capture(),
    stderr: capture(),
    whichEgo: () => "ego-browser",
    mkdtemp: async () => path.join("/tmp", "ego-chatgpt-image-gen-test"),
    fs: {
      promises: {
        writeFile: async () => {},
        rm: async () => {},
      },
    },
    ...extra,
  };
}

test("whichEgo maps a missing binary, then the home fallback", () => {
  assert.equal(whichEgo(() => ({ error: new Error("missing") }), {}), null);
  assert.equal(whichEgo(() => ({ status: 0 })), "ego-browser");
  assert.equal(whichEgo(() => null), "ego-browser");
  let calls = 0;
  const found = whichEgo(() => {
    calls += 1;
    return calls === 1 ? { error: new Error("missing") } : { status: 0 };
  }, { HOME: path.join("/tmp", "ego-home") });
  assert.match(found, /ego-browser$/);
  assert.equal(whichEgo(() => ({ error: new Error("missing") }), { HOME: path.join("/tmp", "ego-home") }), null);
});

test("renderEntry inlines config and does not mention codex", () => {
  const source = renderEntry({
    config: { message: 'say "hi"', out: "/tmp/cup.png" },
    runHref: "file:///opt/flow.mjs",
    depsHref: "file:///opt/ego-deps.mjs",
    exportName: "executeGenerate",
  });
  assert.match(source, /executeGenerate/);
  assert.match(source, /say \\"hi\\"/);
  assert.doesNotMatch(source, /codex/);
  for (const name of fs.readdirSync(libDir)) {
    if (!name.endsWith(".mjs")) continue;
    const text = fs.readFileSync(path.join(libDir, name), "utf8");
    assert.doesNotMatch(text, /codex exec --|OPENAI_API_KEY|image_generation|document\.cookie|from ["']playwright|from ["']puppeteer/);
  }
});

test("help, enrich, and an unconfirmed generate do not spawn", async () => {
  let spawned = 0;
  const spawn = () => { spawned += 1; throw new Error("spawned"); };
  const help = io({ spawn });
  assert.equal(await runCli("generate", ["--help"], help), 0);
  assert.match(help.stdout.text(), /--yes/);
  assert.equal(await runCli("enrich", ["-h"], io({ spawn })), 0);
  assert.equal(await runCli("check", ["--help"], io({ spawn })), 0);
  assert.equal(await runCli("cleanup", ["--help"], io({ spawn })), 0);
  const bad = io({ spawn });
  assert.equal(await runCli("generate", ["--idea"], bad), 1);
  assert.match(bad.stderr.text(), /Missing value/);
  assert.equal(await runCli("nope", [], io({ spawn })), 1);
  const enrich = io({ spawn });
  assert.equal(await runCli("enrich", ["--idea", "a ceramic cup", "--domain", "photo"], enrich), 0);
  assert.match(enrich.stdout.text(), /a ceramic cup/);
  assert.match(enrich.stdout.text(), /generate: true/);
  const held = io({ spawn });
  assert.equal(await runCli("generate", ["--idea", "a ceramic cup", "--out", "/tmp/cup.png"], held), 3);
  assert.match(held.stdout.text(), /not sent/);
  assert.match(held.stdout.text(), /Nothing is sent without --yes/);
  const diagram = io({ spawn });
  assert.equal(await runCli("generate", ["--idea", "a refund flowchart", "--yes", "--out", "/tmp/cup.png"], diagram), 0);
  assert.match(diagram.stdout.text(), /svg/);
  assert.equal(spawned, 0);
});

test("missing ego-browser is exit 2 and a bad prompt never reaches it", async () => {
  const missing = io({ whichEgo: () => null, spawn() { throw new Error("no"); } });
  assert.equal(await runCli("check", [], missing), 2);
  assert.match(missing.stdout.text(), /how_to_login_zh/);
  const generate = io({ whichEgo: () => null, spawn() { throw new Error("no"); } });
  assert.equal(await runCli("generate", ["--idea", "a ceramic cup", "--yes", "--out", "/tmp/cup.png"], generate), 2);
  assert.match(generate.stdout.text(), /ego-browser not found/);
  const aspect = io({ spawn() { throw new Error("no"); } });
  assert.equal(await runCli("generate", ["--idea", "cup", "--aspect", "wide"], aspect), 1);
  assert.match(aspect.stdout.text(), /bad-aspect/);
  const relative = io();
  assert.equal(await runCli("generate", ["--idea", "cup", "--yes", "--out", "cup.png"], relative), 1);
  assert.match(relative.stderr.text(), /absolute/);
});

test("yes spawns ego and prints the saved path without claiming success on a lost result", async () => {
  let entry = "";
  const deps = io({
    fs: {
      promises: {
        writeFile: async (_file, text) => { entry = text; },
        rm: async () => { throw new Error("rm"); },
      },
    },
    spawn() {
      return childWith({
        stdout: `${RESULT_TAG}${JSON.stringify({ exitCode: 0, ok: true, path: "/tmp/cup.png", code: "saved" })}\n`,
        stderr: "noise\nCHATGPT_IMAGE_GEN ignore\n",
      });
    },
  });
  assert.equal(await runCli("generate", ["--idea", "a ceramic cup", "--yes", "--out", "/tmp/cup.png"], deps), 0);
  assert.equal(deps.stdout.text(), "/tmp/cup.png\n");
  assert.match(entry, /executeGenerate/);
  assert.match(entry, /a ceramic cup/);
  assert.match(deps.stderr.text(), /noise/);
  assert.doesNotMatch(deps.stderr.text(), /ignore/);

  const json = io({
    spawn() {
      return childWith({ stdout: `${RESULT_TAG}${JSON.stringify({ exitCode: 2, code: "login-required", submitted: false })}\n` });
    },
  });
  assert.equal(await runCli("generate", ["--idea", "a ceramic cup", "--yes", "--json", "--out", "/tmp/cup.png"], json), 2);
  assert.match(json.stdout.text(), /login-required/);

  const lost = io({
    spawn() { return childWith({ stdout: "still working\n", code: 0 }); },
  });
  assert.equal(await runCli("check", [], lost), 1);
  assert.match(lost.stdout.text(), /still working/);
  assert.doesNotMatch(lost.stdout.text(), /saved/);

  const failed = io({
    spawn() { return childWith({ error: new Error("spawn-fail") }); },
  });
  assert.equal(await runCli("check", [], failed), 1);
  assert.match(failed.stderr.text(), /spawn-fail/);

  const disk = io({
    fs: { promises: { writeFile: async () => { throw new Error("disk"); }, rm: async () => {} } },
    spawn() { throw new Error("should not"); },
  });
  assert.equal(await runCli("cleanup", [], disk), 1);
  assert.match(disk.stderr.text(), /disk/);
});

test("the built-in probe is used when whichEgo is not injected", async () => {
  const missing = io({
    whichEgo: undefined,
    spawnSync: () => ({ error: new Error("no bin") }),
    env: {},
    spawn() { throw new Error("nope"); },
  });
  assert.equal(await runCli("check", [], missing), 2);
  const present = io({
    whichEgo: undefined,
    spawnSync: () => ({ status: 0 }),
    spawn() {
      return childWith({ stdout: `${RESULT_TAG}${JSON.stringify({ exitCode: 0, ok: true, logged_in: true })}\n`, close: null });
    },
  });
  assert.equal(await runCli("check", ["--keep"], present), 0);
});

test("a writer without promises still launches", async () => {
  let wrote = false;
  const deps = io({
    fs: {
      writeFile: async (_file, text) => { wrote = text.includes("executeCheck"); },
      rm: async () => {},
    },
    spawn() {
      return childWith({ stdout: `${RESULT_TAG}${JSON.stringify({ exitCode: 0, logged_in: true })}\n` });
    },
  });
  assert.equal(await runCli("check", [], deps), 0);
  assert.equal(wrote, true);
});
