/**
 * Entity-graph facts: which entities a site declares, where they live, and
 * whether the declarations agree with each other.
 *
 * A knowledge-graph footprint cannot be measured from the outside without
 * querying Google/Wikidata — but the *declaration* of that footprint is plain
 * JSON-LD, and it is either internally consistent or it is not. Everything here
 * is computed from HTML that was already crawled: no network call, no model.
 */

/** Entity types this module treats as an organisation or a person. */
const ORGANIZATION_TYPES = new Set(['organization', 'corporation', 'localbusiness', 'ngo', 'onlinebusiness']);

function typesOf(entity) {
  const type = entity?.['@type'];
  if (typeof type === 'string') return [type];
  if (Array.isArray(type)) return type.filter((entry) => typeof entry === 'string');
  return [];
}

/**
 * @param {object} entity - one JSON-LD node.
 * @returns {'organization'|'person'|null} null for nodes that are not entity claims
 *   (WebSite, Article, BreadcrumbList, ContactPoint…).
 */
export function entityKind(entity) {
  const types = typesOf(entity).map((type) => type.toLowerCase());
  if (types.includes('person')) return 'person';
  if (types.some((type) => ORGANIZATION_TYPES.has(type))) return 'organization';
  return null;
}

/**
 * Normalise a brand/person name so two spellings of the same entity compare
 * equal: case, whitespace, punctuation and symbols are dropped. This is only
 * used for "is this the same name?" — never to decide whether an entity is real.
 * @param {string} value
 */
export function normalizeName(value) {
  return String(value ?? '').toLowerCase().replace(/[\s\p{P}\p{S}]+/gu, '');
}

/**
 * Every organisation/person claim on every crawled page.
 * @param {object[]} factsPages - pages that carry `facts`.
 * @returns {Array<{page: object, entity: object, kind: string, id: string|null, name: string|null}>}
 */
export function declaredEntities(factsPages) {
  const out = [];
  for (const page of factsPages) {
    for (const entity of page.facts.jsonLdEntities ?? []) {
      const kind = entityKind(entity);
      if (!kind) continue;
      const id = typeof entity['@id'] === 'string' && entity['@id'].trim() !== '' ? entity['@id'].trim() : null;
      const name = typeof entity.name === 'string' && entity.name.trim() !== '' ? entity.name.trim() : null;
      out.push({ page, entity, kind, id, name });
    }
  }
  return out;
}

/**
 * How many distinct `@id`s each named entity is declared under.
 *
 * One entity with two ids is the classic "entity split": a crawler sees two
 * half-formed entities instead of one strong one.
 * @param {ReturnType<typeof declaredEntities>} entities
 * @returns {Map<string, {name: string, ids: Set<string>}>} keyed by normalised name.
 */
export function idsByEntityName(entities) {
  const out = new Map();
  for (const entry of entities) {
    if (!entry.name || !entry.id) continue;
    const key = normalizeName(entry.name);
    if (key.length < 2) continue;
    const record = out.get(key) ?? { name: entry.name, ids: new Set() };
    record.ids.add(entry.id);
    out.set(key, record);
  }
  return out;
}

/**
 * `@id`s that are shared by mutually exclusive entity kinds (person + company).
 * @param {ReturnType<typeof declaredEntities>} entities
 * @returns {Map<string, Set<string>>} id → kinds found on it.
 */
export function kindsById(entities) {
  const out = new Map();
  for (const entry of entities) {
    if (!entry.id) continue;
    const kinds = out.get(entry.id) ?? new Set();
    kinds.add(entry.kind);
    out.set(entry.id, kinds);
  }
  return out;
}

