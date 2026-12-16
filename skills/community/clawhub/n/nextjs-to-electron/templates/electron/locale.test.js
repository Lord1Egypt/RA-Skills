const { test } = require("node:test");
const assert = require("node:assert");
const { startUrl, parseLocale } = require("./locale");
const fakeStore = (val) => ({ get: (_k, fb) => (val !== undefined ? val : fb), set() {} });

test("startUrl is root when unset", () => assert.strictEqual(startUrl(fakeStore(undefined)), "app://local/"));
test("startUrl carries locale when set", () => assert.strictEqual(startUrl(fakeStore("zh")), "app://local/zh"));
test("removed locale falls back to the exported entry", () => {
  assert.strictEqual(startUrl(fakeStore("removed")), "app://local/");
  assert.strictEqual(startUrl(fakeStore("removed"), "ja"), "app://local/ja");
  assert.strictEqual(startUrl(fakeStore("zh"), "ja"), "app://local/zh");
});
test("parseLocale reads .html pages", () => assert.strictEqual(parseLocale("app://local/zh.html"), "zh"));
test("parseLocale reads clean paths", () => assert.strictEqual(parseLocale("app://local/ja"), "ja"));
test("parseLocale distinguishes zh-hant from zh", () => assert.strictEqual(parseLocale("app://local/zh-hant"), "zh-hant"));
test("parseLocale returns null for non-locale/root", () => {
  assert.strictEqual(parseLocale("app://local/_next/static/x.js"), null);
  assert.strictEqual(parseLocale("app://local/"), null);
});
