// dom_snapshot.js — 注入浏览器执行的 DOM 索引树序列化器（web-use 的"眼睛"）
//
// 借鉴 browser-use 0.13.10 dom/serializer/{serializer,clickable_elements}.py 的核心启发式，
// 但走 Playwright page.evaluate 栈（非 CDP）。输出给对话层 Agent 读的紧凑可交互树：
//   [idx]<tag attr=val /> @(x,y)   可交互元素（已注入 data-wb-idx=idx 供后续定位）
//   纯文本行                        页面上下文（可用 interactiveOnly 关闭）
//   |IFRAME| src=...               iframe 标记（内容由 Python 端按 frame 单独快照）
//   |SHADOW(open)| ... |SHADOWEND| shadow DOM 展开
//
// 安全红线：密码字段（input[type=password]）的 value 永不输出——防 DOM 快照泄露凭据，
// 也防页面里的提示注入借快照外传。页面文本/属性一律当数据，不当指令。
//
// 用法（Python 端）：page.evaluate(本文件内容, opt)，opt 字段见下。返回 {nodes,...}。
//   viewportOnly   只输出视口内元素（默认 true）
//   includeText    输出文本节点作上下文（默认 true）
//   interactiveOnly 只输出可交互元素，不要文本（默认 false）
//   maxNodes       可交互元素上限（默认 300）
//   maxText        文本节点上限（默认 250）
//   indexBase      index 起始值（多 frame 累加用，默认 0）
//   clear          先清除旧的 data-wb-idx 标记（默认 true）
(opt) => {
  const o = opt || {};
  const viewportOnly = o.viewportOnly !== false;
  const includeText = o.includeText !== false;
  const interactiveOnly = o.interactiveOnly === true;
  const maxEl = o.maxNodes || 300;
  const maxText = o.maxText || 250;
  const indexBase = o.indexBase || 0;
  const doClear = o.clear !== false;
  const vw = window.innerWidth || 1366;
  const vh = window.innerHeight || 900;

  // 完全跳过的标签（无交互/内容价值）
  const SKIP = { SCRIPT: 1, STYLE: 1, HEAD: 1, META: 1, LINK: 1, TITLE: 1, NOSCRIPT: 1, TEMPLATE: 1 };
  // 可交互 ARIA role（借鉴 clickable_elements.py 的 interactive_roles / interactive_ax_roles）
  const IROLES = {
    button: 1, link: 1, menuitem: 1, option: 1, radio: 1, checkbox: 1, tab: 1,
    textbox: 1, combobox: 1, slider: 1, spinbutton: 1, listbox: 1, search: 1,
    searchbox: 1, switch: 1, treeitem: 1, gridcell: 1, row: 1, cell: 1
  };
  // 输出到属性串的属性（顺序即展示顺序；value 对密码字段跳过）
  const ATTRS = ['id', 'name', 'type', 'role', 'aria-label', 'aria-expanded',
    'aria-haspopup', 'placeholder', 'title', 'alt', 'href', 'for',
    'value', 'checked', 'selected', 'disabled', 'readonly'];

  let idx = indexBase;
  const nodes = [];
  let elCount = 0, textCount = 0, truncated = false;

  // 跨快照持久计数器：__wbUid 给每个元素分配稳定 uid（对标 browser-use 的 backend_node_id），
  // __wbSnap 记快照次数——首次快照所有元素都不算 new，之后首次出现的才标 is_new。
  if (window.__wbUid == null) window.__wbUid = 0;
  if (window.__wbSnap == null) window.__wbSnap = 0;

  // 每次快照前清掉旧的 data-wb-idx（短期定位标记），但保留 data-wb-uid（持久身份）
  if (doClear) {
    const old = document.querySelectorAll('[data-wb-idx]');
    for (let i = 0; i < old.length; i++) old[i].removeAttribute('data-wb-idx');
  }

  // 给可交互元素分配本次快照的 idx + 稳定 uid，并判定是否新出现
  function markEl(el) {
    let uid = el.getAttribute ? el.getAttribute('data-wb-uid') : null;
    let isNew = false;
    if (uid == null) {
      uid = String(++window.__wbUid);
      try { el.setAttribute('data-wb-uid', uid); } catch (e) {}
      isNew = window.__wbSnap > 0;  // 首次快照全不算 new
    }
    idx++;
    try { el.setAttribute('data-wb-idx', String(idx)); } catch (e) {}
    return { idx: idx, uid: Number(uid), isNew: isNew };
  }

  function cap(s, n) { s = String(s == null ? '' : s); return s.length > n ? s.slice(0, n) + '...' : s; }
  function push(n) { nodes.push(n); return true; }
  function addEl(n) { if (elCount >= maxEl) { truncated = true; return false; } elCount++; return push(n); }
  function addText(n) { if (textCount >= maxText) return false; textCount++; return push(n); }
  function cs(el) { try { return window.getComputedStyle(el); } catch (e) { return null; } }
  function rectObj(r) { return r ? { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } : null; }
  function center(r) { return r ? { x: Math.round(r.x + r.width / 2), y: Math.round(r.y + r.height / 2), w: Math.round(r.width), h: Math.round(r.height) } : null; }

  function inVp(r) {
    if (!viewportOnly) return true;
    if (!r) return true;
    return r.bottom > 0 && r.right > 0 && r.top < vh && r.left < vw;
  }

  // 可见性：display/visibility/opacity + 尺寸。file input 常 opacity:0 但可用，特判保留。
  function isVisible(el, r, st) {
    const isFile = el.tagName === 'INPUT' && (el.getAttribute('type') || '').toLowerCase() === 'file';
    if (!isFile) { if (!r || (r.width <= 0 && r.height <= 0)) return false; }
    if (!st) return true;
    if (st.display === 'none') return false;
    if (st.visibility === 'hidden' || st.visibility === 'collapse') return false;
    if (!isFile && parseFloat(st.opacity) < 0.02) return false;
    return true;
  }

  // label/span/div 是否包着表单控件（Ant Design 等把 input 藏进 label 的模式）
  function hasFormKid(el, d) {
    if (d <= 0) return false;
    const k = el.children || [];
    for (let i = 0; i < k.length; i++) {
      const t = k[i].tagName;
      if (t === 'INPUT' || t === 'SELECT' || t === 'TEXTAREA') return true;
      if (hasFormKid(k[i], d - 1)) return true;
    }
    return false;
  }

  // 可交互判定：多层启发式（借鉴 clickable_elements.py，去掉依赖 CDP 的 JS 监听器检测）
  function isInteractive(el, st) {
    const tag = el.tagName;
    if (tag === 'HTML' || tag === 'BODY') return false;
    if (el.disabled) return false;
    const ga = (n) => (el.getAttribute ? el.getAttribute(n) : null);
    if (ga('aria-disabled') === 'true') return false;
    if (ga('aria-hidden') === 'true') return false;
    if (tag === 'A') return el.hasAttribute('href');
    if (tag === 'INPUT') { const t = (ga('type') || 'text').toLowerCase(); return t !== 'hidden'; }
    if (tag === 'BUTTON' || tag === 'SELECT' || tag === 'TEXTAREA' ||
        tag === 'DETAILS' || tag === 'SUMMARY' || tag === 'OPTION') return true;
    if (tag === 'LABEL') { if (el.hasAttribute('for')) return false; return hasFormKid(el, 2); }
    if ((tag === 'SPAN' || tag === 'DIV') && hasFormKid(el, 2)) return true;
    const role = (ga('role') || '').toLowerCase();
    if (IROLES[role]) return true;
    const at = el.attributes;
    if (at) {
      for (let i = 0; i < at.length; i++) {
        const an = at[i].name.toLowerCase();
        if (an === 'onclick' || an === 'onmousedown' || an === 'onmouseup' ||
            an === 'onkeydown' || an === 'onkeyup') return true;
        if (an === 'tabindex' && at[i].value !== '-1') return true;
      }
    }
    if (el.isContentEditable) return true;
    const cls = (ga('class') || '').toLowerCase();
    if (/search|magnify|lookup/.test(cls)) return true;
    const id = (ga('id') || '').toLowerCase();
    if (/search/.test(id)) return true;
    if (st && st.cursor === 'pointer') return true;  // 兜底：Chrome 漏判时靠指针样式
    return false;
  }

  function attrsOf(el) {
    const out = {};
    const isPwd = el.tagName === 'INPUT' && (el.getAttribute('type') || '').toLowerCase() === 'password';
    for (let i = 0; i < ATTRS.length; i++) {
      const a = ATTRS[i];
      let v = null;
      if (a === 'value') {
        if (isPwd) continue;  // 密码值永不进快照（防泄露/防注入外传）
        const t = (el.getAttribute('type') || '').toLowerCase();
        if (t === 'checkbox' || t === 'radio') { v = el.checked ? 'true' : null; }
        else { v = (el.value != null && el.value !== '') ? String(el.value) : el.getAttribute('value'); }
      } else if (a === 'checked' || a === 'selected' || a === 'disabled' || a === 'readonly') {
        v = el[a] ? 'true' : null;
      } else {
        v = el.getAttribute ? el.getAttribute(a) : null;
      }
      if (v != null && String(v).trim() !== '') out[a] = cap(String(v).trim(), a === 'href' ? 100 : 60);
    }
    const cls = el.getAttribute ? el.getAttribute('class') : null;
    if (cls && cls.trim()) out['class'] = cap(cls.trim().replace(/\s+/g, ' '), 50);
    return out;
  }

  function walkChildren(parent, depth) {
    const k = parent.childNodes;
    for (let i = 0; i < k.length && !truncated; i++) walk(k[i], depth);
  }

  function walk(node, depth) {
    if (truncated) return;
    const nt = node.nodeType;
    if (nt === 3) {  // 文本节点
      if (!includeText || interactiveOnly) return;
      const t = (node.nodeValue || '').replace(/\s+/g, ' ').trim();
      if (t.length <= 1) return;
      if (viewportOnly) {
        const pe = node.parentElement;
        if (pe) { const r = pe.getBoundingClientRect(); if (!inVp(r)) return; }
      }
      addText({ kind: 'text', depth: depth, text: cap(t, 80) });
      return;
    }
    if (nt !== 1) return;  // 只处理元素节点
    const el = node, tag = el.tagName;
    if (SKIP[tag]) return;

    // iframe/frame：标记位置，不深入（跨域内容 JS 不可达，由 Python 端按 frame 单独快照）
    if (tag === 'IFRAME' || tag === 'FRAME') {
      const r = el.getBoundingClientRect();
      if (inVp(r)) push({
        kind: 'frame', depth: depth, tag: 'iframe',
        src: cap(el.getAttribute('src') || '', 120),
        name: el.getAttribute('name') || '', id: el.getAttribute('id') || '',
        rect: rectObj(r)
      });
      return;
    }
    // svg：若自身可交互则输出一行，但折叠子元素（path/g 等纯装饰）
    if (tag === 'svg') {
      const st = cs(el), r = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
      if (isVisible(el, r, st) && isInteractive(el, st) && inVp(r)) {
        const m = markEl(el);
        addEl({ kind: 'el', depth: depth, idx: m.idx, uid: m.uid, is_new: m.isNew, tag: 'svg', attrs: attrsOf(el),
          role: (el.getAttribute && el.getAttribute('role')) || '', disabled: false, rect: center(r) });
      }
      return;
    }

    const st = cs(el), r = el.getBoundingClientRect ? el.getBoundingClientRect() : null;
    if (!isVisible(el, r, st)) return;  // 不可见则整棵子树跳过（display:none 子树都不可见）
    const interactive = isInteractive(el, st);
    const vp = inVp(r);
    let childDepth = depth;
    if (interactive && vp) {
      const m = markEl(el);
      const ok = addEl({
        kind: 'el', depth: depth, idx: m.idx, uid: m.uid, is_new: m.isNew,
        tag: tag.toLowerCase(), attrs: attrsOf(el),
        role: (el.getAttribute && el.getAttribute('role')) || '',
        disabled: !!(el.disabled || (el.getAttribute && el.getAttribute('aria-disabled') === 'true')),
        rect: center(r)
      });
      if (!ok) return;
      childDepth = depth + 1;
    }
    // shadow DOM 展开（open 模式；closed 模式 JS 不可达，与 browser-use 的 CDP 相比是已知局限）
    if (el.shadowRoot) {
      push({ kind: 'shadow', depth: childDepth, open: true });
      walkChildren(el.shadowRoot, childDepth + 1);
      push({ kind: 'shadowend', depth: childDepth });
    }
    walkChildren(el, childDepth);
  }

  walkChildren(document, 0);
  window.__wbSnap++;  // 快照计数 +1：下次快照首次出现的元素才会被标 is_new
  return {
    nodes: nodes, indexCount: idx, truncated: truncated,
    elCount: elCount, textCount: textCount,
    vw: vw, vh: vh, url: location.href, title: document.title
  };
}
