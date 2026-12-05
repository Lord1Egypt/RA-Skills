'use strict';
// Usage text, printed to stderr when the CLI is run without a command.

function printUsage() {
  console.error('Usage: node bring-cli.js <command> [args]');
  console.error('\nCommands:');
  console.error('  configure [email] [--password-stdin]   - Set up Bring credentials (password from');
  console.error('                                           BRING_PASSWORD, a hidden prompt or stdin)');
  console.error('  renew                                  - Force re-login (refresh token cache)');
  console.error('  lists                                  - Show all shopping lists');
  console.error('  findlist <name>                        - Find list by name (partial match)');
  console.error('  items [listUuid]                       - Show items in a list');
  console.error('  add <listUuid> <item> [note]           - Add item to list (custom name)');
  console.error('  smartadd <listUuid> <item> [locale] [note] - Add with icon support (locale-aware)');
  console.error('  remove <listUuid> <item>               - Remove item from list');
  console.error('  details [listUuid]                     - Show item details');
  console.error('  catalog [locale]                       - Get item catalog (default: en-US)');
  console.error('  translations [locale]                  - Get translations (default: en-US)');
  console.error('  setdefault <listUuid>                  - Set default list');
  console.error('  detectlang <listUuid>                  - Auto-detect list language');
  console.error('  setlang <listUuid> <locale>            - Manually set list language');
  console.error('  getlang <listUuid>                     - Get list language (cached or detected)');
  console.error('\nSupported locales: en-US, it-IT, es-ES, de-DE, fr-FR');
}

module.exports = { printUsage };
