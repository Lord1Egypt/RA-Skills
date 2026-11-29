import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { executeCheck, executeCleanup, executeGenerate } from "../lib/flow.mjs";

const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);
const JPEG = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(40, 1)]);
const LOGGED_IN = { ok: true, url: "https://chatgpt.com/", title: "ChatGPT", accountControl: true, loginCta: false };
const LOGGED_OUT = { ok: true, url: "https://chatgpt.com/", title: "ChatGPT", accountControl: false, loginCta: true };
const IMAGE = "https://files.oaiusercontent.com/cup.png?sig=secret";

function harness(steps = {}) {
  const calls = [];
  const session = {
    spaceId: "space-1",
    async probe() {
      calls.push("probe");
      const next = steps.probes ? steps.probes.shift() : steps.probe;
      return next;
    },
    async goto() { calls.push("goto"); },
    async read() {
      calls.push("read");
      return steps.reads ? steps.reads.shift() : { ok: true, images: [] };
    },
    async fillComposer(text) {
      calls.push(["fill", text]);
      return steps.fill || { ok: true };
    },
    async submit() {
      calls.push("submit");
      return steps.submit || { ok: true, submitted: true };
    },
    async fetchImage(src) {
      calls.push(["fetch", src]);
      return steps.fetch || { ok: true, bytes: PNG };
    },
    async pause(ms) { calls.push(["pause", ms]); },
    async finish() {
      calls.push("finish");
      if (steps.finishError) throw new Error(steps.finishError);
    },
  };
  const browser = {
    async open() {
      calls.push("open");
      if (steps.openError) throw new Error(steps.openError);
      return session;
    },
    async finishSpace(entry) {
      calls.push(["finishSpace", entry.name]);
      if (steps.cleanupError) throw new Error(steps.cleanupError);
    },
  };
  return { calls, browser };
}

test("check-login stops with how to log in and does not treat a blank page as success", async () => {
  const out = harness({ probe: LOGGED_OUT });
  const loggedOut = await executeCheck({}, { browser: out.browser });
  assert.equal(loggedOut.exitCode, 2);
  assert.equal(loggedOut.code, "login-required");
  assert.match(loggedOut.how_to_login_zh.join("\n"), /不要代填密码/);
  assert.equal(out.calls.includes("goto"), false);
  assert.equal(Object.hasOwn(loggedOut, "cookie"), false);
  assert.doesNotMatch(JSON.stringify(loggedOut), /document\.cookie/);

  const blank = harness({
    probes: [
      { ok: true, url: "https://chatgpt.com/", title: "" },
      LOGGED_IN,
    ],
  });
  const recovered = await executeCheck({ keep: true }, { browser: blank.browser });
  assert.equal(recovered.exitCode, 0);
  assert.equal(recovered.logged_in, true);
  assert.equal(blank.calls.includes("goto"), true);

  const auth = harness({ probe: { ok: true, url: "https://auth.openai.com/authorize", title: "Auth" } });
  assert.equal((await executeCheck({}, { browser: auth.browser })).code, "login-required");

  const broken = harness({ openError: "no tab" });
  assert.equal((await executeCheck({}, { browser: broken.browser })).code, "probe-failed");
  const finish = harness({ probe: LOGGED_IN, finishError: "close" });
  const closed = await executeCheck({}, { browser: finish.browser });
  assert.equal(closed.exitCode, 0);
  assert.match(closed.finish_error, /close/);
});

test("generate does not type when login is missing or the page cannot be read", async () => {
  const out = harness({ probe: LOGGED_OUT });
  const result = await executeGenerate({ message: "Create one image", out: "/tmp/cup.png" }, { browser: out.browser });
  assert.equal(result.exitCode, 2);
  assert.equal(result.submitted, false);
  assert.equal(out.calls.some((call) => Array.isArray(call) && call[0] === "fill"), false);
  assert.match(result.how_to_login[0], /Ego Lite/);

  const unproven = harness({ probe: { ok: true, url: "https://chatgpt.com/", accountControl: false, loginCta: false } });
  assert.equal((await executeGenerate({ message: "x", out: "/tmp/cup.png" }, { browser: unproven.browser })).code, "login-unproven");
  assert.equal(unproven.calls.includes("submit"), false);

  const unread = harness({ probe: LOGGED_IN, reads: [{ ok: false, error: "empty evaluate result" }] });
  const failed = await executeGenerate({ message: "x", out: "/tmp/cup.png" }, { browser: unread.browser });
  assert.equal(failed.code, "probe-failed");
  assert.equal(unread.calls.includes("submit"), false);
});

