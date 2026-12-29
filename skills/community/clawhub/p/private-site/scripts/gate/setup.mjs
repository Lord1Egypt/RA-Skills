#!/usr/bin/env node
// Sets up the private site from site.config.json:
//   1. checks the config and that you are signed in to Cloudflare
//   2. creates the Cloudflare Access application (the sign-in wall) FIRST, so the address is never open
//   3. writes wrangler.jsonc and deploys the Worker to your hostname
//   4. checks that a signed-out visitor is sent to the sign-in page
//
//   npm run check            show the plan, change nothing
//   npm run setup            the same: show the plan, change nothing
//   npm run setup -- --approve <code>
//                            do it: the code is printed with the plan; the site's owner replies with it after seeing
//                            that plan. A bare --yes is refused, and so is a code from an older plan.
import { execFile } from "node:child_process";
import { writeFile } from "node:fs/promises";
import { promisify } from "node:util";
import { loadConfig, accessApplication, wranglerConfig, zoneCandidates, parseCf, probe, explain, localWrangler, approvalState, folderFingerprint, planCode } from "./lib.mjs";

const run = promisify(execFile);
const argv = process.argv.slice(2);
// Plan only unless the approval code below matched this exact plan. Never decided by whether the word --approve is present.
let planOnly = true;
const say = (line = "") => console.log(line);
const step = (n, text) => say(`\n${n}. ${text}`);
function stop(message) {
  console.error(`\nStopped: ${message}`);
  process.exit(1);
}
async function cf(args) {
  const { stdout } = await run("cf", args, { maxBuffer: 32 * 1024 * 1024 });
  return parseCf(stdout);
}

// ---- 1. config and sign-in ----
step(1, "Reading site.config.json");
const loaded = await loadConfig();
if (loaded.problems) stop(`fix these in site.config.json, then run this again:\n  - ${loaded.problems.join("\n  - ")}`);
const config = loaded.config;
say(`   Site:     https://${config.hostname}`);
say(`   Allowed:  ${[...config.allowedEmails, ...config.allowedEmailDomains.map((d) => `anyone @${d}`)].join(", ")}`);
say(`   Stay signed in for: ${config.sessionDuration}`);

try {
  await run("cf", ["--version"]);
} catch {
  stop(`the Cloudflare CLI ("cf") is not installed. Install it with:  npm install -g cf   then sign in with:  cf auth login`);
}
try {
  await run("cf", ["auth", "whoami"]);
} catch {
  stop(`you are not signed in to Cloudflare. Run:  cf auth login   then run this again.`);
}
// Wrangler deploys the Worker. Only the copy installed here by `npm ci`, at the pinned version.
const wranglerTool = localWrangler();
if (wranglerTool.problem) stop(wranglerTool.problem);
say(`   Deploy tool: Wrangler ${wranglerTool.version} (installed in this folder)`);

// The hostname must be on a domain in this account.
let zone = null;
for (const name of zoneCandidates(config.hostname)) {
  const found = await cf(["zones", "list", "--name", name]).catch(() => []);
  if (Array.isArray(found) && found.length) {
    zone = found[0].name;
    break;
  }
}
if (!zone) stop(`no domain in your Cloudflare account matches "${config.hostname}". Add the domain to Cloudflare first, or fix "hostname" in site.config.json.`);
say(`   Domain:   ${zone} (found in your Cloudflare account)`);
const depth = config.hostname.split(".").length - zone.split(".").length;
if (depth > 1) say(`   Warning:  "${config.hostname}" is ${depth} levels below ${zone}. Cloudflare's free certificate covers one level only, so this may show an SSL error. A name like "${config.hostname.split(".").slice(0, depth).join("-")}.${zone}" avoids that.`);

// Zero Trust must exist: it provides the sign-in page.
let teamDomain;
try {
  teamDomain = (await cf(["zero-trust", "organization", "get"])).auth_domain;
} catch {
  teamDomain = null;
}
if (!teamDomain) stop(`Cloudflare Zero Trust is not set up on this account yet. Open https://one.dash.cloudflare.com , pick a team name (the free plan is enough), then run this again.`);
say(`   Sign-in page: https://${teamDomain}`);

