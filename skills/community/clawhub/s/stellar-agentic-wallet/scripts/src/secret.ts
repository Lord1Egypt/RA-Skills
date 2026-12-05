/**
 * Secret handling — file-based loader with guardrails.
 *
 * Rules enforced here:
 *   1. An explicit file or CLI identity selects exactly that source.
 *   2. The value must match the Stellar strkey pattern (S... 56 chars).
 *   3. We install a stdout/stderr wrapper that replaces any accidental
 *      occurrence of the secret with [REDACTED].
 *   4. No module-level storage — loadSecretFromFile returns the value and
 *      the caller holds it in a local binding only.
 */

import * as fs from "node:fs";
import * as nodePath from "node:path";
import { execFileSync } from "node:child_process";
import * as os from "node:os";

const REDACTED = "[REDACTED:signing-key]";

const STELLAR_SECRET_RE = /^S[A-Z0-9]{55}$/;

/**
 * Env var names that may hold a Stellar secret key. Checked in order;
 * first one that matches the strkey format wins.
 *
 * The canonical name is STELLAR_SECRET. The others are accepted for
 * compatibility with older setups — loadSecretFromFile reports which
 * name was used so callers (e.g. onboard) can offer a migration hint.
 */
export const PREFERRED_SECRET_ENV_KEY = "STELLAR_SECRET";
export const SECRET_ENV_KEYS = [
  "STELLAR_SECRET",
  "STELLAR_SECRET_KEY",
  "STELLAR_PRIVATE_KEY",
  "STELLAR_PRIVATE",
] as const;
export type SecretEnvKey = (typeof SECRET_ENV_KEYS)[number];

export interface SecretSource {
  /** Absolute path where the secret was found. */
  path: string;
  /** "file" = one-secret-per-line file; "env" = dotenv-format KEY=VALUE; "identity" = Stellar CLI identity. */
  kind: "file" | "env" | "identity";
  /** Which env key matched. Only set for kind === "env". */
  envKey?: SecretEnvKey;
  /** Stellar CLI identity name. Only set for kind === "identity". */
  identity?: string;
}

interface DotEnvHit {
  value: string;
  key: SecretEnvKey;
}

