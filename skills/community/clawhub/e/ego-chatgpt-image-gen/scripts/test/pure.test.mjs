import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import {
  MAX_IMAGE_BYTES,
  assertOutputPath,
  classifyGeneration,
  classifyLogin,
  decodeDataUrl,
  egoMissingSummary,
  extensionKind,
  extractTaggedJson,
  formatResult,
  freshImages,
  imageKey,
  isAllowedImageSrc,
  isAuthUrl,
  limitNotice,
  needsRepaint,
  parseCheckArgs,
  parseCleanupArgs,
  parseEnrichArgs,
  parseGenerateArgs,
  pollPlan,
  refusalNotice,
  resolveProcessExit,
  saveImage,
  sniffImage,
  strip,
} from "../lib/pure.mjs";

const PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==",
  "base64",
);
const JPEG = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff]), Buffer.alloc(40, 1)]);
const WEBP = Buffer.concat([Buffer.from("RIFF"), Buffer.alloc(4), Buffer.from("WEBP"), Buffer.alloc(24)]);
const GIF = Buffer.concat([Buffer.from("GIF89a"), Buffer.alloc(40, 2)]);

test("login classification fails closed", () => {
  assert.equal(isAuthUrl("https://auth.openai.com/authorize?token=secret"), true);
  assert.equal(isAuthUrl("https://chatgpt.com/auth/login"), true);
  assert.equal(isAuthUrl("https://chatgpt.com/"), false);
  assert.equal(isAuthUrl("not a url"), false);
  assert.equal(classifyLogin({ url: "https://chatgpt.com/auth/login" }).code, "login-required");
  assert.equal(classifyLogin({ url: "https://chatgpt.com/", loginCta: true }).code, "login-required");
  assert.equal(classifyLogin({ url: "https://chatgpt.com/", accountControl: true }).logged_in, true);
  assert.equal(classifyLogin({
    url: "https://chatgpt.com/",
    accountControl: true,
    loginCta: true,
  }).code, "login-unproven");
  assert.equal(classifyLogin({ url: "https://chatgpt.com/" }).code, "login-unproven");
  assert.equal(needsRepaint({ evaluateFailed: true }), true);
  assert.equal(needsRepaint(null), true);
  assert.equal(needsRepaint({ ok: false }), true);
  assert.equal(needsRepaint({ ok: true, accountControl: true }), false);
  assert.equal(needsRepaint({ ok: true, loginCta: true }), false);
  assert.equal(needsRepaint({ ok: true, url: "https://auth.openai.com/" }), false);
  assert.equal(needsRepaint({ ok: true, url: "https://chatgpt.com/" }), true);
});

test("generation state prefers a limit notice over an old or new image", () => {
  const before = { images: [{ src: "https://files.oaiusercontent.com/old.png?sig=1" }] };
  const limited = classifyGeneration(before, {
    assistantText: "secret@example.com " + "x".repeat(80) + " You reached your image creation limit today",
    images: [{ src: "https://files.oaiusercontent.com/new.png" }],
  });
  assert.equal(limited.code, "rate-limited");
  assert.match(limited.notice, /image creation limit/);
  assert.doesNotMatch(limited.notice, /secret@example.com/);
  assert.equal(limitNotice("hello"), "");
  const fresh = classifyGeneration(before, {
    images: [{ src: "https://files.oaiusercontent.com/new.png?sig=2" }],
  });
  assert.equal(fresh.code, "image-ready");
  assert.match(fresh.image.src, /new\.png/);
  const same = classifyGeneration(before, {
    images: [{ src: "https://files.oaiusercontent.com/old.png?sig=9" }],
  });
  assert.equal(same.code, "pending");
  const refused = classifyGeneration({ images: [] }, { assistantText: "I can't create that image" });
  assert.equal(refused.code, "generation-failed");
  assert.equal(refusalNotice("a normal caption"), "");
  assert.equal(classifyGeneration({}, { text: "图片生成上限已到" }).code, "rate-limited");
  assert.equal(imageKey("blob:https://chatgpt.com/1"), "blob:https://chatgpt.com/1");
  assert.equal(imageKey("not a url"), "not a url");
  assert.equal(freshImages({}, {}).length, 0);
});

test("image bytes and output paths are checked before a file is trusted", () => {
  assert.equal(sniffImage(PNG), "png");
  assert.equal(sniffImage(JPEG), "jpeg");
  assert.equal(sniffImage(WEBP), "webp");
  assert.equal(sniffImage(GIF), "gif");
  assert.equal(sniffImage(Buffer.from("<html>".padEnd(40, " "))), "");
  assert.equal(sniffImage(PNG.subarray(0, 8)), "");
  assert.equal(extensionKind("/tmp/a.jpg"), "jpeg");
  assert.equal(extensionKind("/tmp/a.txt"), "");
  assert.equal(assertOutputPath("/tmp/chatgpt-image-gen.png"), "/tmp/chatgpt-image-gen.png");
  assert.throws(() => assertOutputPath("relative.png"), /absolute/);
  assert.throws(() => assertOutputPath("/"), /root/);
  assert.throws(() => assertOutputPath("/tmp/a.txt"), /png/);
  assert.throws(() => assertOutputPath(""), /Missing/);
  assert.throws(() => assertOutputPath("/tmp/a.png\0"), /not a file/);
  assert.equal(isAllowedImageSrc("https://files.oaiusercontent.com/a.png"), true);
  assert.equal(isAllowedImageSrc("https://chatgpt.com/a.png"), true);
  assert.equal(isAllowedImageSrc("https://cdn.openai.com/a.png"), true);
  assert.equal(isAllowedImageSrc("blob:https://chatgpt.com/1"), true);
  assert.equal(isAllowedImageSrc(`data:image/png;base64,${PNG.toString("base64")}`), true);
  assert.equal(isAllowedImageSrc("https://evil.example/a.png"), false);
  assert.equal(isAllowedImageSrc("http://files.oaiusercontent.com/a.png"), false);
  assert.equal(isAllowedImageSrc("data:image/svg+xml;base64,aaa"), false);
  assert.equal(isAllowedImageSrc("notaurl"), false);
  const decoded = decodeDataUrl(`data:image/png;base64,${PNG.toString("base64").slice(0, 8)} ${PNG.toString("base64").slice(8)}`);
  assert.ok(decoded.equals(PNG));
  assert.equal(decodeDataUrl("data:text/plain;base64,YQ=="), null);
});

