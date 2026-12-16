const path = require("path");

// Pure: map a request pathname to a file path inside outDir.
// `exists` is injected so this is testable without touching the real FS.
function resolveAssetPath(outDir, pathname, exists) {
  // decodeURIComponent throws on a malformed escape ("/%", "/a%zz"), and Chromium leaves a
  // lone % in a standard-scheme path uncanonicalised, so this IS reachable. The throw is
  // synchronous, so protocol.js's .catch on net.fetch never sees it — it would surface as
  // an unhandled protocol error and a blank window. Treat undecodable as not-found.
  let rel;
  try {
    rel = decodeURIComponent(pathname).replace(/^\/+/, "");
  } catch {
    return path.join(outDir, "404.html");
  }
  if (rel === "") rel = "index.html";

  // Normalize, then enforce containment: bail to 404 if the path escapes outDir.
  // Catches both "../../x" and a bare ".." (which a leading-"../"-strip alone misses),
  // on Windows and POSIX. Only the CHECK uses path.resolve; `candidate` stays
  // path.join-based so the rest of the resolver (and its tests) behave identically.
  const safe = path.normalize(rel).replace(/^(\.\.[\\/])+/, "");
  const root = path.resolve(outDir);
  const resolved = path.resolve(root, safe);
  if (resolved !== root && !resolved.startsWith(root + path.sep)) {
    return path.join(outDir, "404.html");
  }
  let candidate = path.join(outDir, safe);

  const hasExt = path.extname(safe) !== "";
  if (!hasExt) {
    const asHtml = path.join(outDir, safe + ".html");        // /zh   -> zh.html
    const asIndex = path.join(outDir, safe, "index.html");   // /zh   -> zh/index.html (trailingSlash mode)
    if (exists(asHtml)) candidate = asHtml;
    else if (exists(asIndex)) candidate = asIndex;
    else candidate = path.join(outDir, "404.html");
  } else if (!exists(candidate)) {
    candidate = path.join(outDir, "404.html");
  }
  return candidate;
}

module.exports = { resolveAssetPath };
