// Page snapshot for chatgpt.com.
// page.evaluate serializes chatgptAct alone, so helpers stay inside the function.
//
// Most login names are inferred, not captured in Ego on 2026-11-29.
// The Chinese profile button name "打开个人资料菜单" was captured in Ego space 310.
// The Help Center says a signed-out visitor can still be asked to log in when a
// prompt is sent, so a composer by itself is not proof of a session.
// data-message-author-role is a long-standing public attribute and was not recaptured.
// If it is absent, refusal text is not read and generation fails closed on timeout.

export function chatgptAct(payload) {
  const doc = globalThis.document;
  if (!doc || typeof doc.querySelectorAll !== "function") {
    return { ok: false, error: "chatgptAct requires a document" };
  }
  const input = payload && typeof payload === "object" ? payload : {};
  const op = input.op || "probe";

  function normalize(value) {
    return String(value ?? "").replace(/\s+/g, " ").trim();
  }

  function attr(el, name) {
    if (!el || typeof el.getAttribute !== "function") return "";
    const value = el.getAttribute(name);
    return value == null ? "" : String(value);
  }

  function hidden(el) {
    if (!el || typeof el.hasAttribute !== "function") return false;
    if (el.hasAttribute("hidden") || el.hasAttribute("disabled")) return true;
    return attr(el, "aria-hidden") === "true";
  }

  function visible(el) {
    if (!el || hidden(el)) return false;
    if (typeof el.getClientRects === "function" && el.getClientRects().length === 0) return false;
    return true;
  }

  function nameOf(el) {
    return normalize(attr(el, "aria-label") || attr(el, "title") || el.textContent || "");
  }

  function qsa(selector) {
    try {
      return [...doc.querySelectorAll(selector)];
    } catch {
      return [];
    }
  }

  function pageUrl() {
    const loc = doc.location || globalThis.location || {};
    return String(loc.href || "");
  }

  function redact(url) {
    try {
      const parsed = new URL(url);
      parsed.search = "";
      parsed.hash = "";
      return parsed.toString();
    } catch {
      return String(url || "").split("?")[0];
    }
  }

  const loginNames = new Set(["log in", "sign up", "sign up for free", "登录", "注册"]);
  const accountNames = ["open profile menu", "profile menu", "account menu", "my account", "打开个人资料菜单", "个人资料", "我的账户"];

  function unique(list) {
    return list.filter((el, index) => el && list.indexOf(el) === index);
  }

  function composers() {
    return unique([
      ...qsa("textarea"),
      ...qsa("[contenteditable='true']"),
      ...qsa("[role='textbox']"),
    ]).filter(visible);
  }

  function controls() {
    return unique([...qsa("button"), ...qsa("a")]).filter(visible);
  }

  function snapshot() {
    const names = controls().map(nameOf).filter(Boolean);
    const lowered = names.map((name) => name.toLowerCase());
    const loginCta = lowered.some((name) => loginNames.has(name));
    const accountControl = lowered.some((name) => accountNames.some((account) => name === account || name.startsWith(`${account} `)));
    const images = qsa("img").filter(visible).map((img) => ({
      src: attr(img, "src") || img.currentSrc || "",
      alt: normalize(attr(img, "alt")),
      width: Number(img.naturalWidth || img.width || 0) || 0,
    })).filter((img) => {
      if (!img.src) return false;
      if (/avatar|profile-pic/i.test(`${img.src} ${img.alt}`)) return false;
      if (img.width > 0 && img.width < 64) return false;
      return true;
    });
    const assistant = qsa("[data-message-author-role='assistant']");
    const last = assistant[assistant.length - 1];
    const assistantText = last ? normalize(last.innerText || last.textContent || "").slice(0, 500) : "";
    const text = normalize(doc.body ? (doc.body.innerText || doc.body.textContent || "") : "").slice(0, 500);
    return {
      ok: true,
      url: redact(pageUrl()),
      title: normalize(doc.title || ""),
      composerCount: composers().length,
      loginCta,
      accountControl,
      images,
      assistantText,
      text,
    };
  }

  if (op === "probe" || op === "read") return snapshot();

  if (op === "mark-composer") {
    const found = composers();
    if (found.length !== 1) return { ok: false, count: found.length, error: "composer-unproven" };
    found[0].setAttribute("data-ego-chatgpt-composer", "1");
    return { ok: true, count: 1, selector: "[data-ego-chatgpt-composer='1']" };
  }

  if (op === "focus-composer") {
    const el = doc.querySelector("[data-ego-chatgpt-composer='1']");
    if (!el) return { ok: false, error: "composer-missing" };
    if (typeof el.focus === "function") el.focus();
    return { ok: true };
  }

  if (op === "read-composer") {
    const el = doc.querySelector("[data-ego-chatgpt-composer='1']");
    if (!el) return { ok: false, error: "composer-missing" };
    const value = el.value != null && el.value !== "" ? String(el.value) : String(el.textContent || "");
    return { ok: true, value };
  }

  return { ok: false, error: `unknown op: ${op}` };
}
