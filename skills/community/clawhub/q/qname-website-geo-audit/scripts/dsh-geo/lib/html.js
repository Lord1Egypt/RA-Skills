/**
 * Tolerant, dependency-free HTML extraction for GEO audits.
 *
 * The audit never *renders* a page: it looks at exactly what a crawler that
 * does not run JavaScript receives. A full HTML5 tree builder is unnecessary
 * for that job, but the extractor still needs to be predictable, so this
 * module implements a small tokenizer (with raw-text elements, void elements,
 * and implicit paragraph/list closure) and derives a flat fact sheet from it.
 *
 * Everything here is pure: same input -> same output, no clock, no network.
 */

const VOID_ELEMENTS = new Set([
  'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta',
  'param', 'source', 'track', 'wbr',
]);

const RAW_TEXT_ELEMENTS = new Set(['script', 'style', 'title', 'textarea']);

/** Elements that start a new visual line; used to avoid gluing words together. */
const BLOCK_ELEMENTS = new Set([
  'address', 'article', 'aside', 'blockquote', 'br', 'dd', 'div', 'dl', 'dt',
  'fieldset', 'figcaption', 'figure', 'footer', 'form', 'h1', 'h2', 'h3', 'h4',
  'h5', 'h6', 'header', 'hr', 'li', 'main', 'nav', 'ol', 'p', 'pre', 'section',
  'table', 'tbody', 'td', 'tfoot', 'th', 'thead', 'tr', 'ul',
]);

/** Block-level start tags that close an open <p>, per the HTML parser rules. */
const CLOSES_PARAGRAPH = new Set([
  'address', 'article', 'aside', 'blockquote', 'div', 'dl', 'fieldset',
  'figcaption', 'figure', 'footer', 'form', 'h1', 'h2', 'h3', 'h4', 'h5',
  'h6', 'header', 'hr', 'main', 'nav', 'ol', 'p', 'pre', 'section', 'table',
  'ul',
]);

const IMPLICIT_CLOSE = {
  li: new Set(['li']),
  dt: new Set(['dt', 'dd']),
  dd: new Set(['dt', 'dd']),
  option: new Set(['option']),
  tr: new Set(['tr']),
  th: new Set(['th', 'td']),
  td: new Set(['th', 'td', 'tr']),
};

const HEADING_LEVEL = { h1: 1, h2: 2, h3: 3, h4: 4, h5: 5, h6: 6 };

const SKIP_FOR_TEXT = new Set(['script', 'style', 'template']);

