const { test } = require("node:test");
const assert = require("node:assert");
const { createWindowStateKeeper } = require("./window-state");

// In-memory store + a controllable fake window — no Electron needed.
function memStore(init = {}) {
  const data = { ...init };
  return { get: (k, fb) => (data[k] !== undefined ? data[k] : fb), set: (k, v) => { data[k] = v; }, raw: () => data };
}
function fakeWin({ maximized = false, minimized = false, bounds = { x: 10, y: 20, width: 900, height: 700 } } = {}) {
  const h = {};
  return {
    maximizeCalled: false,
    isMaximized: () => maximized,
    isMinimized: () => minimized,
    getBounds: () => bounds,
    on: (ev, fn) => { (h[ev] = h[ev] || []).push(fn); },
    maximize() { this.maximizeCalled = true; },
    _fire: (ev) => (h[ev] || []).forEach((f) => f()),
    _setMaximized: (v) => { maximized = v; },
  };
}

test("saved defaults to 1200x800 when store empty", () => {
  assert.deepStrictEqual(createWindowStateKeeper(memStore()).saved, { width: 1200, height: 800 });
});
test("normal resize persists bounds with maximized:false", () => {
  const store = memStore();
  const win = fakeWin({ bounds: { x: 10, y: 20, width: 900, height: 700 } });
  createWindowStateKeeper(store).track(win);
  win._fire("close");
  assert.deepStrictEqual(store.raw().windowState, { x: 10, y: 20, width: 900, height: 700, maximized: false });
});
test("first-run maximize (before any move) still persists a size", () => {
  const store = memStore(); // empty
  const win = fakeWin({ maximized: true });
  createWindowStateKeeper(store).track(win);
  win._fire("close");
  const s = store.raw().windowState;
  assert.strictEqual(s.maximized, true);
  assert.strictEqual(s.width, 1200);  // NOT undefined — the bug the `saved` fallback prevents
  assert.strictEqual(s.height, 800);
});
test("un-maximize clears the maximized flag", () => {
  const store = memStore({ windowState: { x: 5, y: 6, width: 800, height: 600, maximized: false } });
  const win = fakeWin({ maximized: true, bounds: { x: 5, y: 6, width: 800, height: 600 } });
  createWindowStateKeeper(store).track(win);
  win._fire("close");                       // maximized save
  assert.strictEqual(store.raw().windowState.maximized, true);
  win._setMaximized(false);
  win._fire("close");                       // restore
  assert.strictEqual(store.raw().windowState.maximized, false);
});
test("saved.maximized triggers win.maximize() on track", () => {
  const win = fakeWin();
  createWindowStateKeeper(memStore({ windowState: { width: 800, height: 600, maximized: true } })).track(win);
  assert.strictEqual(win.maximizeCalled, true);
});

test("invalid saved bounds cannot prevent launch", () => {
  for (const windowState of [null, { width: 0, height: 800 }, { width: "900", height: 700 }]) {
    const keeper = createWindowStateKeeper(memStore({ windowState }));
    assert.deepStrictEqual(keeper.saved, {width: 1200, height: 800});
    keeper.track(fakeWin());
  }
});
