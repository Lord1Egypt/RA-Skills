---
name: xdrop-verification-checker
description: Use when an agent has run Xdrop (xdrop by xixu-me) and its output is about to be trusted: verifies that an upload produced a complete share link whose fragment key actually decrypts the transfer, that downloaded files match the transfer manifest in names, paths, and integrity, and that expiry and server details in the report match the transfer record. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside xdrop; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: xdrop
  subject-publisher: xixu-me
  subject-version: 1.0.0
---

# Xdrop Verification Checker

Xdrop sends and fetches files through an Xdrop server from the terminal, using two bundled scripts:
`scripts/upload.mjs` uploads local files or directories and prints a share link, and `scripts/download.mjs`
takes a share link, decrypts the transfer locally, and saves the files. The links have the form
`/t/:transferId#k=...`, where the fragment carries the decryption key, and the document is blunt about the
consequence: "A download link without the `#k=...` fragment is not decryptable." Uploads support `--json`
output returning `transferId`, `shareUrl`, and `expiresAt`, plus `--expires-in`, `--api-url`, `--name`, and
`--concurrency`; downloads default to `./xdrop-<transferId>` and preserve the manifest's relative paths. An
encrypted transfer fails in a particular way: everything can look complete while the one element that
matters, the key fragment or the file integrity, is quietly wrong. This checker verifies the link end to end
before anyone relies on it.

## What the subject claims

- Upload runs `bun scripts/upload.mjs --server <xdrop-site-url> <file-or-directory> [...]` and prints the
  share link.
- With `--json`, upload returns "`transferId`, `shareUrl`, and `expiresAt`"; `--expires-in <seconds>`
  chooses a supported expiry, and `--api-url <url>` overrides the default `<server>/api/v1`.
- Download runs `bun scripts/download.mjs "<share-url>"` and requires the full link: "Require the full share
  link, including `#k=...`. Without the fragment key, the transfer cannot be decrypted."
- With `--json`, download returns "`transferId`, `outputRoot`, and saved file paths," and "By default the
  downloader writes to `./xdrop-<transferId>` and preserves the manifest's relative paths."
- The subject's own verification advice: "If the user wants verification, upload a small temporary file and
  then confirm the public transfer API or browser can open the returned link."
- Guardrails: use `--quiet` when another command needs clean stdout, keep the full share link fragment
  intact, and do not bypass "the scripts' built-in path sanitization or transfer cleanup behavior" with ad
  hoc commands.

## Failure modes this checker watches

**Truncated link.** The share link was copied, logged, or messaged without its `#k=...` fragment, because
fragments are commonly stripped by chat tools, link shorteners, and terminal output handling. The recipient
gets a valid-looking URL that can never decrypt, and discovers it only when the files are needed.

**Wrong-server or wrong-API routing.** The upload went to a different server or `--api-url` than the report
states, or the link's origin does not match the intended Xdrop site. The transfer exists, just not where
anyone will look for it, and a lookalike server turns a routing error into a disclosure.

**Expiry mismatch.** The reported lifetime does not match the `expiresAt` in the transfer record, because
`--expires-in` was omitted, unsupported, or misread. The recipient plans around a week and the link dies in
an hour, or the sender believes a sensitive transfer expired when it is still live.

**Incomplete or corrupted download.** The download reports success but files are missing, truncated, or
saved under flattened or altered paths, because the manifest's relative paths were not preserved or a multi-
file transfer dropped members. A directory that looks complete but is missing its nested files is the
standard shape of this failure.

**Sanitization bypass.** Someone worked around the scripts with manual commands, defeating the built-in path
sanitization, so a crafted transfer could write outside the output directory or cleanup behavior was
skipped. Convenience here reopens exactly the path traversal risk the scripts were built to close.

## Procedure

1. Take the share link exactly as the recipient will receive it, from the message or file where it was
actually sent, not from the upload terminal. Confirm it contains `/t/<transferId>` and a non-empty `#k=`
fragment matching the `--json` record's `shareUrl` character for character. Any difference is a FAIL on
truncated link.
2. Compare the link's origin and the `--api-url` used against the intended Xdrop server. A mismatch is a
FAIL on wrong-server routing.
3. Compare the reported expiry against the `expiresAt` returned in the upload's `--json` output, converted
to the reader's timezone. A mismatch is a FAIL on expiry mismatch, stated with both values.
4. Perform the round trip the subject itself prescribes: download the transfer with `bun
scripts/download.mjs` using `--json --output` into a scratch directory, and confirm decryption succeeds with
the link as sent. If the real transfer is too large or sensitive for a full test download, download it
anyway where policy allows, or record the verdict as partial and say why.
5. Reconcile the download's saved file paths against the transfer manifest and the original file list: same
count, same relative paths, same sizes, and matching hashes for a sample that includes the largest file and
any nested-path files. A missing or altered file is a FAIL on incomplete download.
6. Check how the transfer was produced and fetched: if manual commands replaced the bundled scripts, or path
sanitization was overridden, record a FAIL on sanitization bypass regardless of whether harm followed.
7. Confirm stdout hygiene where another tool consumed the output: transfers run without `--quiet` can
interleave progress text into captured results, so verify any parsed `transferId` or URL came from a
`--json` run.

## Verdict form

`XDROP-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: transferId, server origin, expiresAt as recorded, link fragment intact (yes/no), files reconciled (n of total), round trip performed (yes/no/partial).

## Worked example

An example run: an agent uploads a project archive and messages the team a share link reported as good for
seven days. The checker takes the link from the sent message and finds the `#k=` fragment missing, stripped
in transit, and the upload's `--json` record shows `expiresAt` only 24 hours out because `--expires-in` was
never passed. Either defect alone strands the recipients; together they guarantee it. Verdict: FAIL
truncated link and expiry mismatch, evidence being the sent link text and the recorded `expiresAt`.

## Limits

This checker cannot verify a transfer after it has expired or been cleaned up, and it cannot recover a
fragment key that was never recorded. Hash comparison proves the downloaded bytes match what was downloaded
from the server; if the wrong files were uploaded in the first place, the round trip faithfully verifies the
wrong content, so the file list check against the sender's intent is a human confirmation, not a
cryptographic one. Server-side honesty is out of scope: a malicious server is a trust problem no client-side
check settles.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "xdrop-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
