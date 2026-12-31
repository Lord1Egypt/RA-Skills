/**
 * Schema.org completeness: does a declared type carry the properties a
 * consumer actually needs?
 *
 * Two different standards apply, and conflating them is a common mistake:
 *
 *  - **Required for Google rich results.** Google's structured-data
 *    documentation lists required and recommended properties per feature, and
 *    only those produce rich results. A type Google does not consume at all
 *    (or no longer consumes) earns nothing regardless of completeness.
 *  - **Required for the type to be meaningful.** schema.org itself defines few
 *    hard requirements, but a `Product` without an offer, or an `Article`
 *    without a headline, does not describe what it claims to describe.
 *
 * This module only encodes the second kind plus the fields Google publishes as
 * required, and it labels which is which. It never claims a rich-result outcome.
 *
 * Source: https://schema.org/docs/full.html and the per-feature pages under
 * https://developers.google.com/search/docs/appearance/structured-data
 */
export const SCHEMA_REQUIREMENTS = {
  Article: { required: ['headline', 'author', 'datePublished'], recommended: ['dateModified', 'image', 'publisher'] },
  NewsArticle: { required: ['headline', 'author', 'datePublished'], recommended: ['dateModified', 'image', 'publisher'] },
  BlogPosting: { required: ['headline', 'author', 'datePublished'], recommended: ['dateModified', 'image'] },
  TechArticle: { required: ['headline', 'author', 'datePublished'], recommended: ['dateModified', 'image'] },
  Product: { required: ['name'], recommended: ['offers', 'image', 'brand', 'sku', 'aggregateRating'] },
  Offer: { required: ['price', 'priceCurrency'], recommended: ['availability', 'url', 'priceValidUntil'] },
  Organization: { required: ['name'], recommended: ['url', 'logo', 'sameAs', 'contactPoint'] },
  Person: { required: ['name'], recommended: ['url', 'sameAs', 'jobTitle'] },
  WebSite: { required: ['name', 'url'], recommended: ['potentialAction', 'description'] },
  WebPage: { required: ['name'], recommended: ['url', 'description', 'dateModified'] },
  BreadcrumbList: { required: ['itemListElement'], recommended: [] },
  FAQPage: { required: ['mainEntity'], recommended: [] },
  Question: { required: ['name', 'acceptedAnswer'], recommended: [] },
  HowTo: { required: ['name', 'step'], recommended: ['image', 'totalTime'] },
  Event: { required: ['name', 'startDate', 'location'], recommended: ['endDate', 'image', 'offers'] },
  Recipe: { required: ['name', 'recipeIngredient', 'recipeInstructions'], recommended: ['image', 'author'] },
  VideoObject: { required: ['name', 'thumbnailUrl', 'uploadDate'], recommended: ['description', 'duration', 'contentUrl'] },
  LocalBusiness: { required: ['name', 'address'], recommended: ['telephone', 'openingHours', 'priceRange'] },
  ItemList: { required: ['itemListElement'], recommended: ['name'] },
  Course: { required: ['name', 'description'], recommended: ['provider'] },
  JobPosting: { required: ['title', 'description', 'datePosted', 'hiringOrganization'], recommended: ['jobLocation', 'baseSalary'] },
};

/** Types Google states it consumes for rich results, with the caveat that most
 *  require per-feature checks this audit does not perform. */
export const GOOGLE_RICH_RESULT_TYPES = new Set([
  'Article', 'NewsArticle', 'BlogPosting', 'Product', 'Offer', 'BreadcrumbList',
  'Event', 'Recipe', 'VideoObject', 'LocalBusiness', 'JobPosting', 'Course',
  'FAQPage', 'HowTo', 'Question', 'ItemList', 'Person', 'Organization', 'WebSite',
]);

function hasProperty(entity, property) {
  const value = entity[property];
  if (value === undefined || value === null) return false;
  if (typeof value === 'string') return value.trim().length > 0;
  if (Array.isArray(value)) return value.length > 0;
  if (typeof value === 'object') return Object.keys(value).length > 0;
  return true;
}

function typesOf(entity) {
  const type = entity?.['@type'];
  if (typeof type === 'string') return [type];
  if (Array.isArray(type)) return type.filter((entry) => typeof entry === 'string');
  return [];
}

/**
 * Check every typed entity on the crawled pages against its requirements.
 *
 * @param {object[]} factsPages - Pages carrying facts.
 * @returns {{entities: Array<object>, summary: object, unknownTypes: string[]}}
 */
export function checkSchemaCompleteness(factsPages) {
  const entities = [];
  const unknownTypes = new Set();

  for (const page of factsPages) {
    for (const entity of page.facts.jsonLdEntities ?? []) {
      for (const type of typesOf(entity)) {
        const rule = SCHEMA_REQUIREMENTS[type];
        if (!rule) {
          unknownTypes.add(type);
          continue;
        }
        const missingRequired = rule.required.filter((property) => !hasProperty(entity, property));
        const missingRecommended = rule.recommended.filter((property) => !hasProperty(entity, property));
        entities.push({
          page: page.path,
          type,
          missingRequired,
          missingRecommended,
          googleRichResultType: GOOGLE_RICH_RESULT_TYPES.has(type),
        });
      }
    }
  }

  const complete = entities.filter((entity) => entity.missingRequired.length === 0);
  return {
    entities,
    summary: {
      total: entities.length,
      complete: complete.length,
      incomplete: entities.length - complete.length,
    },
    unknownTypes: [...unknownTypes].sort(),
  };
}

/**
 * Whether the site is a page type that expects a matching schema type.
 *
 * This is inference from observable signals, and the caller must present it as
 * such: a site can be a product page without looking like one.
 *
 * @param {object} scan
 * @param {object[]} factsPages
 */
export function checkPageTypeSchema(scan, factsPages) {
  const present = new Set(factsPages.flatMap((page) => page.facts.jsonLdTypes ?? []));
  const path = scan.startUrl ? new URL(scan.startUrl).pathname : '/';
  const primary = factsPages.find((page) => page.depth === 0) ?? factsPages[0];
  const text = primary?.facts?.text ?? '';
  const signals = [];

  if (/(?:^|\/)(?:product|products|item|shop|p)\//i.test(path) || /\b(?:add to cart|buy now|price)\b/i.test(text)) {
    signals.push({ pageType: 'product', expected: ['Product'], present: present.has('Product') });
  }
  if (/(?:^|\/)(?:blog|article|news|post|posts)\//i.test(path) || (primary?.facts?.articleEntities?.length ?? 0) > 0) {
    signals.push({ pageType: 'article', expected: ['Article', 'NewsArticle', 'BlogPosting'], present: ['Article', 'NewsArticle', 'BlogPosting'].some((type) => present.has(type)) });
  }
  if ((primary?.facts?.faqEntities?.length ?? 0) > 0 || (primary?.facts?.questionHeadings?.length ?? 0) >= 3) {
    signals.push({ pageType: 'faq', expected: ['FAQPage'], present: present.has('FAQPage') });
  }
  if (/\b(?:opening hours|visit us|our address|directions)\b/i.test(text)) {
    signals.push({ pageType: 'local-business', expected: ['LocalBusiness'], present: present.has('LocalBusiness') });
  }
  return signals;
}
