'use strict';
/**
 * Shape checks for values that are stored or used to build a Bring request. Pure functions only.
 */

// Strict shapes for values that are stored or used to build a request. bring-shopping 2.0.1 puts
// list UUIDs and locales into URLs and item names into a form body without encoding them.
const EMAIL_SHAPE = /^(?=.{3,254}$)[A-Za-z0-9.!#$'*+/=?^_`{|}~-]{1,64}@[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$/;
const UUID_SHAPE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const LOCALE_SHAPE = /^[a-z]{2}-[A-Z]{2}$/;
// Item names and notes: plain text, no control characters, and none of & = % + (they would change
// the unencoded form body that bring-shopping sends).
const ITEM_SHAPE = /^[^\u0000-\u001f\u007f&=%+]{1,100}$/;

const isEmail = (v) => typeof v === 'string' && EMAIL_SHAPE.test(v);

/**
 * Check the positional values of a list command before any login or request. Only values that are
 * present are checked; missing ones get the usage text later. Returns a fixed message or null.
 */
function checkCommandArgs(command, args, config) {
  const uuid = (v) => v === undefined || UUID_SHAPE.test(v);
  const locale = (v) => v === undefined || LOCALE_SHAPE.test(v);
  const item = (v) => v === undefined || ITEM_SHAPE.test(v);
  const note = (v) => v === undefined || v === '' || ITEM_SHAPE.test(v);
  const UUID_MSG = 'Error: <listUuid> must be a list UUID (see: lists).';
  const LOCALE_MSG = 'Error: <locale> must look like de-DE or en-US.';
  const ITEM_MSG = 'Error: <item> and [note] must be 1-100 characters of plain text without & = % +.';
  const [a0, a1, a2, a3] = args;
  switch (command) {
    case 'catalog': case 'translations':
      return locale(a0) ? null : LOCALE_MSG;
    case 'smartadd':
      if (!uuid(a0)) return UUID_MSG;
      if (!locale(a2)) return LOCALE_MSG;
      return item(a1) && note(a3) ? null : ITEM_MSG;
    case 'add':
      if (!uuid(a0)) return UUID_MSG;
      return item(a1) && note(a2) ? null : ITEM_MSG;
    case 'remove':
      if (!uuid(a0)) return UUID_MSG;
      return item(a1) ? null : ITEM_MSG;
    case 'items': case 'details':
      if (!uuid(a0 ?? config.defaultListUuid ?? undefined)) {
        return a0 === undefined ? 'Error: defaultListUuid in config.json is not a list UUID. Run setdefault again.' : UUID_MSG;
      }
      return null;
    case 'setdefault': case 'detectlang': case 'getlang':
      return uuid(a0) ? null : UUID_MSG;
    case 'setlang':
      if (!uuid(a0)) return UUID_MSG;
      return locale(a1) ? null : LOCALE_MSG;
    default:
      return null;
  }
}

module.exports = { EMAIL_SHAPE, UUID_SHAPE, LOCALE_SHAPE, ITEM_SHAPE, isEmail, checkCommandArgs };
