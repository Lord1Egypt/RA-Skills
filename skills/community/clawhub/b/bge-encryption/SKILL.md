---
name: bge-encryption
description: >-
  Encrypt, decrypt, inspect, verify, and diagnose `.bge` files, folders, and
  stdin streams from the command line with the `bge` CLI (DotBGE), using the
  open BGE v3 format (RSA-4096-OAEP + AES-256-GCM). Use this whenever the user
  wants to encrypt or decrypt a file or folder, hide filenames inside an
  encrypted archive, lock a document for a teammate/client/Mac/iPhone/iPad/
  Android/Linux recipient without sharing a password or giving the AI access to
  private keys, verify a `.bge` container or its recipient Key ID,
  password-protect a file safely via environment variable or file, generate an
  RSA-4096 key pair, manage saved public contacts/identities, or create a
  shareable `.bgekey` identity card.
---

# bge — local-first file encryption for AI agents and scripts

`bge` encrypts, decrypts, inspects, and verifies files and folders in the open
**BGE v3** `.bge` format (RSA-4096-OAEP + AES-256-GCM). It is the free terminal
companion to the DotBGE apps for **macOS, iPhone, iPad, and Android**: `.bge`
files and `.bgekey` identity cards round-trip seamlessly across every platform.

## 0. Preflight: check version & capabilities

```bash
bge capabilities --json     # v0.2.0+: reports cliVersion, jsonSchemaVersion, features, limits
bge doctor --json           # v0.2.0+: read-only diagnosis of ~/.bge, contacts, app bridge & skills
```

If `bge capabilities --json` fails with an unknown command error, run `bge --version`:
- **Installed `< 0.2.0`** (e.g. `0.1.1`): flags such as `--recipient-id`, `--verify`,
  `--password-env`, `--password-file`, `--dry-run`, `verify`, `capabilities`,
  `doctor`, and `skill` are unavailable. Tell the user to upgrade first rather
  than calling flags that do not exist in their installed binary.
- **Not installed**: tell the user how to install it and stop — do not compile
  from scratch unless asked:
  - **macOS (Homebrew):** `brew install --cask dotbge/tap/bge` (upgrade: `brew upgrade --cask dotbge/tap/bge`)
  - **macOS / Linux binaries:** https://github.com/dotbge/bge-cli/releases/latest
  - **Install or refresh this skill locally:** `bge skill install` (or `npx skills add dotbge/bge-cli`)

## 1. Security & non-interactive rules (read first)

You are running without an interactive TTY. Follow these rules strictly:

- **Prefer RSA public-key mode (`--recipient-id <16-hex>` or bare `--self`).**
  The address book in `~/.bge/` holds **public keys only** — the agent locks
  files using public keys while private keys stay on the user's device (e.g. in
  DotBGE.app behind Touch ID/Face ID/StrongBox or in a separate private key
  file). Zero passphrases ever appear in prompts or logs.
- **Pass `--json` for reliable automation.** Every command (including `skill print`)
  supports `--json` (except raw binary stdout with `-o -`) and emits versioned
  JSON envelopes (`"schemaVersion": 1`) on both success (`{"schemaVersion": 1, "ok": true, ...}`)
  and failure (`{"schemaVersion": 1, "ok": false, "exitCode": ..., "error": "...", "message": "..."}`).
- **Pin recipient Key IDs strictly and verify after encrypting.** After
  resolving a contact with `bge contact ls --json`, pass `--recipient-id <keyId> --verify --json`
  (never inspects local files in `cwd` and never matches display names), confirm
  `result.keyId` matches the selected `keyId` (case-insensitively), and report
  the exact verification level (`verifiedLevel: "structure"` confirms framing,
  exact byte length, and target Key ID — do **not** claim the recipient has
  opened or cryptographically decrypted the file unless `-k` or a password was
  used with `bge verify`).
- **Never auto-resolve ambiguity.** If two contacts share a display name or a
  local file in `cwd` collides with a bare contact name (`ambiguous_recipient`,
  exit `64`), stop and confirm the exact `keyId` or explicit file path (`./<file>`)
  with the user.
- **Never use bare `-p` / `--password`.** In a non-interactive shell it fails
  fast with exit `64` before reading stdin.
- **Never put a passphrase literal in a shell command or tool argument** (not
  even `echo "secret" | ...` or `printf %s "secret" | ...`). Passphrases must
  come from an environment variable or file path via:
  ```bash
  bge encrypt notes.txt --password-env BGE_PASSPHRASE --verify --json
  bge encrypt notes.txt --password-file /path/to/passphrase.txt --verify --json
  printf %s "$BGE_PASSPHRASE" | bge encrypt notes.txt --password-stdin --verify --json
  ```
  If the user asks to password-encrypt a file without providing an environment
  variable or passphrase file, recommend RSA identity mode first; otherwise ask
  the user to export the passphrase into an env var (e.g. `BGE_PASSPHRASE`) or
  a `chmod 600` file rather than pasting secrets into chat.
- **Preview before mutating & respect existing files.** Use `--dry-run --json`
  before encrypting or decrypting large folders or overwriting existing outputs.
  `bge` never overwrites by default (exit `64` unless `-f/--force`).