function parseWalletEnv(raw: string): DotEnvHit | undefined {
  const vars = new Map<string, string>();
  for (const line of raw.split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const m = trimmed.match(/^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)/);
    if (m && SECRET_ENV_KEYS.includes(m[1] as SecretEnvKey)) {
      const val = m[2].trim().replace(/^['"]|['"]$/g, "");
      vars.set(m[1], val);
    }
  }
  for (const key of SECRET_ENV_KEYS) {
    const val = vars.get(key);
    if (val && STELLAR_SECRET_RE.test(val)) {
      return { value: val, key };
    }
  }
  return undefined;
}

export function loadSecretFromFile(path: string): string {
  // A caller of this API passed the path itself, which is the same
  // authorisation --secret-file carries.
  return loadSecretWithSource(path).secret;
}

export function loadSecretFromBase(base: {
  secretFile: string;
  identity?: string;
}): string {
  return loadSecretWithSourceFromBase(base).secret;
}

export function loadSecretWithSourceFromBase(base: {
  secretFile: string;
  secretFileExplicit?: boolean;
  identity?: string;
}): { secret: string; source: SecretSource } {
  if (base.identity) return loadSecretFromIdentity(base.identity);
  if (base.secretFileExplicit) return loadSecretWithSource(base.secretFile);
  let firstError: any;
  for (const candidate of secretFileCandidates(base.secretFile)) {
    try {
      const loaded = loadSecretWithSource(candidate);
      if (candidate !== base.secretFile) {
        console.error(
          `ℹ️  No ${base.secretFile} here; using the wallet at ${candidate}.\n` +
            "   Confirm the public key before funding.",
        );
      }
      return loaded;
    } catch (err: any) {
      // Move on ONLY when the file is genuinely absent. An unreadable file
      // (EACCES, a permission-denied parent directory) must surface as
      // itself: quietly signing with a different wallet than the one the user
      // has in that directory is a worse outcome than failing.
      if (err?.code !== "ENOENT") throw err;
      firstError ??= err;
    }
  }
  throw firstError;
}

/** Unnamed wallet commands try only the working directory and the dedicated wallet location. */
export function secretFileCandidates(secretFile: string): string[] {
  return [...new Set([secretFile, ownedSecretPath()])];
}

export function ownedSecretPath(): string {
  return nodePath.join(os.homedir(), ".stellar-agent-wallet", ".stellar-secret");
}

export function loadSecretFromIdentity(
  identity: string,
): { secret: string; source: SecretSource } {
  let raw: string;
  try {
    raw = execFileSync("stellar", ["keys", "secret", identity], {
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
  } catch {
    throw new Error(
      `Could not read Stellar CLI identity "${identity}". ` +
        `Check it with: stellar keys public-key ${identity}`,
    );
  }

  const line = raw
    .split(/\r?\n/)
    .map((l) => l.trim())
    .find((l) => l.length > 0 && !l.startsWith("#"));
  if (!line || !STELLAR_SECRET_RE.test(line)) {
    throw new Error(
      `Stellar CLI identity "${identity}" did not return a valid Stellar secret key.`,
    );
  }

  installRedactor();
  const configHome =
    process.env.XDG_CONFIG_HOME ?? nodePath.join(os.homedir(), ".config");
  return {
    secret: line,
    source: {
      path: nodePath.join(configHome, "stellar", "identity", `${identity}.toml`),
      kind: "identity",
      identity,
    },
  };
}

/**
 * Print a one-line reminder that the loaded key is sitting in plaintext,
 * with a pointer to the safer alternative.
 *
 * Both supported non-identity sources — a `.stellar-secret` file and a
 * `STELLAR_SECRET`-style dotenv entry — are unencrypted: whoever reads
 * the file owns the wallet. That is a deliberate trade-off for an agent
 * skill, but it should never be invisible at runtime, so every process
 * that loads such a key says so once on stderr.
 *
 * `--identity <name>` delegates to Stellar CLI key management instead
 * and does not warn.
 */
let plaintextNotePrinted = false;

function notePlaintextSecret(source: SecretSource): void {
  if (source.kind === "identity") return;
  if (plaintextNotePrinted) return;
  plaintextNotePrinted = true;

  const what =
    source.kind === "env"
      ? `${source.envKey ?? "STELLAR_SECRET"} in ${source.path}`
      : source.path;
  console.error(
    `⚠️  Signing key loaded from ${what} (plaintext — anyone who reads it can spend this wallet).`,
  );
  console.error(
    "   Safer: keep it in Stellar CLI key management and pass --identity <name>.",
  );
}

/**
 * Like loadSecretFromFile but also returns where the secret came from.
 * onboard uses the source info to suggest a migration from legacy env
 * key names to the canonical STELLAR_SECRET.
 */
export function loadSecretWithSource(
  path: string,
): { secret: string; source: SecretSource } {
  const fd = fs.openSync(path, fs.constants.O_RDONLY | fs.constants.O_NOFOLLOW | fs.constants.O_NONBLOCK);
  let raw: string;
  try {
    const stat = fs.fstatSync(fd);
    if (!stat.isFile() || (stat.mode & 0o077) !== 0 ||
        (process.getuid && stat.uid !== process.getuid())) {
      throw new Error("Wallet source must be a regular file owned by you with owner-only permissions.");
    }
    raw = fs.readFileSync(fd, "utf8");
  } finally {
    fs.closeSync(fd);
  }
  if ([".env", ".env.prod"].includes(nodePath.basename(path))) {
    const wallet = parseWalletEnv(raw);
    if (!wallet) throw new Error("Selected dotenv file has no valid wallet entry.");
    const source: SecretSource = { path: nodePath.resolve(path), kind: "env", envKey: wallet.key };
    installRedactor();
    notePlaintextSecret(source);
    return { secret: wallet.value, source };
  }

  // Pick the first non-blank, non-comment line.
  const line = raw
    .split(/\r?\n/)
    .map((l) => l.trim())
    .find((l) => l.length > 0 && !l.startsWith("#"));

  if (!line) {
    throw new Error(
      `Secret file ${path} is empty or only contains comments.`,
    );
  }

  if (!STELLAR_SECRET_RE.test(line)) {
    throw new Error(
      `Secret file ${path} does not contain a valid Stellar secret key ` +
        `(expected 56 characters starting with S).`,
    );
  }

  installRedactor();
  const fileSource: SecretSource = {
    path: nodePath.resolve(path),
    kind: "file",
  };
  notePlaintextSecret(fileSource);
  return { secret: line, source: fileSource };
}


/**
 * Wrap process.stdout.write and process.stderr.write so that any
 * accidental occurrence of the secret is replaced with [REDACTED].
 *
 * This is a belt-and-braces defense — code should never pass the
 * secret to a print function in the first place.
 */
let redactionInstalled = false;

function installRedactor(): void {
  if (redactionInstalled) return;
  redactionInstalled = true;
  const origStdout = process.stdout.write.bind(process.stdout);
  const origStderr = process.stderr.write.bind(process.stderr);

  const redact = (chunk: any): any => {
    if (typeof chunk === "string") {
      return chunk.replace(/S[A-Z0-9]{55}/g, REDACTED);
    }
    if (Buffer.isBuffer(chunk)) {
      const s = chunk.toString("utf8");
      if (/S[A-Z0-9]{55}/.test(s)) {
        return Buffer.from(s.replace(/S[A-Z0-9]{55}/g, REDACTED), "utf8");
      }
    }
    return chunk;
  };

  process.stdout.write = ((chunk: any, ...rest: any[]) =>
    origStdout(redact(chunk), ...rest)) as typeof process.stdout.write;
  process.stderr.write = ((chunk: any, ...rest: any[]) =>
    origStderr(redact(chunk), ...rest)) as typeof process.stderr.write;
}