test("saveImage writes only a matching image and can refuse an existing file", async () => {
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "chatgpt-image-gen-"));
  const file = path.join(dir, "out.png");
  const saved = await saveImage({ fsImpl: fs, file, bytes: PNG });
  assert.equal(saved.ok, true);
  assert.equal(saved.bytes, PNG.length);
  assert.ok(fs.readFileSync(file).equals(PNG));
  const again = await saveImage({ fsImpl: fs, file, bytes: PNG });
  assert.equal(again.code, "output-exists");
  const forced = await saveImage({ fsImpl: fs, file, bytes: PNG, force: true });
  assert.equal(forced.ok, true);
  const jpegPath = path.join(dir, "out.png");
  const mismatch = await saveImage({ fsImpl: fs, file: jpegPath, bytes: JPEG, force: true });
  assert.equal(mismatch.code, "type-mismatch");
  assert.equal(mismatch.media_type, "jpeg");
  assert.equal(sniffImage(fs.readFileSync(file)), "png");
  const junk = await saveImage({ fsImpl: fs, file, bytes: Buffer.alloc(40, 1), force: true });
  assert.equal(junk.code, "not-an-image");
  const huge = Buffer.alloc(MAX_IMAGE_BYTES + 1);
  PNG.copy(huge);
  assert.equal((await saveImage({ fsImpl: fs, file, bytes: huge, force: true })).code, "image-too-large");
  const lying = {
    existsSync: () => false,
    promises: {
      mkdir: async () => {},
      writeFile: async () => {},
      readFile: async () => Buffer.alloc(32, 3),
    },
  };
  assert.equal((await saveImage({ fsImpl: lying, file, bytes: PNG })).code, "write-mismatch");
  await fs.promises.rm(dir, { recursive: true, force: true });
});

test("cli parsers and result formatting stay offline", () => {
  assert.equal(parseCheckArgs(["--help"]).help, true);
  assert.equal(parseCheckArgs(["--keep", "--json"]).keep, true);
  assert.equal(parseCleanupArgs(["--task-name", "other"]).taskName, "other");
  assert.equal(parseEnrichArgs(["--idea", "cup", "--domain", "photo", "--constraint", "keep the chip"]).constraints[0], "keep the chip");
  assert.equal(parseGenerateArgs(["--idea", "cup"]).out, "");
  assert.throws(() => parseEnrichArgs(["cup"]), /Unexpected/);
  assert.throws(() => parseEnrichArgs(["--idea"]), /Missing value/);
  assert.throws(() => parseGenerateArgs(["--nope"]), /Unknown/);
  assert.throws(() => parseGenerateArgs(["--idea", "cup", "--timeout-ms", "5"]), /timeout/);
  assert.throws(() => parseGenerateArgs(["--idea", "cup", "--yes", "--out", "relative.png"]), /absolute/);
  const planned = parseGenerateArgs(["--idea", "cup", "--out", "/tmp/cup.png"]);
  assert.equal(planned.yes, false);
  assert.equal(planned.out, "/tmp/cup.png");
  const go = parseGenerateArgs(["--idea", "cup", "--yes", "--force", "--out", "/tmp/cup.jpg", "--timeout-ms", "180000"]);
  assert.equal(go.yes, true);
  assert.equal(pollPlan(180000).pollAttempts, 36);
  assert.equal(pollPlan(1000).pollAttempts, 1);
  const missing = egoMissingSummary("generate");
  assert.equal(missing.exitCode, 2);
  assert.match(missing.how_to_login_zh[0], /Ego Lite/);
  assert.equal(formatResult(null), "");
  const enrichText = formatResult({ command: "enrich", ok: true, domain: "photo", words: 80, generate: true, prompt: "Subject: cup." });
  assert.match(enrichText, /Subject: cup\./);
  const held = formatResult({ confirmation_required: true, domain: "photo", words: 80, prompt: "Subject: cup.", out: "/tmp/cup.png" });
  assert.match(held, /not sent/);
  assert.match(held, /Nothing is sent without --yes/);
  assert.equal(formatResult({ exitCode: 0, path: "/tmp/cup.png" }), "/tmp/cup.png\n");
  assert.match(formatResult({ exitCode: 2, code: "login-required" }, { asJson: true }), /login-required/);
  assert.deepEqual(strip({ a: "", b: "x", c: null }), { b: "x" });
  const tagged = `noise\nCHATGPT_IMAGE_GEN ${JSON.stringify({ exitCode: 0, path: "/tmp/cup.png" })}\n`;
  assert.equal(extractTaggedJson(tagged).path, "/tmp/cup.png");
  assert.equal(extractTaggedJson("CHATGPT_IMAGE_GEN {"), null);
  assert.equal(extractTaggedJson("none"), null);
  assert.equal(resolveProcessExit(tagged, 7), 0);
  assert.equal(resolveProcessExit("no tag", 0), 1);
  assert.equal(resolveProcessExit("no tag", 2), 2);
});