const MAX_ELEMENT_DEPTH = 256;
const OPEN_TAG = /<([a-zA-Z][\w:-]*)/y;
const CLOSE_TAG = /<\/([a-zA-Z][\w:-]*)\s*>/y;
const ATTRIBUTE = /([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?/g;
const NAMED_ENTITIES = {
  amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ',
  copy: '\u00a9', reg: '\u00ae', hellip: '\u2026', mdash: '\u2014',
  ndash: '\u2013', laquo: '\u00ab', raquo: '\u00bb', middot: '\u00b7',
};

const QUESTION_START = /^(?:how|what|why|when|where|who|which|can|should|do|does|is|are|will)\b|^(?:如何|为何|为什么|怎么|怎样|什么|哪些|哪个|是否|能否)/i;
const AUTHORITY_HOSTS = [
  'w3.org', 'whatwg.org', 'schema.org', 'wikipedia.org', 'mozilla.org',
  'developer.mozilla.org', 'developers.google.com', 'web.dev', 'nist.gov',
  'ietf.org', 'rfc-editor.org', 'arxiv.org', 'nature.com', 'science.org',
];

function decodeEntities(value) {
  if (!value || value.indexOf('&') === -1) return value ?? '';
  return value.replace(/&(#x?[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]*);/g, (match, body) => {
    if (body[0] === '#') {
      const code = body[1] === 'x' || body[1] === 'X'
        ? Number.parseInt(body.slice(2), 16)
        : Number.parseInt(body.slice(1), 10);
      if (!Number.isFinite(code) || code <= 0 || code > 0x10ffff) return match;
      try {
        return String.fromCodePoint(code);
      } catch {
        return match;
      }
    }
    const named = NAMED_ENTITIES[body.toLowerCase()];
    return named === undefined ? match : named;
  });
}

export function collapseWhitespace(value) {
  return String(value ?? '').replace(/[\s\u00a0\u3000]+/g, ' ').trim();
}

function parseAttributes(source) {
  const attrs = {};
  ATTRIBUTE.lastIndex = 0;
  let match = ATTRIBUTE.exec(source);
  while (match) {
    const name = match[1].toLowerCase();
    const value = match[2] ?? match[3] ?? match[4] ?? '';
    if (!(name in attrs)) attrs[name] = decodeEntities(value).trim();
    match = ATTRIBUTE.exec(source);
  }
  return attrs;
}

function createNode(tag, attrs, text) {
  return {
    tag,
    attrs: attrs ?? {},
    text: text,
    children: [],
    parent: null,
  };
}

/**
 * Parse an HTML string into a tolerant tree.
 * @param {string} source
 * @returns {{tag: string, attrs: object, children: object[], parent: null}}
 */
export function parseHtml(source) {
  const html = String(source ?? '');
  const root = createNode('#document', {});
  const stack = [root];
  let index = 0;

  const current = () => stack[stack.length - 1];

  const append = (node) => {
    node.parent = current();
    current().children.push(node);
  };

  const appendText = (text) => {
    if (!text) return;
    append(createNode('#text', {}, text));
  };

  const popOpenParagraph = () => {
    if (current().tag === 'p') stack.pop();
  };

  const closeForStartTag = (tag) => {
    if (tag === 'p' || CLOSES_PARAGRAPH.has(tag)) popOpenParagraph();
    const closes = IMPLICIT_CLOSE[tag];
    if (closes && closes.has(current().tag)) stack.pop();
  };

  while (index < html.length) {
    const nextLt = html.indexOf('<', index);
    if (nextLt === -1) {
      appendText(html.slice(index));
      break;
    }
    if (nextLt > index) appendText(html.slice(index, nextLt));
    index = nextLt;

    if (html.startsWith('<!--', index)) {
      const end = html.indexOf('-->', index + 4);
      index = end === -1 ? html.length : end + 3;
      continue;
    }
    if (html.startsWith('<!', index) || html.startsWith('<?', index)) {
      const end = html.indexOf('>', index);
      index = end === -1 ? html.length : end + 1;
      continue;
    }

    CLOSE_TAG.lastIndex = index;
    const closeMatch = CLOSE_TAG.exec(html);
    if (closeMatch) {
      const tag = closeMatch[1].toLowerCase();
      for (let depth = stack.length - 1; depth > 0; depth -= 1) {
        if (stack[depth].tag === tag) {
          stack.length = depth;
          break;
        }
      }
      index += closeMatch[0].length;
      continue;
    }

    OPEN_TAG.lastIndex = index;
    const openMatch = OPEN_TAG.exec(html);
    if (!openMatch) {
      appendText('<');
      index += 1;
      continue;
    }

    const tag = openMatch[1].toLowerCase();
    let cursor = OPEN_TAG.lastIndex;
    let quote = null;
    while (cursor < html.length) {
      const char = html[cursor];
      if (quote) {
        if (char === quote) quote = null;
      } else if (char === '"' || char === "'") {
        quote = char;
      } else if (char === '>') {
        break;
      }
      cursor += 1;
    }
    if (cursor >= html.length) {
      // Unterminated tag: treat the remainder as text.
      appendText(html.slice(index));
      break;
    }

    const inner = html.slice(OPEN_TAG.lastIndex, cursor);
    const attrs = parseAttributes(inner);
    const selfClosing = /\/\s*$/.test(inner);
    index = cursor + 1;

    closeForStartTag(tag);
    const node = createNode(tag, attrs);
    append(node);

    if (RAW_TEXT_ELEMENTS.has(tag) && !selfClosing) {
      // Case-insensitive search without copying the document per raw element:
      // a page full of <style> tags must stay linear, not quadratic.
      const closing = new RegExp(`</${tag}(?=[\\s/>])`, 'ig');
      closing.lastIndex = index;
      const match = closing.exec(html);
      const closeAt = match ? match.index : -1;
      const rawEnd = closeAt === -1 ? html.length : closeAt;
      if (rawEnd > index) node.children.push(createNode('#text', {}, html.slice(index, rawEnd)));
      if (closeAt === -1) {
        index = html.length;
      } else {
        const after = html.indexOf('>', closeAt);
        index = after === -1 ? html.length : after + 1;
      }
      continue;
    }

    if (!VOID_ELEMENTS.has(tag) && !selfClosing && stack.length - 1 < MAX_ELEMENT_DEPTH) {
      stack.push(node);
    }
  }

  return root;
}

function walk(node, visit) {
  visit(node);
  for (const child of node.children) walk(child, visit);
}

function findFirst(node, predicate) {
  if (predicate(node)) return node;
  for (const child of node.children) {
    const found = findFirst(child, predicate);
    if (found) return found;
  }
  return null;
}

function collectText(node, out) {
  if (node.tag === '#text') {
    out.push(node.text);
    return;
  }
  if (SKIP_FOR_TEXT.has(node.tag)) return;
  const block = BLOCK_ELEMENTS.has(node.tag);
  if (block) out.push(' ');
  for (const child of node.children) collectText(child, out);
  if (block) out.push(' ');
}

function textOf(node) {
  if (!node) return '';
  const out = [];
  collectText(node, out);
  return collapseWhitespace(decodeEntities(out.join('')));
}

function attribute(node, name) {
  return node.attrs?.[name] ?? null;
}

function hasAncestor(node, tag) {
  let cursor = node.parent;
  while (cursor) {
    if (cursor.tag === tag) return true;
    cursor = cursor.parent;
  }
  return false;
}

function tokens(value) {
  return (value ?? '').toLowerCase().split(/\s+/).filter(Boolean);
}

function resolveUrl(href, base) {
  try {
    const url = new URL(href, base);
    url.hash = '';
    return url.href;
  } catch {
    return null;
  }
}

function isWebUrl(value) {
  return typeof value === 'string' && /^https?:\/\//i.test(value);
}

function flattenJsonLd(value, out = []) {
  if (!value || typeof value !== 'object') return out;
  if (Array.isArray(value)) {
    for (const entry of value) flattenJsonLd(entry, out);
    return out;
  }
  out.push(value);
  if (Array.isArray(value['@graph'])) flattenJsonLd(value['@graph'], out);
  // Entity-bearing properties are declarations too: an author or publisher
  // written inline is the same claim as one declared at the top level, and the
  // entity rules must see it to notice a split or a type collision.
  for (const key of [
    'mainEntity', 'itemListElement', 'hasPart',
    'author', 'publisher', 'founder', 'creator', 'contributor', 'maintainer',
    'parentOrganization', 'subOrganization', 'member', 'employee', 'worksFor', 'alumniOf',
  ]) {
    if (value[key]) flattenJsonLd(value[key], out);
  }
  return out;
}

function jsonLdTypes(value) {
  const type = value?.['@type'];
  if (typeof type === 'string') return [type];
  if (Array.isArray(type)) return type.filter((entry) => typeof entry === 'string');
  return [];
}

function collectJsonLd(nodes) {
  const blocks = [];
  for (const node of nodes) {
    if (node.tag !== 'script') continue;
    const type = (attribute(node, 'type') ?? '').toLowerCase();
    if (!type.includes('ld+json')) continue;
    const raw = node.children.map((child) => child.text ?? '').join('');
    const block = { ok: false, raw: raw.trim(), types: [], entities: [], error: null };
    try {
      const parsed = JSON.parse(raw);
      const entities = flattenJsonLd(parsed);
      block.ok = true;
      block.entities = entities;
      block.types = [...new Set(entities.flatMap(jsonLdTypes))];
      const context = Array.isArray(parsed) ? parsed[0]?.['@context'] : parsed?.['@context'];
      block.context = typeof context === 'string' ? context : null;
    } catch (error) {
      block.error = collapseWhitespace(error?.message ?? String(error)).slice(0, 160);
    }
    blocks.push(block);
  }
  return blocks;
}

function countWords(text) {
  const cjk = (String(text).match(/[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]/g) ?? []).length;
  const latin = String(text).replace(/[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]/g, ' ').split(/\s+/).filter(Boolean).length;
  return cjk + latin;
}

function countNumericFacts(text) {
  const pattern = /(?<![\w.])\d+(?:[.,]\d+)?\s?(?:%|％|percent|倍|万|亿|千|个|次|分钟|秒|小时|天|周|个月|年|ms|毫秒|s|sec|seconds|min|minutes|hours|days|weeks|months|years|users|customers|stars?|points?|x)(?![\w])/gi;
  return (text.match(pattern) ?? []).length;
}

/**
 * Extract the fact sheet the scoring rubric runs on.
 *
 * @param {string} html Raw response body.
 * @param {string} pageUrl Absolute URL the body was served from.
 * @returns {object} Flat, JSON-serialisable facts.
 */
export function analyzeHtml(html, pageUrl) {
  const doc = parseHtml(html);
  const nodes = [];
  walk(doc, (node) => {
    if (node.tag !== '#text' && node.tag !== '#document') nodes.push(node);
  });

  const head = findFirst(doc, (node) => node.tag === 'head');
  const body = findFirst(doc, (node) => node.tag === 'body');
  const page = new URL(pageUrl);
  const origin = page.origin;

  // <base href> changes how every relative URL on the page resolves.
  const baseNode = nodes.find((node) => node.tag === 'base' && attribute(node, 'href'));
  let baseUrl = pageUrl;
  if (baseNode) {
    try {
      baseUrl = new URL(attribute(baseNode, 'href'), pageUrl).href;
    } catch {
      baseUrl = pageUrl;
    }
  }

  const metas = nodes.filter((node) => node.tag === 'meta');
  const meta = {};
  for (const node of metas) {
    const key = (attribute(node, 'name') ?? attribute(node, 'property') ?? attribute(node, 'http-equiv') ?? '').toLowerCase();
    const content = attribute(node, 'content');
    if (!key || content === null) continue;
    const value = collapseWhitespace(content);
    // Robots directives are additive: a page may ship several tags, and Google
    // applies the most restrictive combination. Keeping only the first one
    // would let `<meta robots="index">` mask a later `<meta robots="nosnippet">`.
    if (key === 'robots' || key === 'googlebot' || key === 'bingbot') {
      meta[key] = meta[key] ? `${meta[key]}, ${value}` : value;
      continue;
    }
    if (!(key in meta)) meta[key] = value;
  }

  const links = [];
  for (const node of nodes) {
    if (node.tag !== 'a') continue;
    const href = attribute(node, 'href');
    if (!href) continue;
    const resolved = resolveUrl(href, baseUrl);
    const anchorText = textOf(node);
    links.push({
      href: (resolved ?? href).slice(0, 2048),
      text: anchorText.slice(0, 200),
      rel: tokens(attribute(node, 'rel')),
      internal: resolved ? new URL(resolved).origin === origin : false,
      external: resolved ? new URL(resolved).origin !== origin : false,
      hashOnly: href.startsWith('#'),
    });
  }

  const images = [];
  for (const node of nodes) {
    if (node.tag !== 'img') continue;
    const src = attribute(node, 'src');
    if (!src && !attribute(node, 'srcset')) continue;
    const alt = attribute(node, 'alt');
    const width = Number(attribute(node, 'width'));
    const height = Number(attribute(node, 'height'));
    images.push({
      src: (resolveUrl(src ?? '', baseUrl) ?? src ?? '').slice(0, 2048),
      alt,
      hasAlt: typeof alt === 'string',
      decorative: attribute(node, 'role') === 'presentation' || alt === '',
      lazy: (attribute(node, 'loading') ?? '').toLowerCase() === 'lazy',
      hasDimensions: Number.isFinite(width) && width > 0 && Number.isFinite(height) && height > 0,
      responsive: Boolean(attribute(node, 'srcset')),
    });
  }

  const headings = [];
  let lastHeading = null;
  const paragraphs = [];
  const snippetCandidates = [];
  const headingIds = [];
  // Sections group a heading with the prose that follows it. They are what the
  // llms.txt and FAQ generators read: both must be able to quote the page, never
  // invent content it does not contain.
  const sections = [];
  let currentSection = null;
  let pendingHeading = null;
  for (const node of nodes) {
    const level = HEADING_LEVEL[node.tag];
    if (level) {
      // Fallback copy inside <noscript> is not page structure.
      if (hasAncestor(node, 'noscript')) continue;
      const headingText = textOf(node);
      const id = attribute(node, 'id');
      headings.push({ level, text: headingText.slice(0, 300), id });
      if (id) headingIds.push(id);
      lastHeading = level;
      pendingHeading = headingText;
      currentSection = { level, heading: headingText.slice(0, 300), id, paragraphs: [] };
      sections.push(currentSection);
      continue;
    }
    if (node.tag === 'p') {
      if (hasAncestor(node, 'noscript')) continue;
      const text = textOf(node);
      if (!text) continue;
      const words = countWords(text);
      paragraphs.push({ text: text.slice(0, 1000), words, afterHeading: lastHeading });
      if (currentSection) currentSection.paragraphs.push(text.slice(0, 1000));
      if (pendingHeading !== null && words >= 30 && words <= 140) {
        snippetCandidates.push({ heading: pendingHeading.slice(0, 200), words });
      }
      pendingHeading = null;
    }
    // A list or table directly under a heading carries answers too.
    if (currentSection && (node.tag === 'ul' || node.tag === 'ol' || node.tag === 'dl' || node.tag === 'table')) {
      const blockText = textOf(node);
      if (blockText) currentSection.paragraphs.push(blockText.slice(0, 1000));
    }
  }

  const bodyText = textOf(body ?? doc);

  // Picking the first <article>/<main> is wrong on real pages: a card or a
  // decorative wrapper often comes first, which makes a content-rich page look
  // like a JavaScript shell. Take the largest candidate instead, and fall back
  // to the body when no semantic container actually holds the content.
  const containers = [];
  walk(doc, (node) => {
    if (node.tag === 'article' || node.tag === 'main') containers.push(node);
  });
  let contentRoot = null;
  let contentText = '';
  for (const candidate of containers) {
    const text = textOf(candidate);
    if (text.length > contentText.length) {
      contentText = text;
      contentRoot = candidate;
    }
  }
  if (contentText.length < bodyText.length * 0.5) {
    contentRoot = body ?? doc;
    contentText = bodyText;
  }
  const noscriptText = nodes
    .filter((node) => node.tag === 'noscript')
    .map((node) => textOf(node))
    .join(' ')
    .trim();

  const jsonLd = collectJsonLd(nodes);
  const jsonLdEntities = jsonLd.flatMap((block) => block.entities);

  const htmlLang = collapseWhitespace(attribute(findFirst(doc, (node) => node.tag === 'html') ?? {}, 'lang') ?? '');
  const titleNode = findFirst(doc, (node) => node.tag === 'title');
  const title = textOf(titleNode);

  const canonicalNode = nodes.find((node) => node.tag === 'link' && tokens(attribute(node, 'rel')).includes('canonical'));
  const canonicalRaw = canonicalNode ? attribute(canonicalNode, 'href') : null;
  const canonical = canonicalRaw ? resolveUrl(canonicalRaw, baseUrl) : null;

  const alternateLinks = [];
  const relMe = [];
  for (const node of nodes) {
    if (node.tag !== 'link') continue;
    const rel = tokens(attribute(node, 'rel'));
    const href = attribute(node, 'href');
    if (href && (rel.includes('alternate') || rel.includes('me') || rel.includes('sitemap'))) {
      alternateLinks.push({
        rel,
        type: (attribute(node, 'type') ?? '').toLowerCase(),
        hreflang: attribute(node, 'hreflang'),
        href: (resolveUrl(href, baseUrl) ?? href).slice(0, 2048),
      });
    }
    if (rel.includes('me') && href) relMe.push((resolveUrl(href, baseUrl) ?? href).slice(0, 2048));
  }

  const hreflangs = alternateLinks
    .filter((link) => link.rel.includes('alternate') && Boolean(link.hreflang))
    .map((link) => link.hreflang);

  const webmcpForms = nodes
    .filter((node) => node.tag === 'form')
    .map((node) => ({
      toolname: attribute(node, 'toolname'),
      tooldescription: attribute(node, 'tooldescription'),
    }));

  const times = [];
  for (const node of nodes) {
    if (node.tag !== 'time') continue;
    const datetime = attribute(node, 'datetime');
    if (datetime) times.push({ datetime, text: textOf(node).slice(0, 80) });
  }

  const bylineNodes = nodes.filter((node) => {
    const marker = `${attribute(node, 'class') ?? ''} ${attribute(node, 'id') ?? ''} ${attribute(node, 'rel') ?? ''}`.toLowerCase();
    return /author|byline|writer|作者/.test(marker);
  });
  const bylines = bylineNodes.map((node) => textOf(node)).filter((text) => text.length > 0 && text.length <= 160);

  const orgEntities = jsonLdEntities.filter((entity) => {
    const types = jsonLdTypes(entity).map((type) => type.toLowerCase());
    return types.some((type) => ['organization', 'corporation', 'localbusiness', 'ngo', 'person', 'onlinebusiness'].includes(type));
  });
  const articleEntities = jsonLdEntities.filter((entity) => {
    const types = jsonLdTypes(entity).map((type) => type.toLowerCase());
    return types.some((type) => ['article', 'newsarticle', 'blogposting', 'techarticle', 'scholarlyarticle', 'report'].includes(type));
  });
  const faqEntities = jsonLdEntities.filter((entity) => {
    const types = jsonLdTypes(entity).map((type) => type.toLowerCase());
    return types.some((type) => ['faqpage', 'qapage', 'howto'].includes(type));
  });

  const sameAs = [];
  const dateValues = [];
  const authorNames = [];
  for (const entity of jsonLdEntities) {
    if (Array.isArray(entity.sameAs)) {
      for (const value of entity.sameAs) if (typeof value === 'string') sameAs.push(value);
    }
    for (const key of ['datePublished', 'dateModified', 'dateCreated']) {
      if (typeof entity[key] === 'string') dateValues.push({ key, value: entity[key] });
    }
    const author = entity.author;
    const authorList = Array.isArray(author) ? author : author ? [author] : [];
    for (const person of authorList) {
      if (typeof person === 'string') authorNames.push(person);
      else if (person && typeof person.name === 'string') authorNames.push(person.name);
    }
  }
  for (const key of ['article:published_time', 'article:modified_time', 'date', 'pubdate']) {
    if (meta[key]) dateValues.push({ key, value: meta[key] });
  }
  for (const time of times) dateValues.push({ key: 'time', value: time.datetime });

  const outboundAuthoritative = links.filter((link) => {
    if (!link.external || !isWebUrl(link.href)) return false;
    const host = new URL(link.href).hostname.toLowerCase();
    return AUTHORITY_HOSTS.some((authority) => host === authority || host.endsWith(`.${authority}`)) || host.endsWith('.gov') || host.endsWith('.edu');
  });

  const questionHeadings = headings.filter((heading) => QUESTION_START.test(heading.text) || /[?？]$/.test(heading.text));

  const scriptTexts = nodes.filter((node) => node.tag === 'script').map((node) => node.children.map((child) => child.text ?? '').join(''));
  const scriptBytes = scriptTexts.reduce((sum, text) => sum + text.length, 0);
  const externalScripts = nodes.filter((node) => node.tag === 'script' && attribute(node, 'src'));

  const counts = {
    tables: nodes.filter((node) => node.tag === 'table').length,
    lists: nodes.filter((node) => node.tag === 'ul' || node.tag === 'ol').length,
    blockquotes: nodes.filter((node) => node.tag === 'blockquote').length,
    definitionLists: nodes.filter((node) => node.tag === 'dl').length,
    figures: nodes.filter((node) => node.tag === 'figure').length,
  };

  const hasFaqCopy = /(常见问题|frequently asked questions|FAQ)/i.test(bodyText);
  const hasTldr = /(tl;?dr|key takeaways|快速摘要|要点速览|摘要)/i.test(bodyText);
  const hasSummaryBlock = nodes.some((node) => {
    if (node.tag === '#text') return false;
    const marker = `${attribute(node, 'class') ?? ''} ${attribute(node, 'id') ?? ''}`;
    return /(?:summary|tldr|takeaway|abstract|lede|摘要|要点|概览)/i.test(marker) && textOf(node).length >= 80;
  });
  const contactLinks = links.filter((link) => /^(?:mailto:|tel:)/i.test(link.href));

  const hasSection = (tag) => nodes.some((node) => node.tag === tag);
  const nosnippetElements = nodes.filter((node) => node.attrs && 'data-nosnippet' in node.attrs && !hasAncestor(node, 'head'));
  const nosnippetTextLength = nosnippetElements.reduce((sum, node) => sum + textOf(node).length, 0);

  return {
    url: pageUrl,
    origin,
    path: page.pathname,
    title,
    titleLength: [...title].length,
    meta,
    description: meta.description ?? '',
    lang: htmlLang,
    canonical,
    canonicalRaw,
    robotsMeta: (meta.robots ?? '').toLowerCase(),
    googlebotMeta: (meta.googlebot ?? '').toLowerCase(),
    metaViewport: meta.viewport ?? null,
    charset: (nodes.find((node) => node.tag === 'meta' && attribute(node, 'charset'))?.attrs.charset ?? null),
    headings,
    headingIds,
    h1Count: headings.filter((heading) => heading.level === 1).length,
    paragraphs,
    snippetCandidates,
    links,
    internalLinks: links.filter((link) => link.internal && !link.hashOnly),
    externalLinks: links.filter((link) => link.external),
    outboundAuthoritative,
    images,
    text: bodyText,
    contentText,
    textLength: bodyText.length,
    contentLength: contentText.length,
    noscriptText,
    hasMain: hasSection('main'),
    hasArticle: hasSection('article'),
    hasNav: hasSection('nav'),
    hasFooter: hasSection('footer'),
    counts,
    hasFaqCopy,
    hasTldr,
    hasSummaryBlock,
    contactLinks,
    jsonLd,
    jsonLdTypes: [...new Set(jsonLd.flatMap((block) => block.types))].sort(),
    jsonLdValid: jsonLd.length > 0 && jsonLd.every((block) => block.ok),
    orgEntities,
    jsonLdEntities,
    webmcpForms,
    articleEntities,
    faqEntities,
    sameAs: [...new Set(sameAs)],
    dateValues,
    authorNames: [...new Set(authorNames)],
    metasAuthor: meta.author ?? null,
    bylines: [...new Set(bylines)],
    alternateLinks,
    hreflangs: [...new Set(hreflangs)],
    relMe: [...new Set(relMe)],
    times,
    scriptBytes,
    externalScriptCount: externalScripts.length,
    scriptCount: scriptTexts.length,
    numericFacts: countNumericFacts(contentText),
    // Count only content elements: Google ignores data-nosnippet in <head>, and
    // whole-page opt-outs need to be told apart from a single protected span.
    dataNosnippetCount: nosnippetElements.length,
    dataNosnippetCoverage: bodyText.length > 0
      ? Math.round((nosnippetTextLength / bodyText.length) * 100) / 100
      : 0,
    bingbotMeta: (meta.bingbot ?? '').toLowerCase(),
    questionHeadings,
    sections: sections.filter((section) => section.heading.length > 0),
    snippetBlockCount: snippetCandidates.length,
    // A shell has scripts but no readable structure at all. This is a
    // diagnostic; rules score the actual text length and heading structure.
    jsShell: bodyText.length < 600
      && headings.length === 0
      && paragraphs.length === 0
      && (scriptTexts.length > 0 || externalScripts.length > 0),
  };
}

export { textOf, walk, findFirst, decodeEntities, flattenJsonLd, jsonLdTypes, countWords };