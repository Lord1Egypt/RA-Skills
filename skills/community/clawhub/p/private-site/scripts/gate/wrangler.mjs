#!/usr/bin/env node
// Runs the Wrangler installed in this folder (the exact version in package.json / package-lock.json).
// It never downloads Wrangler. Publishing and deleting show what they would do and change nothing
// unless --approve <code> is given. The code is printed with the plan and belongs to that exact plan: the owner of
// the site replies with it after seeing the plan; a bare --yes is refused, and a stale code is refused.
//
//   npm run deploy                          show what would be published, with its approval code; change nothing
//   npm run deploy -- --approve <code>      publish public/ and the Worker to the site's hostname
//   npm run teardown                        show exactly what would be deleted, with its code; change nothing
//   npm run teardown -- --approve <code>    delete the Worker and its hostname (the Access application stays)
//   npm run wrangler -- login | logout | whoami | --version
//   npm run dev                    run the Worker on this computer only
import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { approvalState, folderFingerprint, localWrangler, planCode } from "./lib.mjs";

const [command, ...rest] = process.argv.slice(2);
const args = rest.filter((a, i) => a !== "--yes" && a !== "--approve" && rest[i - 1] !== "--approve");
const say = (line = "") => console.log(line);
function stop(message) {
  console.error(`Stopped: ${message}`);
  process.exit(1);
}

function siteFromWranglerConfig() {
  if (!existsSync("wrangler.jsonc")) stop(`there is no wrangler.jsonc yet, so there is no site to act on. Run  npm run check  first.`);
  const config = JSON.parse(readFileSync("wrangler.jsonc", "utf8").replace(/^\s*\/\/.*$/gm, ""));
  return { name: config.name, hostnames: (config.routes ?? []).map((r) => r.pattern) };
}

function countFiles(dir) {
  if (!existsSync(dir)) return 0;
  return readdirSync(dir, { withFileTypes: true }).reduce((n, e) => n + (e.isDirectory() ? countFiles(join(dir, e.name)) : 1), 0);
}

const PASS_THROUGH = new Set(["login", "logout", "whoami", "--version"]);
let wranglerArgs;
if (command === "deploy") {
  const site = siteFromWranglerConfig();
  say(`Plan: publish to https://${site.hostnames.join(", https://")}`);
  say(`   Worker "${site.name}" (src/worker.js) and the ${countFiles("public")} files in public/ replace what is live now.`);
  say(`   The Access application, its policy and the Worker's allow-list are not changed by this.`);
  const code = planCode("deploy", site, folderFingerprint("public", "src"));
  say(`   Approval code: ${code}`);
  const state = approvalState(rest, code);
  if (state.stop) stop(state.stop);
  if (state === "plan") {
    say(`\nNothing was changed. After the site's owner has seen this plan and replies with the approval code, run  npm run deploy -- --approve ${code}  to publish.`);
    process.exit(0);
  }
  wranglerArgs = ["deploy"];
} else if (command === "delete") {
  const site = siteFromWranglerConfig();
  say(`Plan: delete the Worker "${site.name}" from your Cloudflare account.`);
  say(`   This takes https://${site.hostnames.join(", https://")} offline and removes its DNS name. There is no undo.`);
  say(`   Not deleted: the Cloudflare Access application for that hostname (you delete it in Zero Trust > Access > Applications), and the files in this folder.`);
  const code = planCode("delete", site);
  say(`   Approval code: ${code}`);
  const state = approvalState(rest, code);
  if (state.stop) stop(state.stop);
  if (state === "plan") {
    say(`\nNothing was changed. After the site's owner has seen this exact plan and replies with the approval code, run  npm run teardown -- --approve ${code}  to delete it.`);
    process.exit(0);
  }
  wranglerArgs = ["delete", "--name", site.name];
} else if (command === "secret") {
  // Not done by these scripts: secrets change the live Worker and are outside what this tool is for (publish and take down a
  // site). The owner does it in their own terminal, with the Wrangler installed in this folder, typing the value at its hidden prompt.
  stop(`these scripts do not set, list, change or delete Worker secrets. The site's owner does that in their own terminal, from this folder:  node node_modules/wrangler/bin/wrangler.js secret put NAME  (Wrangler asks for the value at a hidden prompt; never put it in a command, a file or a chat).`);
} else if (command === "dev") {
  // Local only. An allowlist, not a block-list: any other option (--remote, --remote=true, --env, ...) is refused, because
  // some of them would run the Worker or its bindings on Cloudflare.
  const ok = args.length === 0 || (args.length === 1 && /^--port=\d{2,5}$/.test(args[0])) || (args.length === 2 && args[0] === "--port" && /^\d{2,5}$/.test(args[1]));
  if (!ok) stop(`dev runs the Worker on this computer only, so it takes no options except  --port <number>. Anything else could run it on Cloudflare, so it is not available here.`);
  wranglerArgs = ["dev", ...args];
} else if (PASS_THROUGH.has(command)) {
  if (args.length > 0) stop(`${command} takes no options here.`);
  wranglerArgs = [command];
} else {
  stop(`use  npm run deploy  or  npm run teardown  (both show a plan first), or  npm run wrangler -- login | logout | whoami | --version.`);
}

const wrangler = localWrangler();
if (wrangler.problem) stop(wrangler.problem);
const result = spawnSync(process.execPath, [wrangler.bin, ...wranglerArgs], { stdio: "inherit" });
process.exit(result.status ?? 1);