test("a rate limit, refusal, or timeout does not save an image", async () => {
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "chatgpt-image-gen-flow-"));
  const file = path.join(dir, "out.png");
  const limited = harness({
    probe: LOGGED_IN,
    reads: [
      { ok: true, images: [] },
      { ok: true, images: [{ src: IMAGE }], assistantText: "You reached your image creation limit" },
    ],
  });
  const limit = await executeGenerate({
    message: "Create one image",
    out: file,
    pollAttempts: 2,
    pollWaitMs: 5,
  }, { browser: limited.browser });
  assert.equal(limit.exitCode, 1);
  assert.equal(limit.code, "rate-limited");
  assert.equal(limit.submitted, true);
  assert.equal(limited.calls.some((call) => Array.isArray(call) && call[0] === "fetch"), false);
  assert.equal(fs.existsSync(file), false);
  assert.doesNotMatch(JSON.stringify(limit), /sig=secret/);

  const refused = harness({
    probe: LOGGED_IN,
    reads: [
      { ok: true, images: [] },
      { ok: true, images: [], assistantText: "I can't generate that" },
    ],
  });
  assert.equal((await executeGenerate({ message: "x", out: file, pollAttempts: 1 }, { browser: refused.browser })).code, "generation-failed");

  const slow = harness({
    probe: LOGGED_IN,
    reads: [
      { ok: true, images: [{ src: IMAGE }] },
      { ok: true, images: [{ src: IMAGE }] },
      { ok: true, images: [{ src: IMAGE }] },
    ],
  });
  const timed = await executeGenerate({ message: "x", out: file, pollAttempts: 2, pollWaitMs: 5 }, { browser: slow.browser });
  assert.equal(timed.code, "generation-timeout");
  assert.deepEqual(slow.calls.filter((call) => Array.isArray(call) && call[0] === "pause"), [["pause", 5]]);
  await fs.promises.rm(dir, { recursive: true, force: true });
});

test("a new image is saved only when the bytes match the requested file", async () => {
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "chatgpt-image-gen-flow-"));
  const file = path.join(dir, "out.png");
  const ok = harness({
    probe: LOGGED_IN,
    reads: [
      { ok: true, images: [] },
      { ok: true, images: [{ src: IMAGE }] },
    ],
  });
  const saved = await executeGenerate({ message: "Create one image\n\nSubject: cup.", out: file, pollAttempts: 2 }, { browser: ok.browser });
  assert.equal(saved.exitCode, 0);
  assert.equal(saved.path, file);
  assert.equal(saved.verified, true);
  assert.equal(saved.media_type, "png");
  assert.ok(fs.readFileSync(file).equals(PNG));
  assert.equal(ok.calls.includes("finish"), true);
  assert.match(ok.calls.find((call) => Array.isArray(call) && call[0] === "fill")[1], /Subject: cup/);

  const mismatch = harness({
    probe: LOGGED_IN,
    reads: [{ ok: true, images: [] }, { ok: true, images: [{ src: IMAGE }] }],
    fetch: { ok: true, bytes: JPEG },
  });
  const bad = await executeGenerate({ message: "x", out: file, force: true, pollAttempts: 1 }, { browser: mismatch.browser });
  assert.equal(bad.code, "type-mismatch");
  assert.equal(sniff(file), "png");

  const host = harness({
    probe: LOGGED_IN,
    reads: [{ ok: true, images: [] }, { ok: true, images: [{ src: "https://evil.example/a.png" }] }],
    fetch: { ok: false, code: "image-host-unproven" },
  });
  assert.equal((await executeGenerate({ message: "x", out: file, force: true, pollAttempts: 1 }, { browser: host.browser })).code, "image-host-unproven");
  await fs.promises.rm(dir, { recursive: true, force: true });
});

function sniff(file) {
  const buf = fs.readFileSync(file);
  return buf[0] === 0x89 ? "png" : "other";
}

test("generate stops before the browser when the message or destination is not ready", async () => {
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "chatgpt-image-gen-flow-"));
  const file = path.join(dir, "out.png");
  await fs.promises.writeFile(file, PNG);
  const blocked = harness({ probe: LOGGED_IN });
  const exists = await executeGenerate({ message: "x", out: file }, { browser: blocked.browser });
  assert.equal(exists.code, "output-exists");
  assert.equal(blocked.calls.includes("open"), false);
  const missing = harness();
  assert.equal((await executeGenerate({ out: file }, { browser: missing.browser })).code, "message-missing");
  assert.equal(missing.calls.includes("open"), false);

  const composer = harness({ probe: LOGGED_IN, fill: { ok: false, code: "composer-unproven" } });
  const untyped = await executeGenerate({ message: "x", out: file, force: true }, { browser: composer.browser });
  assert.equal(untyped.code, "composer-unproven");
  assert.equal(composer.calls.includes("submit"), false);

  const unsent = harness({ probe: LOGGED_IN, submit: { ok: false, submitted: false, code: "submit-api-missing" } });
  assert.equal((await executeGenerate({ message: "x", out: file, force: true }, { browser: unsent.browser })).submitted, false);
  const maybe = harness({ probe: LOGGED_IN, submit: { ok: false, submitted: true, code: "submit-failed" } });
  const sent = await executeGenerate({ message: "x", out: file, force: true }, { browser: maybe.browser });
  assert.equal(sent.submitted, true);
  assert.equal(sent.code, "submit-failed");
  assert.equal(maybe.calls.includes("fetch"), false);

  const exploded = harness({ openError: "gone" });
  assert.equal((await executeGenerate({ message: "x", out: file, force: true }, { browser: exploded.browser })).code, "failed");
  await fs.promises.rm(dir, { recursive: true, force: true });
});

test("cleanup closes the skill space", async () => {
  const ok = harness();
  const closed = await executeCleanup({ taskName: "chatgpt-image-gen" }, { browser: ok.browser });
  assert.equal(closed.exitCode, 0);
  assert.deepEqual(ok.calls[0], ["finishSpace", "chatgpt-image-gen"]);
  const bad = harness({ cleanupError: "no" });
  assert.equal((await executeCleanup({}, { browser: bad.browser })).code, "cleanup-failed");
  assert.equal((await executeCleanup({}, { browser: {} })).code, "cleanup-failed");
});
