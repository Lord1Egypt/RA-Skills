// Shared by setup, check, doctor and deploy/teardown: reading site.config.json, working out the plan and its approval code.
// The first part has no network and no side effects; the part marked "looking at the live site" (used by doctor and setup)
// asks public DNS and the site's own hostname over HTTPS, and changes nothing.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const HOST = /^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/;
const EMAIL = /^[^\s@,]+@[^\s@,]+\.[^\s@,]+$/;
const NAME = /^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$/;
const DURATION = /^\d+(m|h)$/;

/** Returns { config } or { problems: string[] } with messages that say how to fix each one. */
export function validateConfig(raw) {
  const problems = [];
  const c = raw && typeof raw === "object" ? raw : {};
  const name = String(c.name ?? "").trim();
  const hostname = String(c.hostname ?? "").trim().toLowerCase().replace(/^https?:\/\//, "").replace(/\/.*$/, "");
  const allowedEmails = (Array.isArray(c.allowedEmails) ? c.allowedEmails : []).map((e) => String(e).trim().toLowerCase()).filter(Boolean);
  const allowedEmailDomains = (Array.isArray(c.allowedEmailDomains) ? c.allowedEmailDomains : []).map((d) => String(d).trim().toLowerCase().replace(/^@/, "")).filter(Boolean);
  const sessionDuration = String(c.sessionDuration ?? "24h").trim();

  if (!NAME.test(name)) problems.push(`"name" must be lowercase letters, digits and dashes (for example "my-private-site"). It becomes the Worker's name.`);
  if (!HOST.test(hostname)) problems.push(`"hostname" must be a full hostname on a domain in your Cloudflare account (for example "notes.example.com").`);
  else if (hostname.endsWith(".example.com") || hostname === "example.com") problems.push(`"hostname" is still the example value. Put your own, for example "notes.yourdomain.com".`);
  for (const email of allowedEmails) {
    if (!EMAIL.test(email)) problems.push(`"${email}" in "allowedEmails" is not an email address.`);
    else if (email.endsWith("@example.com")) problems.push(`"allowedEmails" still has the example address. Put the email you sign in with.`);
  }
  for (const domain of allowedEmailDomains) if (!HOST.test(domain)) problems.push(`"${domain}" in "allowedEmailDomains" is not a domain (use the form "yourcompany.com").`);
  if (allowedEmails.length === 0 && allowedEmailDomains.length === 0) problems.push(`Nobody is allowed in. Add at least one address to "allowedEmails".`);
  if (!DURATION.test(sessionDuration)) problems.push(`"sessionDuration" must look like "24h", "720h" or "30m".`);
  if (hostname.split(".").length > 3 && HOST.test(hostname)) {
    // Not an error (some domains have two-part endings), but worth a warning the caller can show.
  }
  return problems.length ? { problems } : { config: { name, hostname, allowedEmails, allowedEmailDomains, sessionDuration } };
}

export async function loadConfig(path = "site.config.json") {
  let text;
  try {
    text = await readFile(path, "utf8");
  } catch {
    return { problems: [`There is no ${path} yet. Copy site.config.example.json to ${path} and fill it in.`] };
  }
  try {
    return validateConfig(JSON.parse(text));
  } catch (error) {
    return { problems: [`${path} is not valid JSON (${error.message}). Check for a missing quote or comma.`] };
  }
}

/** The Access application to create. Who is allowed is spelled out here and again inside the Worker. */
export function accessApplication(config) {
  return {
    name: `${config.name} (${config.hostname})`,
    domain: config.hostname,
    type: "self_hosted",
    session_duration: config.sessionDuration,
    app_launcher_visible: false,
    auto_redirect_to_identity: false,
    http_only_cookie_attribute: true,
    same_site_cookie_attribute: "lax",
    policies: [
      {
        name: "Allowed people",
        decision: "allow",
        precedence: 1,
        include: [
          ...config.allowedEmails.map((email) => ({ email: { email } })),
          ...config.allowedEmailDomains.map((domain) => ({ email_domain: { domain } })),
        ],
      },
    ],
  };
}

/** The Wrangler settings. workers.dev and preview links are off so Access cannot be walked around. */
export function wranglerConfig(config, { teamDomain, aud, compatibilityDate }) {
  return {
    name: config.name,
    main: "src/worker.js",
    compatibility_date: compatibilityDate,
    workers_dev: false,
    preview_urls: false,
    routes: [{ pattern: config.hostname, custom_domain: true }],
    assets: { directory: "./public", binding: "ASSETS", run_worker_first: true },
    observability: { enabled: true },
    vars: {
      ACCESS_TEAM_DOMAIN: teamDomain,
      ACCESS_AUD: aud,
      ALLOWED_EMAILS: config.allowedEmails.join(","),
      ALLOWED_EMAIL_DOMAINS: config.allowedEmailDomains.join(","),
    },
  };
}

/** "notes.team.example.co.uk" -> ["notes.team.example.co.uk", "team.example.co.uk", "example.co.uk", "co.uk"] */
export function zoneCandidates(hostname) {
  const parts = hostname.split(".");
  return parts.slice(0, -1).map((_, i) => parts.slice(i).join(".")).filter((name) => name.includes("."));
}

/** cf prints a "result_info: {...}" line before the JSON for lists. */
export function parseCf(text) {
  const cleaned = String(text).replace(/^result_info:.*\n/, "").trim();
  const data = JSON.parse(cleaned);
  return data && typeof data === "object" && "result" in data && !Array.isArray(data) ? data.result : data;
}

// ---- looking at the live site from the outside ----
import https from "node:https";
import { Resolver } from "node:dns/promises";

// A computer that asks for a brand-new hostname a moment too early remembers "no such name" for a while.
// So the checks ask public DNS servers directly instead of the computer's own, and work straight away.
const publicDns = new Resolver({ timeout: 4000, tries: 2 });
publicDns.setServers(["1.1.1.1", "8.8.8.8"]);

/** One request, redirects not followed. Returns { status, location } or { status: 0, error }. */
export async function probe(url, { method = "GET", headers = {} } = {}) {
  const target = new URL(url);
  let address;
  try {
    [address] = await publicDns.resolve4(target.hostname);
  } catch {
    address = null;
  }
  if (!address) return { status: 0, location: "", error: "NO_DNS_YET" };
  return new Promise((resolve) => {
    const request = https.request(
      { host: address, servername: target.hostname, port: 443, path: target.pathname + target.search, method, headers: { ...headers, host: target.hostname, "content-length": 0 }, timeout: 10000 },
      (response) => {
        response.resume();
        resolve({ status: response.statusCode, location: String(response.headers.location ?? "") });
      },
    );
    request.on("timeout", () => request.destroy(new Error("TIMEOUT")));
    request.on("error", (error) => resolve({ status: 0, location: "", error: error.code ?? error.message }));
    request.end();
  });
}

/** Plain words for a probe that could not connect. */
export function explain(result) {
  if (result.error === "NO_DNS_YET") return "the address does not exist in DNS yet";
  if (/CERT|SSL|TLS|EPROTO|ALERT/i.test(result.error ?? "")) return "the certificate is not ready yet";
  return result.error ?? `status ${result.status}`;
}

/**
 * The Wrangler installed in this folder by `npm ci`, at exactly the version package.json pins.
 * Returns { bin, version } or { problem } with the fix. Never downloads anything, and does not run it through the package runner.
 */
export function localWrangler(root = process.cwd()) {
  let pinned;
  try {
    pinned = JSON.parse(readFileSync(join(root, "package.json"), "utf8")).devDependencies?.wrangler;
  } catch {
    return { problem: `there is no package.json here. Run this from the site folder.` };
  }
  if (!/^\d+\.\d+\.\d+$/.test(String(pinned))) return { problem: `package.json must pin Wrangler to one exact version (devDependencies.wrangler is "${pinned}").` };
  let installed;
  try {
    installed = JSON.parse(readFileSync(join(root, "node_modules/wrangler/package.json"), "utf8")).version;
  } catch {
    return { problem: `Wrangler ${pinned} (the deploy tool) is not installed in this folder. Fix: run  npm ci  here (it installs exactly the versions in package-lock.json).` };
  }
  if (installed !== pinned) return { problem: `this folder has Wrangler ${installed}, but package.json pins ${pinned}. Fix: run  npm ci  here.` };
  return { bin: join(root, "node_modules/wrangler/bin/wrangler.js"), version: installed };
}

// ---- the approval step -------------------------------------------------------------------------------------------
// A change (setup, deploy, teardown) runs only with  --approve <code>.  The code belongs to one exact plan: it is
// printed with the plan, and it changes if anything the plan describes changes (the config, the files in public/, the
// Worker code, the Cloudflare facts). So "yes" can only ever mean "yes to the plan I was shown", and an old code is
// refused. The site's owner replies with the code; nothing can be done with a bare --yes.

/** A short code for one plan: the same plan always gives the same code. */
export function planCode(...parts) {
  return createHash("sha256").update(JSON.stringify(parts)).digest("hex").slice(0, 6);
}

/** A fingerprint of every file under the given folders (names and contents), so a changed page changes the plan. */
export function folderFingerprint(...dirs) {
  const hash = createHash("sha256");
  const walk = (dir) => {
    if (!existsSync(dir)) return;
    for (const entry of readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : 1))) {
      const path = join(dir, entry.name);
      if (entry.isDirectory()) walk(path);
      else hash.update(path).update(readFileSync(path));
    }
  };
  dirs.forEach(walk);
  return hash.digest("hex");
}

/** Reads --approve <code> from an argument list. A bare --yes is not approval. */
export function readApproval(argv) {
  const at = argv.indexOf("--approve");
  return { code: at >= 0 ? String(argv[at + 1] ?? "") : "", bareYes: argv.includes("--yes") };
}

/** "plan" (show the plan, change nothing), "go" (the code matches this plan), or { stop } with the reason. */
export function approvalState(argv, expectedCode) {
  const { code, bareYes } = readApproval(argv);
  if (!code && argv.includes("--approve")) return { stop: `--approve needs the approval code printed with the plan: --approve <code>. An empty or missing code is not approval. Nothing was changed.` };
  if (!code) {
    return bareYes
      ? { stop: `--yes is not enough any more. Show the site's owner the plan, and run again with  --approve <code>  using the "Approval code" printed with that plan, after they have replied with it.` }
      : "plan";
  }
  if (code !== expectedCode) return { stop: `the approval code ${code} is not the code of the plan above (${expectedCode}). The plan changed since it was shown, or the code is wrong. Nothing was changed. Show the owner this plan and ask again.` };
  return "go";
}
