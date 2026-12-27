# Automating 3D proofs: Zapier, Make, n8n and order systems

Anything that sends an HTTPS request with a header can make 3D proof links. Every recipe below uses the same calls
(`references/api.md`) with the key as `Authorization: Bearer <key>`, stored in the tool's own secret or connection
field, never in a URL or a shared step.

## The pattern: reserve, send, review, publish

1. **Reserve the link** when the order is entered: `POST https://proofscene.com/api/v1/proofs` with
   `{"slug": "<order number>", "title": "...", "client_name": "...", "password": "..."}`. The answer's `proof.url`
   is the client's link, live at once; it shows that the proof is being prepared.
2. **Send the proof** when prepress exports it: `POST https://proofscene.com/api/v1/jobs?proof_id=<proof.id>` with
   the PDF as the body (`Content-Type: application/pdf`), or JSON `{"url": "...", "proof_id": "..."}` for a PDF on
   your own file server.
3. **Read the job** a minute later: `GET https://proofscene.com/api/v1/jobs/<job id>`. When `status` is `ready` and
   `warnings` is empty, publish it onto the reserved link: `POST https://proofscene.com/api/v1/jobs/<job id>/publish`
   with `{"proof_id": "<proof.id>"}`. When there are warnings, send them to the person who approves proofs and
   publish after they confirm.
4. **Store the link with the job.** The client gets one address from the first email to approval.

For proof sheets a person has already checked, `publish=1` on step 2 (or `"publish": true` in the JSON) puts the 3D
proof on the reserved link by itself as soon as it is read, warnings included.

Why reserve first: the order system knows the link before the proof exists, and a retry never makes a second link.
Sending again with the same `proof_id` answers `409 link_attached` while an earlier proof is on the link, live or not
(read the link: `settings.viewer` is `"html"` once its 3D proof is published), and reserving the same `slug` again
answers `409 slug_taken` (read it back with `GET /api/v1/proofs/<slug>`). Keep each send's job id with the order: it
finishes a proof that stopped for warnings, and a corrected PDF goes on the link once the earlier proof is deleted in
the 3D Proof Studio.

A step that runs a minute after the send is enough for most proofs; read the job again while `status` is `queued`,
`running` or `syncing`.

## Zapier

- Step 1, **Webhooks by Zapier > Custom Request**: method POST, URL `https://proofscene.com/api/v1/proofs`, data as
  JSON (`slug`, `title`, `client_name`), header `Authorization: Bearer <key>`.
- Step 2, **Webhooks by Zapier > Custom Request**: method POST, URL
  `https://proofscene.com/api/v1/jobs?proof_id={{step 1 proof id}}`, the PDF from an email attachment, a form upload
  or a cloud-drive file as the body (`Content-Type: application/pdf`), same header. Or send JSON
  `{"url": "<file address>", "proof_id": "..."}` when the file has a public address.
- Step 3, **Delay by Zapier** (1 minute), then **Custom Request** GET `https://proofscene.com/api/v1/jobs/{{step 2 job
  id}}`.
- Step 4, **Paths by Zapier**: when `job.warnings` is empty, POST `https://proofscene.com/api/v1/jobs/{{job id}}/publish`
  with `{"proof_id": "{{step 1 proof id}}"}`; otherwise email the warnings to the approver.
- Step 5: send `{{step 1 proof url}}` to the customer by email, Slack or the CRM.

## Make

**HTTP > Make a request** modules do the same: the first reserves the link (JSON body), the second sends the PDF
(binary body, or multipart with the file in `file` and `proof_id` beside it), a **Sleep** of a minute, a third reads
the job, and a **Router** publishes it (POST `/api/v1/jobs/<id>/publish` with the `proof_id`) when `warnings` is empty
or routes the warnings to the approver. The link from the first module is ready for the client at once.

## n8n

Two **HTTP Request** nodes with a Header Auth credential (`Authorization` = `Bearer <key>`):

1. POST `https://proofscene.com/api/v1/proofs`, body JSON.
2. POST `https://proofscene.com/api/v1/jobs`, body **n8n Binary File** (the PDF), query `proof_id` from node 1. A
   form upload works too: multipart with the file in `file`.
3. A **Wait** node (1 minute), GET `/api/v1/jobs/{{id}}`, and an **IF** node on `job.warnings`: empty goes to POST
   `/api/v1/jobs/{{id}}/publish` with the `proof_id`; otherwise the warnings go to the approver.

## Order and MIS systems (code)

```bash
# 1. reserve when the order is entered (a retry with the same values reuses the link)
python3 scripts/proofscene_proof.py reserve --slug ORDER-1042 --title "Order 1042 key cards" --client "Harbor Hotel" \
  --product-type "Key cards"
# 2. send when prepress exports the proof (a retry never makes a second link), the password in PROOFSCENE_LINK_PASSWORD
python3 scripts/proofscene_proof.py send --file ORDER-1042.pdf --proof-id prf_8c1e2f9a7b --publish --password-from-env
```

A proof that reads cleanly goes live on the reserved link. When the reading has warnings, the script stops with exit
code 10 and prints them with a `next` command: route the warnings to the person who approves proofs (an email, a ticket,
a dashboard task), and run that command, which adds `--yes`, once they confirm. `next_args` holds the same command as a
complete argument list, ready for `subprocess.run(next_args)`. Its password is `--password-from-env`, the only way the
variable is read: set `PROOFSCENE_LINK_PASSWORD` (`next_env`) first; without it, exit 15.

Store each send's JSON with the order. A send that stopped (a reading longer than `--wait-timeout`, a dropped
connection) prints a `next` command with every option of the send that picks the reading up and publishes it. Every
`send --file` answer carries the PDF's `sha256`: store it, and pass it on a retry as `--expect-sha256`. Once the link
is live, a retry answers exit 0 (`"already_attached": true`) when that hash is the file's and no password (tried on
the link if nothing else differs), `--title` or `--client` differs from the link's; else exit 11, `link_live`,
`differs`. `pdf` (no hash, a corrected file, a `--url`): for a corrected proof, delete the earlier proof in the 3D
Proof Studio and send again, or use a new link code; `password`, `title`, `client`: publish the first send's job again
with them. Before the link is live: exit 11, `"published": false`, and the stored `next` takes it live. A retry of
`reserve` with the order's title and client name reuses the link once it is live, password included.

## AI assistants

An assistant that calls HTTP APIs can use the OpenAPI file https://proofscene.com/developers/openapi.json with the key
as its Bearer key: a custom GPT imports it as an action, and agents that read OpenAPI send proofs, list links and
publish new ones. This skill does the same from any coding agent through `scripts/proofscene_proof.py`.

## Pace

Up to 60 proofs sent in 10 minutes per workspace (`429 rate_limited` with `limit` and `window_seconds` beyond that).
A batch of more spreads its sends over the window.
