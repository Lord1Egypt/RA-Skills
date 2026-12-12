---
name: tuwe-issue
description: "Issue a TuweIssue master through https://base.tuwe.com. Free and standard use a verified mailbox. Pro uses the member session after kasnet-wallet signs the site's exact message. Read both skills before a pro issue. Use when the user asks to issue a master, leave a free record, use the standard plan or the pro plan, or runs /tuwe-issue. Do not use for TuweZip packing, a .kas payment archive, tuwe_issue, or tuwe_pay_extract."
compatibility: "Requires Windows PowerShell 5.1 and network access to https://base.tuwe.com. A pro issue also needs kasnet-wallet. Free and standard carry one text body or one file. Pro carries one text body or up to 10 files. One work is at most 20MB."
---

# TuweIssue issue

Issue a TuweIssue master on this Windows PC. The site is `https://base.tuwe.com`. Free and standard use a verified mailbox, then call `/api/agent/v1` with the session from the response. Pro uses this skill together with `kasnet-wallet`: the site returns the exact message, that skill signs it, and this skill calls the API with the member session.

The worked examples are `references/tuwe-issue-free-example.docx` and `references/tuwe-issue-pro-example.docx`. The sample mailbox is xxxx@yyyy.com. Follow these instructions when you act.

The default plan is `free`. Free and standard send one text body or one file in a request, and do not set a price. Do not pay on the user's behalf, open PayPal, submit a Kas transaction id for a purchase, or use the platform wallet. For packing a payment file or extracting a `.kas` archive, use `tuwezip`.

Do not write a session token, verification code, password, signature, or private key into a reply, a repository, or command output.

## Session

The mailbox token is in the `Set-Cookie` header of `POST /api/creator/bind`. The cookie name is `tuweissue-creator`. The value is 64 hexadecimal characters. Send it on later requests as `X-Tuwe-Session`. Reuse an unexpired token from the same conversation. Bind again when the token is no longer valid.

Ask for the mailbox when it is missing. After sending the code, stop and wait until the user reads 4 to 8 digits from the mailbox. Do not invent a code. When the response says the code was already sent and to wait ten minutes before trying again, do not send it again.

Send UTF-8 bytes with PowerShell 5.1. Do not assign `$HOME`.

```powershell
$base = "https://base.tuwe.com"
$body = [System.Text.Encoding]::UTF8.GetBytes('{"email":"xxxx@yyyy.com"}')
Invoke-WebRequest -Uri "$base/api/creator/email/send" -Method POST -ContentType "application/json; charset=utf-8" -Body $body -UseBasicParsing
```

Bind:

```powershell
$bind = [System.Text.Encoding]::UTF8.GetBytes('{"email":"xxxx@yyyy.com","emailCode":"135790"}')
$resp = Invoke-WebRequest -Uri "$base/api/creator/bind" -Method POST -ContentType "application/json; charset=utf-8" -Body $bind -UseBasicParsing
$set = [string]$resp.Headers["Set-Cookie"]
$token = [regex]::Match($set, "tuweissue-creator=([0-9a-fA-F]{64})").Groups[1].Value
```

## Issue

`POST /api/agent/v1/issue`. Fill either the text body or the file, not both. For free and standard, issue several files as separate requests, each with its own issue id. Pro is covered below.

```powershell
$issue = [System.Text.Encoding]::UTF8.GetBytes('{"plan":"free","title":"Free draft","contentText":"Body text"}')
$made = Invoke-WebRequest -Uri "$base/api/agent/v1/issue" -Method POST -ContentType "application/json; charset=utf-8" -Headers @{ "X-Tuwe-Session" = $token } -Body $issue -UseBasicParsing
```

When uploading one file, Base64-encode the file bytes and use `fileName` and `contentBase64`. One work is at most 20MB.

A success response is 201. Report `id`, `workId`, `title`, `plan`, `downloadsOpen`, and the download name. `id` is the issue id.

## Download name

`fileName` in the response is the site disk name and ends in `.kas`. Do not save the file under that name, and do not give that name to the user.

For free, the download name is `paymentFileName`, the `.kas` payment file. When the user wants the file, download `downloadUrl` (`GET /api/issue/{id}/file`) and save it as `paymentFileName`.

