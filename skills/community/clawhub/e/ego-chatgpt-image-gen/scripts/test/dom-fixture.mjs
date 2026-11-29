function matches(el, part) {
  if (part === "*") return true;
  let rest = String(part || "");
  let tag = "";
  if (/^[a-zA-Z]/.test(rest)) {
    const cut = rest.match(/^[a-zA-Z0-9-]*/)[0];
    tag = cut.toUpperCase();
    rest = rest.slice(cut.length);
  }
  if (tag && el.tagName !== tag) return false;
  if (rest.startsWith("#")) return String(el.id || "") === rest.slice(1);
  if (rest.startsWith(".")) {
    const cls = rest.slice(1).split("[")[0];
    rest = rest.slice(1 + cls.length);
    const classes = String(el.className || "").split(/\s+/);
    const wanted = cls.split(".").filter(Boolean);
    if (!wanted.every((name) => classes.includes(name))) return false;
  }
  if (rest.startsWith("[")) {
    const body = rest.slice(1, -1);
    const eq = body.match(/^([a-zA-Z0-9_-]+)=['"]?([^'"]+)['"]?$/);
    if (eq) return String(el.getAttribute(eq[1])) === eq[2];
    return false;
  }
  return rest === "";
}

function walk(node, out = []) {
  const kids = node.childNodes || (node.body ? [node.body] : []);
  for (const kid of kids) {
    if (!kid || kid.nodeType === 3) continue;
    out.push(kid);
    walk(kid, out);
  }
  return out;
}

export function queryAll(root, selector) {
  const parts = String(selector).trim().split(/\s+/);
  let current = [root];
  for (const part of parts) {
    const next = [];
    for (const node of current) {
      for (const el of walk(node)) {
        if (matches(el, part)) next.push(el);
      }
    }
    current = [...new Set(next)];
  }
  return current;
}

export function h(tag, props = {}, children = []) {
  const node = {
    tagName: String(tag).toUpperCase(),
    className: props.className || "",
    id: props.id || "",
    attrs: { ...(props.attrs || {}) },
    value: props.value ?? "",
    text: props.text || "",
    isContentEditable: Boolean(props.editable),
    nodeType: 1,
    childNodes: [],
    currentSrc: props.currentSrc || "",
    naturalWidth: props.naturalWidth || 0,
    width: props.width || 0,
  };
  if (props.editable) node.attrs.contenteditable = "true";
  if (props.hidden) node.attrs.hidden = "";
  if (props.disabled) node.attrs.disabled = "";
  node.getAttribute = (name) => (Object.prototype.hasOwnProperty.call(node.attrs, name) ? node.attrs[name] : null);
  node.setAttribute = (name, value) => { node.attrs[name] = String(value); };
  node.hasAttribute = (name) => Object.prototype.hasOwnProperty.call(node.attrs, name);
  node.getClientRects = () => (props.hidden || props.zero || props.disabled ? [] : [{ width: 10, height: 10 }]);
  Object.defineProperty(node, "innerText", {
    get() { return node.text; },
    set(value) { node.text = String(value); },
  });
  Object.defineProperty(node, "textContent", {
    get() {
      if (node.text) return node.text;
      return node.childNodes.map((child) => child.textContent || child.text || "").join("");
    },
    set(value) { node.text = String(value); },
  });
  node.focus = () => { node.focused = true; };
  node.querySelectorAll = (selector) => queryAll(node, selector);
  node.querySelector = (selector) => node.querySelectorAll(selector)[0] || null;
  for (const child of children) {
    if (typeof child === "string") {
      node.childNodes.push({ nodeType: 3, textContent: child, childNodes: [] });
      if (!props.text) node.text += child;
    } else {
      node.childNodes.push(child);
      child.parentElement = node;
    }
  }
  return node;
}

export function createDocument(body, { title = "", href = "https://chatgpt.com/" } = {}) {
  const doc = { title, body };
  doc.querySelectorAll = (selector) => queryAll(doc, selector);
  doc.querySelector = (selector) => doc.querySelectorAll(selector)[0] || null;
  globalThis.document = doc;
  globalThis.location = new URL(href);
  return doc;
}
