'use strict';
/**
 * Handlers for the commands that read or change lists and items. Each takes
 * { bring, args, config, email } after login; errors from the library propagate to the caller,
 * which prints fixed text for them.
 */

const { listSummaries } = require('./bring-api');
const { clearTokenCache, saveTokenCache } = require('./storage');

async function renew({ bring, email }) {
  clearTokenCache();
  await bring.login();
  saveTokenCache(email, bring.uuid, bring.bearerToken, bring.refreshToken);
  console.log(`✓ Token renewed, logged in as ${bring.name}`);
}

async function lists({ bring }) {
  const summaries = listSummaries(await bring.loadLists());
  console.log(JSON.stringify({ lists: summaries }, null, 2));
}

async function findlist({ bring, args }) {
  const searchName = args[0];
  if (!searchName) {
    console.error('Usage: findlist <list-name>');
    process.exit(1);
  }
  const summaries = listSummaries(await bring.loadLists());
  const matches = summaries.filter(list =>
    list.name.toLowerCase().includes(searchName.toLowerCase())
  );
  if (matches.length === 0) {
    console.error('No lists found matching that name.');
    process.exit(1);
  }
  console.log(JSON.stringify(matches, null, 2));
}

async function catalog({ bring, args }) {
  const locale = args[0] || 'en-US';
  const result = await bring.loadCatalog(locale);
  console.log(JSON.stringify(result, null, 2));
}

async function translations({ bring, args }) {
  const locale = args[0] || 'en-US';
  const result = await bring.loadTranslations(locale);
  console.log(JSON.stringify(result, null, 2));
}

async function smartadd({ bring, args }) {
  const listUuid = args[0];
  const searchTerm = args[1];
  const locale = args[2] || 'en-US';
  const specification = args[3] || '';

  if (!listUuid || !searchTerm) {
    console.error('Usage: smartadd <listUuid> <search-term> [locale] [note]');
    process.exit(1);
  }

  // Load catalog for the specified locale
  const catalogData = await bring.loadCatalog(locale);

  // Flatten catalog sections into a single array of items
  const allItems = [];
  if (catalogData.catalog && catalogData.catalog.sections) {
    for (const section of catalogData.catalog.sections) {
      if (section.items) {
        allItems.push(...section.items);
      }
    }
  }

  // Find matching item in catalog (case-insensitive search)
  const searchLower = searchTerm.toLowerCase();
  const match = allItems.find(item =>
    item.name.toLowerCase() === searchLower ||
    item.name.toLowerCase().includes(searchLower)
  );

  if (!match) {
    console.error('Item not found in the catalog for that locale.');
    console.error('Try using the exact catalog name or use "add" for custom items');
    process.exit(1);
  }

  // Add using the catalog name (ensures icon appears)
  await bring.saveItem(listUuid, match.name, specification);
  console.log(`✓ Added "${match.name}" to list (locale: ${locale})`);
}

async function items({ bring, args, config }) {
  const listUuid = args[0] || config.defaultListUuid;
  if (!listUuid) {
    console.error('Error: listUuid required or set a default list');
    process.exit(1);
  }
  const result = await bring.getItems(listUuid);
  console.log(JSON.stringify(result, null, 2));
}

async function add({ bring, args }) {
  const listUuid = args[0];
  const itemName = args[1];
  const specification = args[2] || '';
  if (!listUuid || !itemName) {
    console.error('Usage: add <listUuid> <item> [note]');
    process.exit(1);
  }
  await bring.saveItem(listUuid, itemName, specification);
  console.log(`✓ Added "${itemName}" to list`);
}

async function remove({ bring, args }) {
  const listUuid = args[0];
  const itemName = args[1];
  if (!listUuid || !itemName) {
    console.error('Usage: remove <listUuid> <item>');
    process.exit(1);
  }
  await bring.moveToRecentList(listUuid, itemName);
  console.log(`✓ Removed "${itemName}" from list`);
}

async function details({ bring, args, config }) {
  const listUuid = args[0] || config.defaultListUuid;
  if (!listUuid) {
    console.error('Error: listUuid required or set a default list');
    process.exit(1);
  }
  const result = await bring.getItemsDetails(listUuid);
  console.log(JSON.stringify(result, null, 2));
}

module.exports = { renew, lists, findlist, catalog, translations, smartadd, items, add, remove, details };
