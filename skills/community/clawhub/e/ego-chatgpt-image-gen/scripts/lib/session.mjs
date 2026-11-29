// Node-side adapter around one Ego page. DOM work goes through chatgptAct.
import { chatgptAct } from "./dom.mjs";
import { decodeDataUrl, isAllowedImageSrc, MAX_IMAGE_BYTES } from "./pure.mjs";

export async function readImageInPage(target) {
  const response = await fetch(target);
  if (!response || !response.ok) return { ok: false, status: response ? response.status : 0 };
  const buf = await response.arrayBuffer();
  const bytes = new Uint8Array(buf);
  if (bytes.length > 20000000) return { ok: false, status: 413 };
  let binary = "";
  for (let i = 0; i < bytes.length; i += 1) binary += String.fromCharCode(bytes[i]);
  return { ok: true, b64: btoa(binary) };
}

export function createChatgptSession({ task, page, keep = false, timings = {} } = {}) {
  if (!task || !page) throw new Error("createChatgptSession requires task and page");
  let finished = false;
  const navigationMs = timings.navigationMs ?? 45_000;
  const waitMs = timings.waitMs ?? 1000;

  async function pause(ms) {
    if (ms && page && typeof page.waitForTimeout === "function") await page.waitForTimeout(ms);
  }

  async function act(op, extra = {}) {
    try {
      const result = await page.evaluate(chatgptAct, { op, ...extra });
      return result || { ok: false, error: "empty evaluate result" };
    } catch (error) {
      return { ok: false, evaluateFailed: true, error: String(error && error.message ? error.message : error) };
    }
  }

  return {
    spaceId: task.spaceId,
    async goto(url) {
      await page.goto(url, { waitUntil: "domcontentloaded", timeout: navigationMs });
      try {
        if (typeof page.waitForLoadState === "function") {
          await page.waitForLoadState("networkidle", { timeout: 8_000 });
        }
      } catch {
        // ChatGPT keeps requests open after the shell is ready.
      }
    },
    async probe() {
      return act("probe");
    },
    async read() {
      return act("read");
    },
    async pause(ms) {
      await pause(ms ?? waitMs);
    },
    async fillComposer(text) {
      const marked = await act("mark-composer");
      if (!marked.ok) {
        return { ok: false, submitted: false, code: "composer-unproven", count: marked.count || 0 };
      }
      try {
        if (typeof page.fill === "function") {
          await page.fill(marked.selector, text);
        } else if (page.keyboard && typeof page.keyboard.insertText === "function") {
          const focused = await act("focus-composer");
          if (!focused.ok) return { ok: false, submitted: false, code: "composer-unproven" };
          await page.keyboard.insertText(text);
        } else {
          return { ok: false, submitted: false, code: "composer-api-missing" };
        }
      } catch (error) {
        return { ok: false, submitted: false, code: "composer-fill-failed", error: String(error.message || error) };
      }
      const read = await act("read-composer");
      const value = read && read.value ? String(read.value) : "";
      const needle = String(text || "").slice(0, 40);
      if (!read || !read.ok || !needle || !value.includes(needle)) {
        return { ok: false, submitted: false, code: "composer-readback-failed" };
      }
      return { ok: true, submitted: false };
    },
    async submit() {
      // Enter is inferred from a normal chat composer. It was not captured on 2026-11-29.
      try {
        if (!page.keyboard || typeof page.keyboard.press !== "function") {
          return { ok: false, submitted: false, code: "submit-api-missing" };
        }
        await page.keyboard.press("Enter");
        return { ok: true, submitted: true };
      } catch (error) {
        return { ok: false, submitted: true, code: "submit-failed", error: String(error.message || error) };
      }
    },
    async fetchImage(src) {
      if (!isAllowedImageSrc(src)) return { ok: false, code: "image-host-unproven" };
      const inline = decodeDataUrl(src);
      if (inline) {
        if (inline.length > MAX_IMAGE_BYTES) return { ok: false, code: "image-too-large" };
        return { ok: true, bytes: inline };
      }
      if (typeof page.evaluate !== "function") return { ok: false, code: "download-failed" };
      let result;
      try {
        result = await page.evaluate(readImageInPage, src);
      } catch (error) {
        return { ok: false, code: "download-failed", error: String(error.message || error) };
      }
      if (!result || !result.ok || !result.b64) {
        return { ok: false, code: result && result.status === 413 ? "image-too-large" : "download-failed" };
      }
      const bytes = Buffer.from(result.b64, "base64");
      if (bytes.length > MAX_IMAGE_BYTES) return { ok: false, code: "image-too-large" };
      return { ok: true, bytes };
    },
    async finish() {
      if (finished) return;
      finished = true;
      if (keep) return;
      if (typeof task.finish === "function") await task.finish({ keep: [] });
    },
  };
}