// ---- 2. the sign-in wall ----
step(2, "Cloudflare Access application (the sign-in wall)");
const wanted = accessApplication(config);
const existing = (await cf(["zero-trust", "access", "applications", "list", "--domain", config.hostname, "--exact"]).catch(() => [])).find?.((app) => app.domain === config.hostname);
let aud = existing?.aud;
// The approval code belongs to this exact plan. It is checked here, before anything is created.
const code = planCode("setup", config, zone, teamDomain, existing?.name ?? null, wranglerTool.version, folderFingerprint("public", "src"));
if (!argv.includes("--check")) {
  const state = approvalState(argv, code);
  if (state.stop) stop(state.stop);
  planOnly = state !== "go";
}
if (existing) {
  say(`   Already exists: "${existing.name}". Using it as it is.`);
  say(`   Note: this script does not change who an existing application lets in. The Worker still only serves the people in site.config.json; to change the sign-in wall itself, edit the application in Zero Trust > Access > Applications.`);
} else if (planOnly) {
  say(`   Would create "${wanted.name}" allowing only the people above.`);
} else {
  const created = await cf(["zero-trust", "access", "applications", "create", "--body", JSON.stringify(wanted)]).catch((error) => stop(`Cloudflare refused to create the Access application. Nothing was deployed.\n${String(error.stderr || error.message).trim().split("\n").slice(-6).join("\n")}`));
  aud = created.aud;
  if (!aud) stop(`the Access application was created but Cloudflare returned no audience tag. Nothing was deployed. Open Zero Trust > Access > Applications, find "${wanted.name}", and run this again.`);
  say(`   Created "${wanted.name}".`);
}

// ---- 3. deploy ----
step(3, "Worker");
if (planOnly) {
  say(`   Would write wrangler.jsonc and deploy "${config.name}" to ${config.hostname} (workers.dev address and preview links off).`);
  say(`   Approval code: ${code}`);
  say(`\nNothing was changed. After the site's owner has seen this plan and replies with the approval code, run  npm run setup -- --approve ${code}  to do it.`);
  process.exit(0);
}
const wrangler = wranglerConfig(config, { teamDomain, aud, compatibilityDate: new Date().toISOString().slice(0, 10) });
await writeFile("wrangler.jsonc", `// Written by "npm run setup" from site.config.json. Edit that file, then run npm run check.\n${JSON.stringify(wrangler, null, 2)}\n`);
say(`   Wrote wrangler.jsonc`);
try {
  const { stdout } = await run(process.execPath, [wranglerTool.bin, "deploy"], { maxBuffer: 32 * 1024 * 1024 });
  say(`   ${stdout.trim().split("\n").filter((l) => /Deployed|custom domain|Version ID/.test(l)).map((l) => l.trim()).join("\n   ")}`);
} catch (error) {
  const text = String(error.stderr || error.stdout || error.message);
  if (/not authenticated|login|CLOUDFLARE_API_TOKEN/i.test(text)) stop(`Wrangler (the deploy tool) is not signed in. The site's owner runs:  npm run wrangler -- login   then run this again. The sign-in wall already exists, so the address is not open.`);
  stop(`the deploy failed. The sign-in wall already exists, so the address is not open.\n${text.trim().split("\n").slice(-8).join("\n")}`);
}

// ---- 4. prove it is closed ----
step(4, "Checking that a signed-out visitor is stopped");
let closed = false;
let last = "";
for (let attempt = 0; attempt < 24 && !closed; attempt++) {
  if (attempt) await new Promise((r) => setTimeout(r, 5000));
  const result = await probe(`https://${config.hostname}/`);
  last = result.status ? `${result.status} ${result.location.split("?")[0]}` : explain(result);
  closed = result.status === 302 && result.location.startsWith(`https://${teamDomain}/`);
}
if (closed) {
  say(`   Yes: https://${config.hostname} sends signed-out visitors to your sign-in page.`);
  say(`\nDone. Open https://${config.hostname} and sign in with an allowed email.`);
  say(`If your browser says the site cannot be found, that is this computer remembering the moment before the address existed. It clears by itself within a few minutes (or try from your phone).`);
} else {
  say(`   Could not confirm yet (${last}). A new hostname can take a few minutes. Check again with:  npm run doctor`);
  process.exitCode = 2;
}