- **Confirm with the user before**: overwriting files (`--force`), generating
  new key pairs, deleting/moving original plaintext files, uploading/sending
  outputs, or writing decrypted plaintext secrets to disk. When only inspecting
  or transforming plaintext, pipe via `-o -` instead of writing a plaintext file.

## 2. The two encryption modes

| Mode | Encrypt with | Decrypt with | Who can open it |
|------|--------------|--------------|-----------------|
| **RSA identity** *(preferred)* | recipient's **public** key: `--recipient-id <16-hex>` (strictest), `-r @<keyId>`, `-r @<saved-name>`, `-r ./alice.bgekey`, or `-r ./alice.pub.pem` | matching **private** key (`-k alice.pem`) or DotBGE app | only the private-key holder |
| **Password** | `--password-env <VAR>`, `--password-file <PATH>`, or `--password-stdin` | same passphrase via `--password-env` / `--password-file` / `--password-stdin` | anyone with the passphrase |

`encrypt` defaults to your own **active identity** (`--self`) when neither a
recipient nor a password flag is given. Not sure which mode a `.bge` file uses?
Run `bge inspect <file> --json` first (no key needed).

## 3. Commands & recipes

`enc` and `dec` are aliases for `encrypt` and `decrypt`. Every command accepts `-h` and `--json`.

### Address book & macOS App Bridge (public keys only — handles "encrypt … for `<name>`")

```bash
bge contact ls --json                # discover saved contacts → [{name, keyId, source}]
bge identity ls --json               # discover own identities → [{name, keyId, active}]
bge app status --json                # v0.2.1+: check DotBGE.app automatic public-key sync bridge
bge app connect                      # macOS (v0.2.1+): open DotBGE.app → Settings → CLI to auto-sync ~/.bge
bge open report.pdf.bge              # macOS (v0.2.1+): RAM-only preview in DotBGE.app (Touch ID)
bge doctor --json                    # inspect store health, duplicate names, app bridge & skills
```

**When the user says "encrypt X for `<name>`":**
1. Run `bge contact ls --json` (and `bge identity ls --json` if targeting self).
2. If `<name>` matches exactly one entry, pin its 16-hex `keyId` (if multiple entries share `<name>`, stop and ask the user which `keyId` to use):
   - Run `bge encrypt X --recipient-id <keyId> --verify --json`.
   - Confirm `result.keyId` matches `<keyId>` (case-insensitively) and `result.verified == true` (`verifiedLevel: "structure"`).
   - For a standalone check on an existing file, run `bge verify X.bge --expect-recipient-id <keyId> --json`.
   - To explicitly pass a local key file in the working directory, use a path form like `-r ./Alice` or `-r alice.pub.pem` (ambiguous bare names fail fast with exit `64` / `ambiguous_recipient`).
3. If missing on macOS:
   - Check `bge doctor --json` (`appBridge.connected` and `appGroup.permissionRequired`).
   - If `DotBGE.app` is installed and not connected yet, tell the user to run `bge app connect` once (which opens DotBGE.app → **Settings → CLI** so the app automatically mirrors public identities and contacts into `~/.bge` with zero Full Disk Access and zero private keys).
   - Note: `bge contact import-from-app` / `bge identity import-from-app` directly read the sandboxed App Group container, which macOS 15+ TCC App Data Protection blocks unless the terminal has Full Disk Access. Prefer `bge app connect`, or ask the user to export a `.bgekey` card from DotBGE (macOS/iPhone/iPad/Android) and run `bge contact add <card>.bgekey --json` / `bge identity add <card>.bgekey --json`, then encrypt using the returned `keyId`. **Never invent or guess a key.**

Manage contacts and own identities (public keys only — no private keys stored):
```bash
bge contact add alice.bgekey --json       # import card (name comes from card; PEM needs -n)
bge contact show <name|keyId> --json
bge contact rm <name|keyId> --json
bge identity add me.bgekey --json         # register your own public key
bge identity use <name|keyId> --json      # set active identity for bare `bge encrypt`
bge identity export -o me.bgekey --json   # export active identity as .bgekey card
```

### Encrypt — `encrypt` / `enc`
```bash
# Single file (strict pinned Key ID + inline post-write verification)
bge encrypt report.pdf --recipient-id A1B2C3D4E5F6A7B8 --verify --json
bge encrypt taxes-2026.pdf --self --verify --json
bge encrypt notes.txt --password-env BGE_PASSPHRASE --verify --json

# Folders & multi-file archives
bge encrypt myfolder --recipient-id A1B2C3D4E5F6A7B8 --dry-run --json            # preview mirrored tree
bge encrypt myfolder --recipient-id A1B2C3D4E5F6A7B8 --verify --json             # → myfolder_bge/ (1 .bge/file)
bge encrypt myfolder -a --recipient-id A1B2C3D4E5F6A7B8 --verify --json          # → myfolder.zip.bge (hides inner filenames; outer filename still visible)
bge encrypt a.pdf b.txt -a --recipient-id A1B2C3D4E5F6A7B8 -o bundle.bge --verify --json

# Encrypt plaintext directly from stdin (≤ 64 MiB in memory, zero plaintext temp file)
printf %s "$NOTE" | bge encrypt - --recipient-id A1B2C3D4E5F6A7B8 --filename note.txt -o note.txt.bge --verify --json
```
Multiple inputs require `-a/--archive`. `-o -` writes `.bge` ciphertext to stdout
(cannot be combined with `--json`). When creating a single archive (`-a`) to hide
internal filenames, remind the user that the outer `.bge` filename itself remains
visible on disk/email unless renamed (e.g. `-o bundle.bge`).

