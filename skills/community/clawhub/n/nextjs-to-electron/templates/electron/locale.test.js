const { test } = require("node:test");
const assert = require("node:assert/strict");
const { startUrl, parseLocale } = require("./locale");
const { SCHEME, LOCALES, DEFAULT_LOCALE } = require("./constants");
const base = `${SCHEME}://local/`;
const fakeStore = value => ({ get: (_, fallback) => value ?? fallback });

test("unset and removed locales use the configured entry", () => {
  assert.ok(!DEFAULT_LOCALE || LOCALES.includes(DEFAULT_LOCALE));
  assert.equal(startUrl(fakeStore()), base + DEFAULT_LOCALE);
  assert.equal(startUrl(fakeStore("__removed__")), base + DEFAULT_LOCALE);
  assert.equal(startUrl(fakeStore("__removed__"), "fallback"), base + "fallback");
});

test("saved locales use their exact clean and HTML routes", () => {
  for (const code of LOCALES) {
    assert.equal(startUrl(fakeStore(code), "fallback"), base + code);
    assert.equal(parseLocale(base + code), code);
    assert.equal(parseLocale(base + code + ".html"), code);
    assert.equal(parseLocale(base + code + "/settings"), code);
  }
});

test("root and static assets are not saved locales", () => {
  assert.equal(parseLocale(base + "_next/static/x.js"), null);
  assert.equal(parseLocale(base), null);
});