For an unpaid standard or pro issue, the download name is `masterFileName`, the `.kas.tuwe` master file. When the user wants the file, download `masterDownloadUrl` (`GET /api/issue/{id}/master`) and save it as `masterFileName`. The saved name must end in `.kas.tuwe`. Do not download `downloadUrl` while the issue is unpaid.

A download request carries the same session header used for that issue.

When the user wants to look it up:

```powershell
Invoke-RestMethod -Uri "$base/api/agent/v1/orders/$id" -Headers @{ "X-Tuwe-Session" = $token }
```

The work list is `GET /api/agent/v1/works`.

## Store

Publish to file.tuwe.com only when the user explicitly asks to store it there.

```powershell
Invoke-RestMethod -Uri "$base/api/agent/v1/files/$id/publish" -Method POST -Headers @{ "X-Tuwe-Session" = $token }
```

Tell the user the returned `httpUrl` and `fileName`.

For the standard plan, set `plan` to `standard` in the same mailbox session. Do not call publish while it is unpaid, and do not pay on the user's behalf.

## Pro

Use this skill together with `kasnet-wallet`. Read that skill before you act. This skill calls only `https://base.tuwe.com`. Ask `kasnet-wallet` for the mainnet address, for a signature of the site's exact message, and, after the user agrees to an anchor, for the transaction id. Follow that skill for how to sign. Do not change one byte of the message. Do not pass the wallet password as a command argument. That skill reads it from the environment.

The member token is in the `Set-Cookie` header of `POST /api/creator/member`. The cookie name is `tuweissue-member`. The value is 64 hexadecimal characters. Later pro requests send only `X-Tuwe-Member`. Reuse an unexpired member token from the same conversation.

1. Get the mainnet address with `kasnet-wallet`. If there is no keystore, stop and ask the user to create or import one.
2. `POST /api/creator/member/challenge` with `{"kaspaAddress":"<that address>"}`. Give the returned `message` to `kasnet-wallet` unchanged.
3. `POST /api/creator/member` with `{"kaspaAddress","signature"}`. Read `tuweissue-member`.
4. `POST /api/agent/v1/issue` with `plan` set to `pro`. One text body uses `contentText`. Several files go in `files`. Each item has `name` and `contentBase64`. At most 10 files. You may include `declarationText`, `humanContribution`, and `priceKas` when the user supplied them. Leave the price out when the user did not give one. One work is at most 20MB. Do not send `plan=local`.
5. When the response contains `holderSignMessage`, give that exact text to `kasnet-wallet`, then `POST /api/issue/{id}/holder` with `{"holderSignature":"..."}` and the header `X-Tuwe-Member`.

When the site says its own transaction is not confirmed yet, so the accepted DAA cannot be written into the Bidkee ticket, wait and post that issue once more with the same member token. Do not invent a transaction id, and do not send KAS from the user's wallet to fill the gap. Each new agent issue creates a new work, so do not start another issue while you wait.

Anchor from the user's own address only when the user names that content hash and agrees to spend. Compute the lowercase hexadecimal SHA256: the UTF-8 bytes of one text body, or the bytes of one file. Give that hash to `kasnet-wallet`. After it reports the transaction confirmed, add `"anchorMode":"user"` and `"anchorTxId"` to the issue request. For several files the site builds the pack hash, so do not anchor from the user's address in that case.

Report `id`, `workId`, `title`, `plan`, and `downloadsOpen`. When the issue is unpaid, also report `unlockUsd`, `paySompi`, `kasAddress`, and use `masterFileName` as the download name. Do not call `send` for the kit fee, and do not open PayPal. When the user asks to store the work on file.tuwe.com, you may publish and tell the user what the site returns.

When the user asks for the contact list or a rights template, call `/api/creator/{creatorId}/contacts` and `/api/creator/{creatorId}/templates` with the member header. Saving a template only stores it. The evidence pack is `GET /api/issue/{id}/evidence`.

## When to stop

Stop when the user asks for the local plan. Do not send `plan=local` to `base.tuwe.com`.

`401` means the session is invalid. Bind again for a mailbox plan. For pro, request a new login message and sign it again.
