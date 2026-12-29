#!/usr/bin/env node

// Prepare a second key for a player: the key, its signed consent, and the command to register it.
//
//   node delegate-key.mjs --player-id 1-42                       A play-only key (permission 1)
//   node delegate-key.mjs --player-id 1-42 --permissions 6291456 Mine and refine submissions
//
// From the repo root, scripts/delegate-key.sh wraps this and installs the one dependency.
//
// Nothing is sent. It makes a key file (0600) if there is none, reads the chain id and the key's
// proof nonce from the chain, signs the consent text the chain checks, and prints one JSON object
// with the `address-register` command. Registering is a Tier 2 action: your operator approves it,
// and a key that already belongs to the player signs it. The recovery phrase is never printed.

import { chmod, mkdir, readFile, writeFile } from "node:fs/promises";
import { realpathSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const API = process.env.STRUCTS_LCD || "https://public.testnet.structs.network";
const HELP = `Prepare a second key for a player. Sends nothing.

  --player-id ID        The player the key will act for (1-N). Required.
  --permissions BITS    What the key may do. Default 1: every fleet, planet and struct action,
                        trashing structs included. It cannot spend or submit proofs.
  --key-file PATH       Where the new key's recovery phrase is kept
                        (default ~/.structs/agent-keys/delegate-<player-id>.mnemonic).
                        An existing file is reused. Never point this at a key someone sent you.
  --reactor-api URL     Chain REST API (default ${API}; STRUCTS_LCD changes it)

Permission numbers: https://structs.ai/skills/structs-permissions/SKILL.md`;

const fail = (error, more = {}) => { console.log(JSON.stringify({ success: false, error, ...more }, null, 2)); process.exit(1); };
const quote = (s) => (/^[\w@%+=:,./~-]+$/.test(s) ? s : `'${s.replace(/'/g, `'\\''`)}'`);
const hex = (bytes) => Buffer.from(bytes).toString("hex");

/** The text a new key signs to join a player (structsd types/address_proof.go, AddressRegisterProofInput). */
export const proofText = (chainId, playerId, address, nonce) => `CHAIN${chainId}|REGISTERADDRESSPLAYER${playerId}ADDRESS${address}NONCE${nonce}`;

function options(argv) {
  const known = new Set(["player-id", "permissions", "key-file", "reactor-api"]), out = {};
  for (let i = 0; i < argv.length; i++) {
    const name = argv[i].replace(/^--/, "");
    if (name === "help" || argv[i] === "-h") { console.log(HELP); process.exit(0); }
    if (!argv[i].startsWith("--") || !known.has(name)) fail(`Unknown option ${argv[i]}`, { hint: "Run with --help." });
    if (argv[i + 1] === undefined) fail(`${argv[i]} needs a value`);
    out[name] = argv[++i];
  }
  return out;
}

async function get(api, path) {
  let r;
  try { r = await fetch(api + path, { signal: AbortSignal.timeout(20_000) }); } catch { fail(`Could not reach ${api}. Nothing was changed.`); }
  const body = await r.json().catch(() => null);
  return { ok: r.ok && !!body, status: r.status, body };
}

async function main() {
  const o = options(process.argv.slice(2));
  const playerId = o["player-id"], bits = o.permissions ?? "1", api = (o["reactor-api"] ?? API).replace(/\/+$/, "");
  if (!/^1-\d+$/.test(playerId ?? "")) fail("--player-id must be a player ID such as 1-42", { hint: "Run with --help." });
  if (!/^\d+$/.test(bits) || Number(bits) < 1 || Number(bits) > 33554431) fail("--permissions must be a number from 1 to 33554431");

  let lib;
  try { const [p, c] = await Promise.all([import("@cosmjs/proto-signing"), import("@cosmjs/crypto")]); lib = { ...p, ...c }; }
  catch { fail("The signing library is not installed.", { fix: `npm ci --prefix ${quote(dirname(fileURLToPath(import.meta.url)))}`, hint: "Or run scripts/delegate-key.sh from the repo root, which installs it." }); }

  const [node, player] = await Promise.all([get(api, "/cosmos/base/tendermint/v1beta1/node_info"), get(api, `/structs/player/${playerId}`)]);
  const chainId = node.body?.default_node_info?.network;
  if (!chainId) fail("The chain did not say which network it is. Nothing was changed.");
  if (!player.ok) fail(`The chain has no player ${playerId}.`, { hint: "Check the ID. Nothing was changed." });

  const keyFile = o["key-file"] ?? join(homedir(), ".structs", "agent-keys", `delegate-${playerId}.mnemonic`);
  let phrase, made = false;
  try { phrase = (await readFile(keyFile, "utf8")).trim(); }
  catch (e) {
    if (e.code !== "ENOENT") fail(`Could not read ${keyFile}: ${e.code}`);
    phrase = (await lib.DirectSecp256k1HdWallet.generate(24, { prefix: "structs" })).mnemonic;
    await mkdir(dirname(keyFile), { recursive: true, mode: 0o700 });
    await writeFile(keyFile, phrase, { mode: 0o600, flag: "wx" }); // no newline: `structsd keys add --source` rejects one
    await chmod(keyFile, 0o600);
    made = true;
  }
  let key;
  try { [key] = await (await lib.DirectSecp256k1HdWallet.fromMnemonic(phrase, { prefix: "structs" })).getAccountsWithPrivkeys(); }
  catch { fail(`${keyFile} does not hold a valid recovery phrase.`); }

  // A registered key answers with its player; one the chain has never seen has nonce 0.
  const seen = await get(api, `/structs/address/${key.address}`);
  if (!seen.ok && seen.status !== 404 && seen.body?.code !== 5) fail("Could not read this key's proof nonce, so the proof might be stale. Try again.");
  const owner = seen.body?.playerId;
  if (owner && owner !== "1-0") fail(`This key already belongs to player ${owner}.`, { address: key.address, key_file: keyFile, hint: "Use another --key-file for a new key, or change its permissions with permission-set-on-address." });
  const nonce = seen.body?.proofNonce ?? "0";

  const text = proofText(chainId, playerId, key.address, nonce);
  const signature = await lib.Secp256k1.createSignature(lib.sha256(new TextEncoder().encode(text)), key.privkey);
  const proof = hex(signature.toFixedLength()).slice(0, 128), pubkey = hex(key.pubkey);
  console.log(JSON.stringify({
    success: true, status: "prepared", sent: false,
    player_id: playerId, address: key.address, permissions: Number(bits), chain_id: chainId, proof_nonce: nonce,
    key_file: keyFile, key_file_created: made, signed_text: text,
    register: `structsd tx structs address-register --from [a-key-of-${playerId}] --gas auto --gas-adjustment 1.5 -- ${playerId} ${key.address} ${pubkey} ${proof} ${bits}`,
    check: `structsd query structs address ${key.address}`,
    use: `structsd keys add delegate --recover --source ${quote(keyFile)}`,
    undo: `structsd tx structs address-revoke --from [a-key-of-${playerId}] --gas auto --gas-adjustment 1.5 -- ${key.address}`,
    note: "Nothing was sent. Get your operator's yes, then run `register` with a key that already belongs to the player. Any Alpha on the new address moves to the player's vault.",
  }, null, 2));
}

// Compared by real path: the script may be reached through a linked folder (macOS's /tmp is one).
if (process.argv[1] && fileURLToPath(import.meta.url) === realpathSync(process.argv[1])) await main();
