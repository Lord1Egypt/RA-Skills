import { createClient, safeMessage } from "./client.mjs";
import { validate, config } from "./schema.mjs";
import { randomUUID } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { accessSync, constants } from "node:fs";
const [action, ...args] = process.argv.slice(2);
const noInput = [
  "login",
  "logout",
  "status",
  "capabilities",
  "doctor",
  "examples",
  config.list,
];
const commands = [...noInput, "validate", ...Object.keys(config.inputs)];
let data = {};
const print = (v) => console.log(JSON.stringify(v));
function check(ok, msg) {
  if (!ok) throw new Error(msg);
}
function input() {
  if (action === "login" && args.length) {
    check(
      args.length === 2 && args[1],
      "Choose --profile NAME or --scopes a,b",
    );
    if (args[0] === "--profile" && Object.hasOwn(config.profiles, args[1]))
      return { profile: args[1] };
    if (args[0] === "--scopes") {
      const scopes = args[1].split(",");
      check(
        scopes.every((s) => config.scopes.includes(s)) &&
          new Set(scopes).size === scopes.length,
        "Unknown or duplicate scopes",
      );
      return { scopes };
    }
    throw Error(
      "Unknown profile. Choose " + Object.keys(config.profiles).join(", "),
    );
  }
  if (noInput.includes(action)) {
    check(!args.length, "No arguments expected");
    return {};
  }
  if (!args.length || args[0] === "--file") {
    check(!args.length || args.length === 2, "Use --file PATH");
    check(
      args.length || !process.stdin.isTTY,
      "Provide JSON on stdin or --file PATH",
    );
    const raw = readFileSync(args[1] ?? 0, "utf8");
    check(Buffer.byteLength(raw) < 131072, "Input too large");
    try {
      return JSON.parse(raw);
    } catch {
      throw Error("Expected one JSON object");
    }
  }
  const obj = {};
  for (let i = 0; i < args.length; i += 2) {
    const flag = args[i].slice(2);
    check(
      ["--id", "--days", "--offset"].includes(args[i]) &&
        args[i + 1] &&
        !Object.hasOwn(obj, flag),
      "Use --id, --days, --offset or a JSON file",
    );
    obj[flag] = flag === "id" ? args[i + 1] : Number(args[i + 1]);
  }
  return obj;
}
async function main() {
  if (!action || action === "--help")
    return print({
      commands,
      profiles: config.profiles,
      scopes: config.scopes,
      usage:
        "JSON on stdin, --file PATH, or --id ID [--days N]. See references/commands.md",
    });
  check(commands.includes(action), "Unknown command. See --help");
  let profile;
  if (action !== "login" && args[0] === "--profile") {
    profile = args[1];
    check(Object.hasOwn(config.profiles, profile), "Unknown task profile");
    args.splice(0, 2);
  }
  data = input();
  if (action === "examples")
    return print(
      readdirSync(new URL("../examples/", import.meta.url))
        .filter((x) => x.endsWith(".json"))
        .sort(),
    );
  if (action === "doctor") {
    const mac = process.platform === "darwin";
    const has = (path) => {
      try {
        accessSync(path, constants.X_OK);
        return true;
      } catch {
        return false;
      }
    };
    const checks = {
      node18: Number(process.versions.node.split(".")[0]) >= 18,
      desktop: ["darwin", "linux"].includes(process.platform),
      browserLauncher: has(mac ? "/usr/bin/open" : "/usr/bin/xdg-open"),
      credentialTool: has(mac ? "/usr/bin/security" : "/usr/bin/secret-tool"),
    };
    return print({
      checks,
      toolsFound: Object.values(checks).every(Boolean),
      note: "Only executable availability checked. Login requires a desktop browser and unlocked credential store.",
    });
  }
  if (!noInput.includes(action)) {
    if (action === "create_site" && data) data.requestId ??= randomUUID();
    validate(action, data);
    if (action === "validate") return print({ valid: true, local: true });
  }
  try {
    const client = createClient(config);
    const result = await client(
      action === "list_page" ? config.list : action,
      data,
      profile,
    );
    print(result);
  } catch (e) {
    throw Error(safeMessage(e));
  }
}
main().catch((e) => {
  console.error(
    JSON.stringify({
      error: e.code ? "Cannot read input or bundled file" : e.message,
      requestId:
        action === "create_site" && /^[0-9a-f-]{36}$/i.test(data?.requestId)
          ? data.requestId
          : undefined,
    }),
  );
  process.exitCode = 1;
});
