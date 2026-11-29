import assert from "node:assert/strict";
import test from "node:test";
import { createEgoBrowser } from "../lib/ego-deps.mjs";
import { readImageInPage, createChatgptSession } from "../lib/session.mjs";
import { createDocument, h } from "./dom-fixture.mjs";

const PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==";

function mountComposer() {
  createDocument(h("body", {}, [h("textarea")]), { href: "https://chatgpt.com/" });
}

function page(extra = {}) {
  return {
    waits: [],
    async goto() { this.went = true; },
    async waitForLoadState() { throw new Error("busy"); },
    async waitForTimeout(ms) { this.waits.push(ms); },
    async evaluate(fn, arg) {
      if (extra.evaluate) return extra.evaluate(fn, arg);
      return fn(arg);
    },
    async fill(selector, text) {
      if (extra.fill) return extra.fill(selector, text);
      const el = globalThis.document.querySelector(selector);
      el.value = text;
    },
    keyboard: extra.keyboard === null ? null : {
      pressed: "",
      async insertText(text) {
        const el = globalThis.document.querySelector("[data-ego-chatgpt-composer='1']");
        el.textContent = text;
      },
      async press(key) {
        if (extra.press) return extra.press(key);
        this.pressed = key;
      },
    },
  };
}

function session(extra = {}, keep = false) {
  mountComposer();
  const surface = page(extra);
  const task = { spaceId: "space-1", async finish() { task.finished = true; } };
  return { surface, task, chat: createChatgptSession({ task, page: surface, keep }) };
}

test("session refuses to construct without a page", () => {
  assert.throws(() => createChatgptSession({}), /task and page/);
});

test("fill, enter, and finish go through the single composer", async () => {
  const { surface, task, chat } = session();
  await chat.goto("https://chatgpt.com/");
  assert.equal(surface.went, true);
  const filled = await chat.fillComposer("Create one image from the following description.");
  assert.equal(filled.ok, true);
  assert.equal(filled.submitted, false);
  const sent = await chat.submit();
  assert.equal(sent.submitted, true);
  assert.equal(surface.keyboard.pressed, "Enter");
  await chat.pause(25);
  await chat.pause(0);
  assert.deepEqual(surface.waits, [25]);
  await chat.finish();
  await chat.finish();
  assert.equal(task.finished, true);
});

test("a kept session does not close the task", async () => {
  const { task, chat } = session({}, true);
  await chat.finish();
  assert.equal(task.finished, undefined);
});

test("composer and submit failures do not pretend the prompt was typed", async () => {
  createDocument(h("body", {}, [h("textarea"), h("div", { attrs: { role: "textbox" } })]));
  const many = createChatgptSession({ task: { spaceId: "s" }, page: page() });
  assert.equal((await many.fillComposer("hi")).code, "composer-unproven");

  const missingApi = session({ keyboard: null, fill: null });
  delete missingApi.surface.fill;
  assert.equal((await missingApi.chat.fillComposer("hi")).code, "composer-api-missing");

  const thrown = session({ fill: async () => { throw new Error("fill broke"); } });
  assert.equal((await thrown.chat.fillComposer("hi")).code, "composer-fill-failed");

  const readback = session({ fill: async (selector) => { globalThis.document.querySelector(selector).value = "nope"; } });
  assert.equal((await readback.chat.fillComposer("Create one image")).code, "composer-readback-failed");

  const typed = session({ fill: null });
  delete typed.surface.fill;
  assert.equal((await typed.chat.fillComposer("Create one image from text")).ok, true);

  const noPress = session();
  noPress.surface.keyboard = {};
  assert.equal((await noPress.chat.submit()).code, "submit-api-missing");
  const blew = session({ press: async () => { throw new Error("enter"); } });
  const failed = await blew.chat.submit();
  assert.equal(failed.submitted, true);
  assert.equal(failed.code, "submit-failed");
});

test("fetch accepts an allowlisted image and refuses an arbitrary host", async () => {
  const data = session();
  const inline = await data.chat.fetchImage(`data:image/png;base64,${PNG_B64}`);
  assert.equal(inline.ok, true);
  assert.equal(inline.bytes.length > 32, true);
  const evil = await data.chat.fetchImage("https://evil.example/a.png");
  assert.equal(evil.code, "image-host-unproven");

  const ok = session({
    evaluate: async (fn, arg) => (arg && arg.op ? fn(arg) : { ok: true, b64: PNG_B64 }),
  });
  const fetched = await ok.chat.fetchImage("https://files.oaiusercontent.com/a.png");
  assert.ok(fetched.bytes.length > 32);

  const down = session({ evaluate: async () => { throw new Error("net"); } });
  assert.equal((await down.chat.fetchImage("https://files.oaiusercontent.com/a.png")).code, "download-failed");
  const huge = session({ evaluate: async () => ({ ok: false, status: 413 }) });
  assert.equal((await huge.chat.fetchImage("https://chatgpt.com/a.png")).code, "image-too-large");
  const empty = session({ evaluate: async () => null });
  assert.equal((await empty.chat.fetchImage("blob:https://chatgpt.com/1")).code, "download-failed");
  const noEval = session();
  delete noEval.surface.evaluate;
  assert.equal((await noEval.chat.fetchImage("blob:https://chatgpt.com/1")).code, "download-failed");

  const probe = session({ evaluate: async () => { throw new Error("evaluate broke"); } });
  const failed = await probe.chat.probe();
  assert.equal(failed.evaluateFailed, true);
  const blank = session({ evaluate: async () => null });
  assert.match((await blank.chat.read()).error, /empty/);
});

test("in-page fetch returns base64 or a failure status", async () => {
  const previous = globalThis.fetch;
  globalThis.fetch = async () => ({ ok: false, status: 429 });
  assert.equal((await readImageInPage("https://files.oaiusercontent.com/a.png")).status, 429);
  globalThis.fetch = async () => ({
    ok: true,
    status: 200,
    async arrayBuffer() { return Buffer.from(PNG_B64, "base64").buffer; },
  });
  const ok = await readImageInPage("https://files.oaiusercontent.com/a.png");
  assert.equal(ok.ok, true);
  assert.equal(Buffer.from(ok.b64, "base64").length > 32, true);
  globalThis.fetch = async () => ({
    ok: true,
    status: 200,
    async arrayBuffer() { return Buffer.alloc(20000001).buffer; },
  });
  assert.equal((await readImageInPage("https://files.oaiusercontent.com/a.png")).status, 413);
  globalThis.fetch = previous;
});

test("ego browser opens a page and can close the space", async () => {
  await assert.rejects(() => createEgoBrowser().open({ taskName: "chatgpt-image-gen" }), /taskSpace/);
  assert.equal(createEgoBrowser().listSpaces(), null);
  let finished = 0;
  let opened = "";
  const browser = createEgoBrowser({
    taskSpace: async (name) => {
      opened = name;
      return {
        spaceId: "s",
        page() {
          return {
            async goto(url) { this.url = url; },
            async evaluate(fn, arg) { return fn(arg); },
          };
        },
        async finish() { finished += 1; },
      };
    },
    listSpaces: () => ["chatgpt-image-gen"],
  });
  assert.deepEqual(browser.listSpaces(), ["chatgpt-image-gen"]);
  const session = await browser.open({ taskName: "chatgpt-image-gen", startUrl: "https://chatgpt.com/" });
  assert.equal(opened, "chatgpt-image-gen");
  assert.equal(session.spaceId, "s");
  assert.equal(await browser.finishSpace({ name: "chatgpt-image-gen" }), true);
  assert.equal(finished, 1);
});
