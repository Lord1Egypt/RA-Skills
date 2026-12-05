# Bring API Reference

What `scripts/bring-cli.js` (with its modules in `scripts/lib/`) calls in the `bring-shopping` npm package
(https://github.com/foxriver76/node-bring-api, version 2.x) and what each call returns.

## Data the CLI accesses

The CLI reads your lists (UUID, name, theme) and the items on them, and adds or removes items.
It never calls the library's list-member (`getAllUsersFromList`), invitation
(`getPendingInvitations`), user-settings or item-image methods, and it prints only the fields
listed below.

| CLI command | Library call |
|---|---|
| any command | `login()` (skipped while the cached session is valid) |
| `lists`, `findlist` | `loadLists()` |
| `items`, `detectlang`, `getlang` | `getItems(listUuid)` |
| `details` | `getItemsDetails(listUuid)` |
| `add`, `smartadd` | `saveItem(listUuid, itemName, specification)` |
| `remove` | `moveToRecentList(listUuid, itemName)` |
| `smartadd`, `catalog`, `detectlang`, `getlang` | `loadCatalog(locale)` |
| `translations` | `loadTranslations(locale)` |

## Authentication

```javascript
// The CLI passes credentials from BRING_EMAIL / BRING_PASSWORD (or its prompt), never from argv.
const bring = new BringApi({ mail: email, password });
await bring.login();
```

After login, `bring.name` is the account's display name, `bring.uuid` the user UUID, and
`bring.bearerToken` / `bring.refreshToken` the session tokens the CLI caches in
`~/.openclaw/bring/token.json`.

## Lists

`loadLists()` returns `{ "lists": [ { "listUuid", "name", "theme" } ] }`. The CLI prints exactly
these three fields per list:

```json
{
  "lists": [
    { "listUuid": "9b3ba561-02ad-4744-a737-c43e7e5b93ec", "name": "Groceries", "theme": "ch.publisheria.bring.theme.home" }
  ]
}
```

`findlist <name>` prints the matching entries as an array.

## Items

`getItems(listUuid)` returns the items to buy and the recently bought ones:

```json
{ "uuid": "list-uuid", "status": "SHARED", "purchase": [ { "name": "Milk", "specification": "2 l" } ], "recently": [ { "name": "Eggs" } ] }
```

`getItemsDetails(listUuid)` returns one entry per item with `uuid`, `itemId`, `listUuid`,
`userIconItemId`, `userSectionId`, `assignedTo` and `imageUrl`; `details` prints that response
unchanged. Notes are not in it: they come from `getItems()`, as each item's `specification`.

`saveItem(listUuid, itemName, specification)` adds an item, with an optional note (empty string
for none). `moveToRecentList(listUuid, itemName)` moves an item to "recently bought", like ticking
it off in the app. The library sends these values unencoded, which is why the CLI only accepts
plain text without `&`, `=`, `%` or `+`.

## Catalog and translations

`loadCatalog(locale)` returns the item catalog for a locale (`en-US`, `de-DE`, `fr-FR`, `it-IT`,
`es-ES`, ...); `smartadd` uses it to add items under their catalog name, so the app shows the icon.
`loadTranslations(locale)` returns localized item names.

## Errors and limits

Library methods throw `Error` objects (wrong credentials, unknown list, network errors), and their
messages can contain the request values (for a failed `saveItem`: item name, note and list UUID).
The CLI therefore never prints a library message: it prints fixed text naming only the CLI
command. Argument checks before a request are fixed text too. The Bring API rate-limits
clients: reuse list UUIDs (or `setdefault`) instead of calling `lists` before every command.
