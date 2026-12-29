#!/usr/bin/env node
import { randomUUID } from "node:crypto";
import { access, mkdir, open, readFile, rename, rm, writeFile } from "node:fs/promises";
import { constants } from "node:fs";
import { homedir } from "node:os";
import path from "node:path";
import { parseArgs } from "node:util";

const guide = "https://pagebirdy.com/integrations/pagebirdy";
const usage = `PageBirdy guest CLI. See ${guide}

  capabilities
  publish FILE (--public | --random-password | --password-stdin)
  status ID
  access ID (--public | --random-password | --password-stdin)
  replace ID FILE
  revoke ID
  feedback    Read {"body":"...","replyEmail":null,"lang":"optional"} from stdin

Add --origin URL to use an alternate PageBirdy site.`;
const commands = new Map([
  ["capabilities", 0], ["publish", 1], ["status", 1], ["access", 1],
  ["replace", 2], ["revoke", 1], ["feedback", 0],
]);
const shareId = /^[0-9A-HJKMNP-TV-Z]{12}$/;
const passwordPattern = /^[a-z0-9]{4}$/i;

async function stdin() {
  const chunks = [];
  let size = 0;
  for await (const chunk of process.stdin) {
    size += chunk.length;
    if (size > 16_384) throw new Error("Input exceeds 16 KiB.");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}

async function fileArgs(file, maxBytes) {
  const filename = path.basename(file);
  if (!/\.(?:html?|md)$/i.test(filename)) throw new Error("Choose an HTML or Markdown file.");
  const input = await open(file);
  try {
    const info = await input.stat();
    if (!info.isFile() || !info.size || info.size > maxBytes) throw new Error(`File must be between 1 and ${maxBytes} bytes.`);
    const bytes = Buffer.alloc(info.size);
    const { bytesRead } = await input.read(bytes, { position: 0 });
    if (bytesRead !== info.size || (await input.stat()).size !== info.size) throw new Error("The file changed during reading.");
    return { filename, base64: bytes.toString("base64") };
  } finally {
    await input.close();
  }
}

async function main() {
  const { values, positionals: [command, ...args] } = parseArgs({
    allowPositionals: true,
    options: {
      help: { type: "boolean", short: "h" },
      origin: { type: "string", default: "https://pagebirdy.com" },
      public: { type: "boolean" },
      "random-password": { type: "boolean" },
      "password-stdin": { type: "boolean" },
    },
  });
  if (values.help || command === undefined) return console.log(usage);
  if (commands.get(command) !== args.length) throw new Error("Invalid command or arguments. Run with --help.");
  const origin = new URL(values.origin);
  const loopback = ["localhost", "127.0.0.1", "[::1]"].includes(origin.hostname);
  if (origin.username || origin.password || origin.href !== origin.origin + "/" ||
      !(origin.protocol === "https:" || (loopback && origin.protocol === "http:"))) {
    throw new Error("Use the HTTPS origin of your PageBirdy site.");
  }
  const choices = ["public", "random-password", "password-stdin"].filter(flag => values[flag]);
  const needsAccess = command === "publish" || command === "access";
  if (choices.length !== Number(needsAccess)) throw new Error("Choose exactly one access option for publish or access.");
  let password = null;
  if (values["random-password"]) password = "random";
  if (values["password-stdin"]) {
    password = (await stdin()).trim();
    if (!passwordPattern.test(password)) throw new Error("Use four letters or digits for the password.");
  }

  const call = async (name, args = {}) => {
    let response, message;
    try {
      response = await fetch(new URL("/mcp", origin), {
        method: "POST",
        redirect: "error",
        signal: AbortSignal.timeout(30_000),
        headers: {
          accept: "application/json, text/event-stream",
          "content-type": "application/json",
          "mcp-protocol-version": "2025-06-18",
        },
        body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/call", params: { name: "pagebirdy_" + name, arguments: args } }),
      });
      message = await response.json();
    } catch {
      throw new Error("No usable response from PageBirdy. Check whether the operation succeeded before retrying.");
    }
    const result = message.result;
    if (!response.ok || message.error || !result?.structuredContent || result.isError) {
      const code = result?.structuredContent?.error;
      throw new Error(/^[a-z_]+$/.test(code ?? "") ? code : `PageBirdy rejected ${name} (HTTP ${response.status}).`);
    }
    return result.structuredContent;
  };
  const maxFileBytes = async () => {
    const { maxBytes } = await call("capabilities");
    if (!Number.isSafeInteger(maxBytes) || maxBytes <= 0) throw new Error("PageBirdy did not return a usable file limit.");
    return maxBytes;
  };

  const config = process.env.XDG_CONFIG_HOME;
  const store = path.join(config && path.isAbsolute(config) ? config : path.join(homedir(), ".config"),
    "pagebirdy", "cli-links", encodeURIComponent(origin.origin));
  const credentialPath = id => path.join(store, id + ".json");
  let output;
  if (command === "capabilities") {
    output = await call("capabilities");
  } else if (command === "feedback") {
    let input;
    try { input = JSON.parse(await stdin()); } catch { throw new Error("Provide feedback as a JSON object on stdin."); }
    if (!input || typeof input.body !== "string") throw new Error("Provide feedback text in body.");
    const { body, replyEmail, lang } = input;
    if (replyEmail !== null && typeof replyEmail !== "string") {
      throw new Error("Choose whether to leave an email. Provide replyEmail as an address or null.");
    }
    output = await call("feedback", {body, replyEmail, lang});
  } else if (command === "publish") {
    const file = await fileArgs(args[0], await maxFileBytes());
    await mkdir(store, { mode: 0o700, recursive: true });
    await access(store, constants.W_OK);
    const { deleteToken, ...published } = await call("publish", { ...file, ...(password && {password}) });
    if (!shareId.test(published.id ?? "") || !deleteToken) throw new Error("The service did not return a usable management credential.");
    const staging = credentialPath(published.id) + "." + randomUUID();
    try {
      await writeFile(staging, JSON.stringify({ deleteToken }), { mode: 0o600, flag: "wx" });
      await rename(staging, credentialPath(published.id));
    } catch {
      throw new Error(`Published at ${published.url}, but could not save the management credential. Check this link before trying again.`);
    } finally {
      await rm(staging, { force: true }).catch(() => {});
    }
    output = published;
  } else {
    const [id, file] = args;
    if (!shareId.test(id)) throw new Error("Provide a PageBirdy link ID.");
    let credential;
    try { credential = JSON.parse(await readFile(credentialPath(id), "utf8")); }
    catch { throw new Error("The CLI has no saved management credential for this link on this site."); }
    const identity = { id, deleteToken: credential.deleteToken };
    if (command === "status") output = await call("link_status", identity);
    if (command === "access") output = await call("set_access", {...identity, password});
    if (command === "replace") output = await call("replace_file", {...identity, ...await fileArgs(file, await maxFileBytes())});
    if (command === "revoke") output = await call("revoke", identity);
  }
  console.log(JSON.stringify(output, null, 2));
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});
