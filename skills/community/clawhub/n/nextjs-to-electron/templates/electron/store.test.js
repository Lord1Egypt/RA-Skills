const { test } = require("node:test");
const assert = require("node:assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { createStore } = require("./store");
function tmp(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "store-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return dir;
}

test("returns fallback when unset", (t) => {
  assert.strictEqual(createStore(tmp(t)).get("locale", "en"), "en");
});
test("persists across instances", (t) => {
  const dir = tmp(t);
  createStore(dir).set("locale", "zh");
  assert.strictEqual(createStore(dir).get("locale", "en"), "zh");
});
test("corrupt JSON does not throw", (t) => {
  const dir = tmp(t);
  fs.writeFileSync(path.join(dir, "app-state.json"), "{ not json");
  assert.strictEqual(createStore(dir).get("locale", "en"), "en");
});
test("round-trips object values", (t) => {
  const dir = tmp(t);
  createStore(dir).set("windowState", { width: 800, height: 600 });
  assert.deepStrictEqual(createStore(dir).get("windowState", {}), { width: 800, height: 600 });
});

test("autosave preserves unreadable state and unknown fields", (t) => {
  const dir = tmp(t);
  const file = path.join(dir, "app-state.json");
  for (const raw of ["{", "null", "[]", "false"]) {
    fs.writeFileSync(file, raw);
    const store = createStore(dir);
    assert.strictEqual(store.get("locale", "en"), "en");
    store.set("locale", "ja");
    assert.strictEqual(fs.readFileSync(file, "utf8"), raw);
  }
  const invalid = Buffer.concat([Buffer.from('{"name":"'), Buffer.from([255]), Buffer.from('"}')]);
  fs.writeFileSync(file, invalid);
  createStore(dir).set("locale", "ja");
  assert.deepStrictEqual(fs.readFileSync(file), invalid);

  fs.writeFileSync(file, JSON.stringify({ locale: "zh", custom: true }));
  const store = createStore(dir);
  const circular = {};
  circular.loop = circular;
  store.set("windowState", circular);
  store.set("locale", "ja");
  assert.deepStrictEqual(JSON.parse(fs.readFileSync(file, "utf8")), {locale: "ja", custom: true});
  assert.deepStrictEqual(fs.readdirSync(dir), ["app-state.json"]);
});
