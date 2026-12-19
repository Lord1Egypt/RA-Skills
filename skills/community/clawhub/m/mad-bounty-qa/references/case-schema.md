# Case schema — `madbounty.qa.case.v1`

A case is the buyer's input. `qa.mjs` validates it, normalises it into the published spec
(`madbounty.qa.repro.v1`) and hashes the spec. Unknown fields are ignored by the spec builder, so
they never reach the hash.

```jsonc
{
  "schema": "madbounty.qa.case.v1",
  "title": "3..120 chars, single line",
  "repo": {
    "url": "https://…",                 // https only
    "commit": "<40 lowercase hex>"      // full commit, not a short sha
  },
  "environment": {                      // optional; string values only
    "os": "linux", "runtime": "node>=20", "network": "none"
  },
  "steps": [                            // 1..20, ordered, unique ids [A-Za-z0-9_-]{1,24}
    { "id": "S1", "run": "git clone … && git checkout --detach <commit>" }
  ],
  "criteria": [                         // 1..50, unique ids, exact checks only
    { "id": "C1", "after": "S1", "check": "stdout-equals", "command": "git -C repo rev-parse HEAD", "expect": "<40 hex>" },
    { "id": "C3", "after": "S1", "check": "sha256-file", "path": "repo/deployments/base-mainnet-v2.json", "expect": "<64 lowercase hex>" },
    { "id": "C5", "after": "S1", "check": "exit-code", "command": "node -e \"…\"", "expect": 0 }
  ],
  "evidence": {                         // optional; these are the defaults
    "required": ["sanitized-log", "patch"],   // both are mandatory if evidence is given
    "maxLogBytes": 65536,                     // 1..1048576
    "sanitize": ["secrets", "private keys", "third-party personal data"]
  },
  "reviewer": {
    "primary": "0x…",                   // valid address (EIP-55 if mixed case), not zero
    "backup": "0x…",                    // distinct from primary and poster
    "backupActiveAfterSeconds": 43200   // integer >= 3600; + 43200 <= reviewWindowSeconds
  },
  "poster": "0x…",                      // optional; reviewers must differ from it
  "bounty": {
    "asset": "USDC",                    // USDC only
    "reward": "25",                     // 1..1000 USDC, <= 6 decimals
    "deposit": "2.5",                   // optional; default ceil(10% of reward); min..reward
    "workWindowSeconds": 86400,         // 3600..2592000
    "reviewWindowSeconds": 172800,      // 43200..2592000
    "openUntilDays": 7                  // integer 1..180; relative so the spec is reproducible
  }
}
```

## Rejected on purpose

- `bounty.openUntil` (absolute) — use `openUntilDays`; the absolute value is computed in preview.
- `bounty.asset: "MAD"` — the preview is USDC-only.
- Any field whose **name** looks like a secret (`privateKey`, `mnemonic`, `seedPhrase`, `password`,
  `apiKey`, `secret`, `authToken`, …), and any PEM private key string. Cases and specs are public.
- Duplicate step/criterion ids, unknown `check` kinds, `..` or absolute `sha256-file` paths,
  malformed addresses, checksum-mismatched mixed-case addresses.

## Normalisation

`reward` and `deposit` are rewritten as shortest USDC decimals (`"25"`, `"2.5"`, `"0.101"`);
`deposit` is always explicit; the reviewer addresses are lowercased; `environment` defaults to
`{os:"linux", runtime:"node>=20", network:"none"}`. Because the spec is canonical JSON with sorted
keys, reordering keys or reformatting the case file does not change `specHash`.

## Criteria semantics

- `exit-code`: the command's exit status equals `expect` (0..255).
- `stdout-equals`: stdout with trailing CR/LF removed equals `expect` byte-for-byte.
- `stdout-contains`: stdout contains the literal `expect` (no regex).
- `sha256-file`: sha256 of the file at `path`, relative to the directory where the steps run.

## Spec object (what is hashed)

```jsonc
{
  "schema": "madbounty.qa.repro.v1",
  "title": "…",
  "repo": { "url": "…", "commit": "…" },
  "environment": { … },
  "steps": [ … ],
  "criteria": [ … ],
  "evidence": { "required": ["sanitized-log","patch"], "maxLogBytes": 65536, "sanitize": [ … ] },
  "reviewer": {
    "adapter": "PanelVerifierV2",
    "verifier": "0xAB132ED224dea155959a9b057Fae88d658f02493",
    "threshold": 1,
    "primary": "0x…", "backup": "0x…", "backupActiveAfterSeconds": 43200,
    "backupPermissions": { "may": ["accept","reject"], "mayNot": ["revise","reverse"] },
    "deadlines": { "primary": "…", "backupActiveFrom": "submittedAt + backupActiveAfterSeconds", "reviewDeadline": "…" },
    "rule": "…"
  },
  "bounty": { "asset": "USDC", "reward": "25", "deposit": "2.5", "workWindowSeconds": 86400, "reviewWindowSeconds": 172800, "openUntilDays": 7 }
}
```