/** Hosts whose 2+ path segments are a work, not the entity itself. */
const WORK_URLS = [
  { pattern: /^https?:\/\/(?:dx\.)?doi\.org\//i, label: 'Paper DOI' },
  { pattern: /^https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf)\//i, label: 'Paper preprint' },
  { pattern: /^https?:\/\/(?:www\.)?(?:pubmed|ncbi)\.nlm\.nih\.gov\//i, label: 'Paper index page' },
  { pattern: /^https?:\/\/(?:www\.)?springer(?:link)?\.com\/|^https?:\/\/link\.springer\.com\//i, label: 'Paper publisher page' },
  { pattern: /^https?:\/\/(?:www\.)?(?:nature|science)\.com\/articles?\//i, label: 'Paper page' },
  { pattern: /^https?:\/\/(?:www\.)?(?:ieee|acm)\.org\//i, label: 'Paper page' },
  { pattern: /^https?:\/\/pypi\.org\/project\//i, label: 'PyPI package' },
  { pattern: /^https?:\/\/(?:www\.)?npmjs\.com\/package\//i, label: 'npm package' },
  { pattern: /^https?:\/\/crates\.io\/crates\//i, label: 'Rust crate' },
  { pattern: /^https?:\/\/packagist\.org\/packages\//i, label: 'Composer package' },
  { pattern: /^https?:\/\/(?:www\.)?huggingface\.co\/(?:spaces|models|datasets)\//i, label: 'Model/dataset page' },
  { pattern: /^https?:\/\/(?:www\.)?youtube\.com\/watch|^https?:\/\/youtu\.be\//i, label: 'Video' },
  { pattern: /^https?:\/\/(?:www\.)?(?:x|twitter)\.com\/[^/]+\/status\//i, label: 'Post' },
  { pattern: /^https?:\/\/(?:www\.)?linkedin\.com\/(?:posts|pulse|feed)\//i, label: 'Post' },
];

/** Profile pages that represent the entity itself (1 path segment on a social host). */
const PROFILE_URLS = [
  { pattern: /^https?:\/\/(?:www\.)?linkedin\.com\/(?:in|company|school)\/[^/]+\/?$/i, label: 'LinkedIn profile' },
  { pattern: /^https?:\/\/(?:www\.)?github\.com\/[^/]+\/?$/i, label: 'GitHub account' },
  { pattern: /^https?:\/\/(?:www\.)?gitlab\.com\/[^/]+\/?$/i, label: 'GitLab account' },
  { pattern: /^https?:\/\/(?:www\.)?bitbucket\.org\/[^/]+\/?$/i, label: 'Bitbucket account' },
  { pattern: /^https?:\/\/(?:www\.)?(?:x|twitter)\.com\/[^/]+\/?$/i, label: 'X account' },
  { pattern: /^https?:\/\/(?:www\.)?youtube\.com\/(?:@[^/]+|c\/[^/]+|channel\/[^/]+|user\/[^/]+)\/?$/i, label: 'YouTube channel' },
  { pattern: /^https?:\/\/wikidata\.org\/wiki\/Q\d+|^https?:\/\/www\.wikidata\.org\/wiki\/Q\d+/i, label: 'Wikidata item' },
  { pattern: /^https?:\/\/(?:www\.)?crunchbase\.com\/(?:organization|person)\/[^/]+\/?$/i, label: 'Crunchbase profile' },
  { pattern: /^https?:\/\/orcid\.org\/\d{4}-\d{4}-\d{4}-\d{3}[\dX]\/?$/i, label: 'ORCID profile' },
  { pattern: /^https?:\/\/scholar\.google\.[a-z.]+\/citations\?/i, label: 'Google Scholar profile' },
];

/**
 * Decide whether a `sameAs` URL points at the entity itself or at one of its
 * works.
 *
 * `unknown` is deliberate: a two-segment path on an unrecognised host could be
 * a legitimate profile page, and guessing would turn a useful rule into noise.
 * Only URLs whose shape proves they are works are reported.
 * @param {string} value
 * @returns {{kind: 'work'|'profile'|'unknown', label: string|null}}
 */
export function classifySameAs(value) {
  const url = String(value ?? '');
  for (const entry of WORK_URLS) {
    if (entry.pattern.test(url)) return { kind: 'work', label: entry.label };
  }
  // A repository/package path is a work even when its host is a profile host.
  if (/^https?:\/\/(?:www\.)?(?:github|gitlab|bitbucket)\.(?:com|org)\/[^/]+\/[^/]+/i.test(url)) {
    return { kind: 'work', label: 'Code repository' };
  }
  for (const entry of PROFILE_URLS) {
    if (entry.pattern.test(url)) return { kind: 'profile', label: entry.label };
  }
  return { kind: 'unknown', label: null };
}

/**
 * Is the entity's declared name actually visible on the page that declares it?
 *
 * A JSON-LD block copied from another site keeps a name the page never shows;
 * that is a claim the page cannot back up.
 * @param {string} name - entity name from JSON-LD.
 * @param {object} page - crawled page with `facts`.
 */
export function nameVisibleOnPage(name, page) {
  const target = normalizeName(name);
  if (target.length < 2) return true;
  const facts = page.facts;
  const haystack = normalizeName([
    facts.title ?? '',
    ...(facts.headings ?? []).filter((heading) => heading.level === 1).map((heading) => heading.text),
    facts.contentText ?? '',
    facts.text ?? '',
  ].join(' '));
  return haystack.includes(target);
}

/** Properties whose value may be a reference to another entity node. */
const REFERENCE_KEYS = [
  'author', 'publisher', 'founder', 'creator', 'contributor', 'maintainer',
  'parentOrganization', 'subOrganization', 'member', 'employee', 'worksFor',
  'alumniOf', 'mainEntity', 'isPartOf', 'provider', 'sponsor', 'about',
];

function collectIds(value, out) {
  if (!value) return;
  if (Array.isArray(value)) {
    for (const entry of value) collectIds(entry, out);
    return;
  }
  if (typeof value === 'string') {
    if (/^https?:\/\/[^\s]+#\S+$/.test(value)) out.push(value);
    return;
  }
  if (typeof value === 'object' && typeof value['@id'] === 'string' && value['@id'].startsWith('http')) {
    out.push(value['@id']);
  }
}

/**
 * Every `@id` declared anywhere in the JSON-LD, regardless of node type.
 *
 * A reference may target a WebSite, Article or Place node, not only an
 * Organization/Person claim, so this cannot be limited to `declaredEntities`.
 * @param {object[]} factsPages
 */
export function declaredNodeIds(factsPages) {
  const ids = new Set();
  for (const page of factsPages) {
    for (const entity of page.facts.jsonLdEntities ?? []) {
      // Extraction descends into entity-bearing properties, so a bare
      // `{"@id": "…"}` reference also appears here. A node with nothing but an id
      // is a reference, not a declaration; one that also carries `@type` is a
      // minimal but valid declaration.
      const declaredFields = Object.keys(entity).filter((key) => !key.startsWith('@'));
      const hasType = Array.isArray(entity['@type'])
        ? entity['@type'].length > 0
        : typeof entity['@type'] === 'string' && entity['@type'].length > 0;
      if (declaredFields.length === 0 && !hasType) continue;
      if (typeof entity['@id'] === 'string' && entity['@id'].startsWith('http')) ids.add(entity['@id']);
    }
  }
  return ids;
}

/**
 * `@id` references made by any JSON-LD node, e.g. `"publisher": {"@id": "…/#organization"}`.
 * @param {object[]} factsPages
 */
export function idReferences(factsPages) {
  const refs = [];
  for (const page of factsPages) {
    for (const entity of page.facts.jsonLdEntities ?? []) {
      for (const key of REFERENCE_KEYS) {
        const ids = [];
        collectIds(entity[key], ids);
        for (const id of ids) refs.push({ id, key, page });
      }
    }
  }
  return refs;
}

/**
 * Same-origin references that point at no declared node.
 *
 * A `{"@id": "https://site/#person"}` that no page declares is a dangling
 * reference: the search engine cannot connect the author to an entity that does
 * not exist. External ids (Wikidata, LinkedIn) are not checked — the site does
 * not own them.
 * @param {object[]} factsPages
 */
export function danglingIdReferences(factsPages) {
  const declared = declaredNodeIds(factsPages);
  return idReferences(factsPages).filter((ref) => {
    let origin;
    try {
      origin = new URL(ref.id).origin;
    } catch {
      return false;
    }
    if (origin !== ref.page.facts.origin) return false;
    return !declared.has(ref.id);
  });
}
