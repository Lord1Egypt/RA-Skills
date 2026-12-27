const { SCHEME, LOCALES, DEFAULT_LOCALE } = require("./constants");

// No require("electron"): win is passed in, so startUrl/parseLocale are unit-testable.
function startUrl(store, defaultLocale = DEFAULT_LOCALE) {
  const saved = store.get("locale", "");
  const locale = LOCALES.includes(saved) ? saved : defaultLocale;
  return `${SCHEME}://local/${locale}`;
}

function parseLocale(urlString) {
  try {
    const { pathname } = new URL(urlString);
    const seg = pathname.replace(/^\/+/, "").split("/")[0].replace(/\.html$/, "");
    return LOCALES.includes(seg) ? seg : null;
  } catch {
    return null;
  }
}

function trackLocale(win, store) {
  const save = (_e, navUrl) => {
    const loc = parseLocale(navUrl);
    if (loc) store.set("locale", loc); // null guard: never overwrite a good locale with blank
  };
  win.webContents.on("did-navigate", save); // full document loads
  win.webContents.on("did-navigate-in-page", save); // App Router client-side (pushState) locale switches
}

module.exports = { startUrl, parseLocale, trackLocale };
