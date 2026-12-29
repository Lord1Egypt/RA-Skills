import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import test from "node:test";
import sharp from "sharp";

const inspect = fileURLToPath(new URL("../inspect.mjs", import.meta.url));
const icons = fileURLToPath(new URL("../icons.mjs", import.meta.url));
const contrast = fileURLToPath(new URL("../check-contrast.mjs", import.meta.url));

function project(t) {
  const cwd = mkdtempSync(join(tmpdir(), "html shot project "));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  return {
    file: (name) => join(cwd, name),
    run: (script, ...args) => spawnSync(process.execPath, [script, ...args], { cwd, encoding: "utf8" }),
  };
}

function png(size, alpha) {
  return sharp({ create: { width: size, height: size, channels: 4, background: { r: 12, g: 34, b: 56, alpha } } }).png();
}

test("contrast reads the project's local CSS and rejects unmeasurable pages",
  {skip: process.env.CI !== "true" && !process.env.HTML_SHOT_EXECUTABLE}, t => {
    const {file, run} = project(t);
    writeFileSync(file("share.html"), '<link rel="stylesheet" href="colors.css"><p>Text</p>');
    writeFileSync(file("colors.css"), "p { color: black; background: white }");
    const ok = run(contrast, "share.html");
    assert.equal(ok.status, 0, ok.stderr);
    assert.match(ok.stdout, /1 text elements/);
    writeFileSync(file("colors.css"), "p { color: #ddd; background: white }");
    const low = run(contrast, "share.html");
    assert.equal(low.status, 1);
    assert.match(low.stderr, /Increase contrast/);
    writeFileSync(file("share.html"), "<img alt='No measurable text'>");
    const empty = run(contrast, "share.html");
    assert.equal(empty.status, 1);
    assert.match(empty.stderr, /NO INPUT/);
  });

test("inspect verifies the decoded pixels, including real transparency and encoded format", async t => {
  const { file, run } = project(t);
  await png(20, 0.5).toFile(file("preview art.png"));
  const pass = run(inspect, "--size", "20x20", "--format", "png", "--opacity", "transparent", "preview art.png");
  assert.equal(pass.status, 0, pass.stderr);
  assert.equal(JSON.parse(pass.stdout).opaque, false);
  for (const [option, value, message] of [
    ["--size", "19x20", /expected 19x20, found 20x20/],
    ["--format", "webp", /expected webp, found png/],
    ["--opacity", "opaque", /expected opaque pixels/],
  ]) {
    const fail = run(inspect, option, value, "preview art.png");
    assert.equal(fail.status, 1);
    assert.match(fail.stderr, message);
  }
});

test("inspect checks real icon outputs and rejects damaged or unsuitable variants", async t => {
  const { file, run } = project(t);
  await png(512, 0.5).toFile(file("master.png"));
  const generated = run(icons, "master.png", ".", "--only", "ico,apple,pwa");
  assert.equal(generated.status, 0, generated.stderr);
  const good = run(inspect, "--icon", "favicon.ico", "apple-touch-icon.png", "icon-192.png", "icon-512.png");
  assert.equal(good.status, 0, good.stderr);
  assert.equal(good.stdout.trim().split("\n").length, 4);

  await png(180, 0.5).toFile(file("apple-touch-icon.png"));
  await png(191, 1).toFile(file("icon-192.png"));
  writeFileSync(file("favicon.ico"), Buffer.from([0, 0, 1, 0, 1, 0]));
  const bad = run(inspect, "--icon", "favicon.ico", "apple-touch-icon.png", "icon-192.png");
  assert.equal(bad.status, 1, bad.stderr);
  assert.match(bad.stderr, /truncated ICO directory/);
  assert.match(bad.stderr, /Apple touch icons must be fully opaque/);
  assert.match(bad.stderr, /expected a square PNG with size 192/);
});

test("inspect custom ICO sizes exactly, without weakening standard icon validation", async t => {
  const { file, run } = project(t);
  await png(40, 0.5).toFile(file("mark.png"));
  const built = run(icons, "mark.png", ".", "--only", "ico", "--ico-frame", "40=mark.png", "--ico-frame", "20=mark.png");
  assert.equal(built.status, 0, built.stderr);
  assert.equal(run(inspect, "--icon", "favicon.ico").status, 1);
  const good = run(inspect, "--icon", "--ico-sizes", "40,20", "favicon.ico");
  assert.equal(good.status, 0, good.stderr);
  assert.deepEqual(JSON.parse(good.stdout).frames, [20, 40]);
  for (const sizes of ["20", "20,40,256", "20,20", "0,40", "20,257", "20,", "2e1,40"]) {
    const bad = run(inspect, "--icon", "--ico-sizes", sizes, "favicon.ico");
    assert.equal(bad.status, 1, bad.stdout);
  }
  assert.equal(run(inspect, "--ico-sizes", "20,40", "favicon.ico").status, 1);
  assert.equal(run(inspect, "--icon", "--ico-sizes", "20,40", "mark.png").status, 1);
});
