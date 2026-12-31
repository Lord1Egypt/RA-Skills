/**
 * Content generators: llms.txt and FAQPage JSON-LD.
 *
 * Both generate from what the audited pages actually contain. Nothing here
 * invents a section, a question, or an answer: a generator that produced text
 * the site does not have would be a way to misrepresent a site to a model, and
 * the audit's whole premise is that evidence must be traceable.
 *
 * Honest scoping, stated in the output itself:
 *  - Google Search does not use llms.txt. It is useful for other agents and
 *    tools; it is not a Google ranking mechanism.
 *  - Google restricted FAQ rich results to authoritative government and health
 *    sites in August 2023, so FAQPage markup no longer earns rich results for
 *    most sites. It is still valid, machine-readable structure; it is not a
 *    rich-result opportunity.
 */

const QUESTION_START = /^(?:how|what|why|when|where|who|which|can|should|do|does|is|are|will)\b|^(?:如何|为何|为什么|怎么|怎样|什么|哪些|哪个|是否|能否)/i;

const LLMS_NOTE = 'Note: Google Search does not use this file. It is published for other AI agents and tools that choose to read it.';
const FAQ_NOTE = 'Note: Google restricted FAQ rich results to authoritative government and health sites in August 2023, so this markup does not earn rich results for most sites. It remains valid, machine-readable structure.';

function trimSlash(value) {
  const url = new URL(value);
  url.hash = '';
  let path = url.pathname;
  if (path.length > 1 && path.endsWith('/')) path = path.slice(0, -1);
  return `${url.origin}${path}${url.search}`;
}

function siteName(scan) {
  try {
    const host = new URL(scan.startUrl).hostname.replace(/^\.?www\./, '');
    return host;
  } catch {
    return 'site';
  }
}

function pageTitle(page) {
  const title = page.facts?.title ?? '';
  return title.length > 0 ? title : page.path;
}

function isQuestion(heading) {
  return QUESTION_START.test(heading) || /[?？]\s*$/.test(heading);
}

function firstAnswer(section, maxLength = 320) {
  const text = (section.paragraphs ?? []).join(' ').trim();
  if (text.length === 0) return '';
  return text.length > maxLength ? `${text.slice(0, maxLength)}…` : text;
}

/**
 * Build an llms.txt from the audited pages.
 *
 * @param {object} scan - Scan artifact.
 * @param {{maxLinks?: number}} [options]
 * @returns {{content: string, sections: number, links: number, sourcePages: number}}
 */
export function generateLlmsTxt(scan, options = {}) {
  const maxLinks = options.maxLinks ?? 60;
  const pages = (scan.pages ?? []).filter((page) => page.facts && page.status === 200);
  const lines = [];
  const name = siteName(scan);

  lines.push(`# ${name}`);
  lines.push('');
  const primary = pages.find((page) => page.depth === 0) ?? pages[0];
  const description = primary?.facts?.description ?? '';
  if (description) {
    lines.push(`> ${description}`);
  } else {
    // Never invent a summary; state the absence instead.
    lines.push(`> ${name} — generated index. No meta description was found on the entry page, so no summary is provided.`);
  }
  lines.push('');
  lines.push(LLMS_NOTE);
  lines.push('');

  // Core pages: the entry page plus every crawled page that carries real content.
  const withContent = pages.filter((page) => (page.facts.contentLength ?? page.facts.textLength) >= 200);
  const core = (withContent.length > 0 ? withContent : pages).slice(0, maxLinks);

  lines.push('## Pages');
  lines.push('');
  for (const page of core) {
    lines.push(`- [${pageTitle(page)}](${trimSlash(page.url)})`);
  }
  if (pages.length > core.length) {
    lines.push(`- … ${pages.length - core.length} more page(s) were crawled but not listed`);
  }
  lines.push('');

  // Section-level index from the entry page: real headings only.
  if (primary && (primary.facts.sections ?? []).length > 0) {
    const headings = primary.facts.sections.filter((section) => section.level >= 2 && section.heading.length > 0);
    if (headings.length > 0) {
      lines.push('## Sections');
      lines.push('');
      for (const section of headings.slice(0, maxLinks)) {
        const anchor = section.id ? `${trimSlash(primary.url)}#${section.id}` : trimSlash(primary.url);
        const answer = firstAnswer(section, 160);
        lines.push(`- [${section.heading}](${anchor})${answer ? ` — ${answer}` : ''}`);
      }
      lines.push('');
    }
  }

  const sitemap = scan.sitemap?.valid ? scan.sitemap.url : null;
  lines.push('## Machine-readable resources');
  lines.push('');
  if (sitemap) lines.push(`- [sitemap](${trimSlash(sitemap)})`);
  lines.push(`- [robots.txt](${trimSlash(new URL('/robots.txt', scan.origin).href)})`);
  lines.push('');

  const content = `${lines.join('\n').trimEnd()}\n`;
  return {
    content,
    sections: (content.match(/^## /gm) ?? []).length,
    links: (content.match(/^- \[/gm) ?? []).length,
    sourcePages: core.length,
  };
}

/**
 * Build FAQPage JSON-LD from question-shaped headings that have a real answer.
 *
 * Only headings that already exist on a crawled page are used, and each answer
 * is that section's own prose. A site with no question headings yields no
 * document at all rather than a fabricated FAQ.
 *
 * @param {object} scan - Scan artifact.
 * @param {{maxItems?: number}} [options]
 * @returns {{json: object|null, items: Array<{question: string, answer: string, url: string}>, skipped: string|null}}
 */
export function generateFaqJsonLd(scan, options = {}) {
  const maxItems = options.maxItems ?? 20;
  const pages = (scan.pages ?? []).filter((page) => page.facts && page.status === 200);
  const items = [];

  for (const page of pages) {
    for (const section of page.facts.sections ?? []) {
      if (items.length >= maxItems) break;
      if (!isQuestion(section.heading)) continue;
      const answer = firstAnswer(section, 600);
      // A question with no prose is not an FAQ entry; the answer must exist.
      if (answer.length < 30) continue;
      items.push({ question: section.heading, answer, url: trimSlash(page.url) });
    }
    if (items.length >= maxItems) break;
  }

  if (items.length === 0) {
    return {
      json: null,
      items: [],
      skipped: 'No question-shaped heading with a real answer was found, so no FAQPage document was generated.',
    };
  }

  return {
    json: {
      '@context': 'https://schema.org',
      '@type': 'FAQPage',
      mainEntity: items.map((item) => ({
        '@type': 'Question',
        name: item.question,
        acceptedAnswer: { '@type': 'Answer', text: item.answer },
      })),
    },
    items,
    skipped: null,
  };
}

export { LLMS_NOTE, FAQ_NOTE, isQuestion };
