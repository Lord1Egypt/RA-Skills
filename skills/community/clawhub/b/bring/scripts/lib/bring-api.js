'use strict';
/**
 * The parts of the CLI that talk to the bring-shopping library: creating the client, restoring a
 * cached session, trimming list output, and detecting a list's language.
 */

const BringApi = require('bring-shopping');

// Put a cached session (from token.json) on a new client instead of logging in again. These are
// the same fields and headers that bring-shopping's login() sets.
function applyTokenCache(bring, tokenCache) {
  bring.uuid = tokenCache.uuid;
  bring.bearerToken = tokenCache.bearerToken;
  bring.refreshToken = tokenCache.refreshToken;
  bring.headers['X-BRING-USER-UUID'] = bring.uuid;
  bring.headers['Authorization'] = `Bearer ${bring.bearerToken}`;
  bring.putHeaders = {
    ...bring.headers,
    ...{ 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8' }
  };
}

// bring-shopping's loadLists() returns { lists: [{ listUuid, name, theme }] }. Only those three
// fields are printed, so nothing else the API might add to a list (members, settings) reaches the
// agent. The CLI reads lists and items only: it never calls the list-members or invitations APIs.
function listSummaries(resp) {
  const lists = Array.isArray(resp) ? resp : (resp && Array.isArray(resp.lists) ? resp.lists : []);
  return lists
    .filter(l => l && typeof l.listUuid === 'string' && typeof l.name === 'string')
    .map(l => ({ listUuid: l.listUuid, name: l.name, theme: l.theme }));
}

// Detect list language from existing items
async function detectListLanguage(bring, listUuid) {
  try {
    const items = await bring.getItems(listUuid);
    const allItems = [...(items.purchase || []), ...(items.recently || [])];

    if (allItems.length === 0) {
      return null; // No items to detect from
    }

    // Try each locale to see which has most matches
    const locales = ['it-IT', 'es-ES', 'en-US', 'de-DE', 'fr-FR'];
    let bestMatch = { locale: 'en-US', score: 0 };

    for (const locale of locales) {
      const catalog = await bring.loadCatalog(locale);
      const catalogNames = new Set(catalog.map(item => item.name.toLowerCase()));

      let score = 0;
      for (const item of allItems) {
        if (catalogNames.has(item.toLowerCase())) {
          score++;
        }
      }

      if (score > bestMatch.score) {
        bestMatch = { locale, score };
      }
    }

    return bestMatch.score > 0 ? bestMatch.locale : null;
  } catch (e) {
    return null;
  }
}

module.exports = { BringApi, applyTokenCache, listSummaries, detectListLanguage };