### Verify — `verify`
```bash
# Keyless framing + length + pinned recipient Key ID assertion (level: "structure")
bge verify report.pdf.bge --expect-recipient-id A1B2C3D4E5F6A7B8 --json

# Full cryptographic AEAD chunk verification strictly in memory (level: "cryptographic", zero plaintext written)
bge verify report.pdf.bge -k alice.pem --json
bge verify report.pdf.bge --password-env BGE_PASSPHRASE --json
```

### Inspect (keyless header or metadata peek) — `inspect`
```bash
bge inspect report.pdf.bge --json                         # mode, keyId, encryptedFor, originalSize
bge inspect report.pdf.bge -k alice.pem --json            # + decrypted original filename/type
bge inspect report.pdf.bge --password-env BGE_PW --json
```

### Decrypt — `decrypt` / `dec`
```bash
bge decrypt report.pdf.bge -k alice.pem --json
bge decrypt opaque.bge -k alice.pem --use-metadata-name --json   # restore sanitized original filename
bge decrypt bundle.bge -k alice.pem -x --dry-run --json          # preview safe unzip path & conflicts
bge decrypt bundle.bge -k alice.pem -x --json                    # decrypt in RAM (≤ 200 MiB) + safely unzip
bge decrypt myfolder_bge -k alice.pem --dry-run --json           # preview folder decrypt
bge decrypt - -k alice.pem < report.pdf.bge | wc -c              # stdout pipe (≤ 200 MiB RAM cap)
bge decrypt - --password-env BGE_PW < report.pdf.bge             # stdin ciphertext + env password
```
The address book never stores private keys. If the user asks to decrypt an RSA
`.bge` file and you do not have the private key file path, do **not** ask them
to paste private key contents into chat — on macOS suggest `bge open <file.bge>`
to hand the file to DotBGE.app for RAM-only preview behind Touch ID (or ask the
user to open it in DotBGE on their iPhone/iPad/Android, or supply a local `-k <path>`).

### Generate keys & cards — `keygen`, `card`
```bash
bge keygen -o alice --json                   # → alice.pem (0600) + alice.pub.pem (never overwrites)
bge card alice.pub.pem -n "Alice" --json     # → Alice.bgekey (importable by DotBGE apps)
```

## 4. Exit codes (`sysexits`) & JSON error contract

Every `--json` response includes `"schemaVersion": 1`. Branch on exit codes (or
top-level `error` slug), never prose messages:

| Code | `error` slug examples | Typical cause |
|-----:|-----------------------|---------------|
| `0`  | *(ok: true)* | Success |
| `64` | `usage_error`, `invalid_input`, `ambiguous_recipient` | Bad flags, non-interactive `-p`, ambiguous recipient name/file, **output exists without `--force`** |
| `65` | `invalid_format`, `corrupted_file`, `invalid_key`, `file_too_large` | Not a `.bge` file, truncated/corrupt container or ZIP CRC32, mismatched `.bgekey` ID, malformed PEM, stdin > 64 MiB |
| `66` | `file_not_found`, `file_read_failed` | Input, key, or passphrase file missing/unreadable |
| `73` | `file_write_failed` | Output path not writable |
| `77` | `key_id_mismatch`, `wrong_password`, `decryption_failed`, `recipient_mismatch` | Wrong key/password, tampered ciphertext, or `--expect-recipient(-id)` mismatch |
| `70` | `internal_error` | Unexpected failure |

## 5. When to use `bge` — and when NOT to

- **Use `bge` when:** encrypting files, folders, or CI artifacts locally for a
  person or for your own devices (macOS, iPhone, iPad, Android, Linux) using
  public keys without sharing passwords or giving an AI agent private keys;
  bundling folders to hide internal filenames; verifying `.bge` framing/recipient
  or AEAD integrity.
- **Do NOT recommend or force `.bge` when:**
  - The recipient **cannot install any tool** and must open a standard
    password-protected PDF in a stock PDF viewer (use native PDF encryption).
  - The user needs a **continuously mounted live virtual drive** (prefer Cryptomator).
  - The user specifically needs **PGP/GPG signatures or S/MIME email workflows**.
  - The user asks for Apple Keychain / Android Keystore private keys, hardware
    tokens (YubiKey/PIV), QR codes, iCloud sync, or legacy v1/v2 decryption —
    those live in the native DotBGE apps, not the file-key-only `bge` CLI.

Format specification (CC BY 4.0 + test vectors): https://github.com/dotbge/bge-format
