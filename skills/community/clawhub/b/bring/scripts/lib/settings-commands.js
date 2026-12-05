'use strict';
/**
 * Handlers for the commands that keep per-list settings in config.json: the default list and
 * each list's language. Same calling convention as list-commands.js.
 */

const { detectListLanguage } = require('./bring-api');
const { saveConfig } = require('./storage');

async function setdefault({ args, config }) {
  const listUuid = args[0];
  if (!listUuid) {
    console.error('Usage: setdefault <listUuid>');
    process.exit(1);
  }
  config.defaultListUuid = listUuid;
  saveConfig(config);
  console.log(`✓ Set default list to ${listUuid}`);
}

async function detectlang({ bring, args }) {
  const listUuid = args[0];
  if (!listUuid) {
    console.error('Usage: detectlang <listUuid>');
    process.exit(1);
  }
  console.log('Detecting list language...');
  const detectedLocale = await detectListLanguage(bring, listUuid);
  if (detectedLocale) {
    console.log(JSON.stringify({ listUuid, locale: detectedLocale }, null, 2));
  } else {
    console.log('Could not detect language (empty list or no matches)');
  }
}

async function setlang({ args, config }) {
  const listUuid = args[0];
  const locale = args[1];
  if (!listUuid || !locale) {
    console.error('Usage: setlang <listUuid> <locale>');
    process.exit(1);
  }
  if (!config.listLanguages) {
    config.listLanguages = {};
  }
  config.listLanguages[listUuid] = locale;
  saveConfig(config);
  console.log(`✓ Set language for list ${listUuid} to ${locale}`);
}

async function getlang({ bring, args, config }) {
  const listUuid = args[0];
  if (!listUuid) {
    console.error('Usage: getlang <listUuid>');
    process.exit(1);
  }

  // Check cached language
  if (config.listLanguages && config.listLanguages[listUuid]) {
    console.log(JSON.stringify({
      listUuid,
      locale: config.listLanguages[listUuid],
      source: 'cached'
    }, null, 2));
  } else {
    // Auto-detect
    const detectedLocale = await detectListLanguage(bring, listUuid);
    if (detectedLocale) {
      console.log(JSON.stringify({
        listUuid,
        locale: detectedLocale,
        source: 'detected'
      }, null, 2));
    } else {
      console.log('No language set and could not auto-detect');
      process.exit(1);
    }
  }
}

module.exports = { setdefault, detectlang, setlang, getlang };
