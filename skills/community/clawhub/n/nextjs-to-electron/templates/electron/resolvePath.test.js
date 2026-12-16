const { test } = require("node:test");
const assert = require("node:assert");
const path = require("path");
const { resolveAssetPath } = require("./resolvePath");

const OUT = path.join("C:", "out");
const j = (...p) => path.join(OUT, ...p);

test("root maps to index.html", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/", () => true), j("index.html"));
});
test("clean locale path falls back to <path>.html", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/zh", (p) => p === j("zh.html")), j("zh.html"));
});
test("zh-hant is not matched as zh", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/zh-hant", (p) => p === j("zh-hant.html")), j("zh-hant.html"));
});
test("asset with extension served directly", () => {
  const exists = (p) => p === j("_next", "static", "x.js");
  assert.strictEqual(resolveAssetPath(OUT, "/_next/static/x.js", exists), j("_next", "static", "x.js"));
});
test("dir index fallback", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/foo", (p) => p === j("foo", "index.html")), j("foo", "index.html"));
});
test("missing falls back to 404.html", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/nope", () => false), j("404.html"));
});
test("blocks path traversal", () => {
  assert.ok(resolveAssetPath(OUT, "/../../secret", () => false).startsWith(OUT));
});
test("blocks bare /.. escape", () => {
  assert.strictEqual(resolveAssetPath(OUT, "/..", () => false), j("404.html"));
});
