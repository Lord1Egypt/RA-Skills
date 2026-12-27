const SCHEME = "app";
// One entry per messages/<locale>.json. Exact-match (includes), so order is irrelevant.
const LOCALES = ["ar", "bn", "de", "en", "es", "fr", "hi", "id", "it", "ja", "ko", "pt", "ru", "th", "tr", "vi", "zh-hant", "zh"];
const DEFAULT_LOCALE = ""; // set to the exported locale when there is no root page
module.exports = { SCHEME, LOCALES, DEFAULT_LOCALE };
