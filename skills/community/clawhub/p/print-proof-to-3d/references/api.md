# Proofscene API for 3D proofs

From the OpenAPI file https://proofscene.com/developers/openapi.json (API 1.1.0) and the developer guide
https://proofscene.com/developers/?ref=skill-print-proof. Every call starts with `https://proofscene.com/api/v1/`.

## Contents

1. Authentication
2. `GET /api/v1/me`
3. `POST /api/v1/jobs`: send a proof PDF
4. `GET /api/v1/jobs/{job}`: follow the reading
5. `POST /api/v1/jobs/{job}/publish`: publish the link
6. `POST /api/v1/proofs`: reserve a link
7. `GET /api/v1/proofs` and `GET /api/v1/proofs/{proof}`
8. The `Proof` object
9. Errors

## 1. Authentication

Every request carries `Authorization: Bearer <key>`. Owners and admins make keys under Settings > API keys; a key is
shown once, acts as the person who made it in that person's workspace, and can be revoked there. Call the API from a
server or an automation tool, never from a web page. Proofs sent through the API are read, counted and published
exactly as proofs dropped into the 3D Proof Studio, on the same plan.

## 2. `GET /api/v1/me`

The key's workspace: `company.slug`, `company.name`, `company.link_base` (every link starts with it, such as
`https://yourcompany.proofscene.com/`), `company.plan`, and `name_required: true` while the workspace has not chosen
its company link (then `slug` and `link_base` are null). Also `key.name` and `key.prefix`; the script prints only
the name.

## 3. `POST /api/v1/jobs`: send a proof PDF

Three ways to send it, up to 32 MB:

| Body | How |
|---|---|
| The PDF itself | `Content-Type: application/pdf`; query `file_name`, `proof_id`, `publish=1`, `slug` |
| A form upload | `multipart/form-data` with `file` (and `proof_id`, `publish`, `slug`, `title`, `client_name`, `file_name`) |
| The PDF's address | `application/json` `{ "url": "https://...", "proof_id"?, "file_name"?, "publish"? }` |

- The address is a PDF on your own server or file host. A PDF on proofscene.com, such as the sample proof sheet
  https://proofscene.com/proofkit/sheets/alder-house-cherry-card.pdf, goes up as the file itself: download it, then
  send it (`send --file`); as an address it answers `400 blocked_url`.
- `proof_id`: put the 3D proof on a link reserved before.
- `publish`: `true` (or `{ slug, title, client_name }`) puts it live by itself once read. For a password, reserve
  the link with it first and name it in `proof_id`, or publish with `POST /api/v1/jobs/{job}/publish` (the script's
  way); a password sent with `publish` answers `400 password_needs_reserved_link`.
- Answer `201`: `{ ok: true, job: { id: "stj_...", status: "queued", file_name, file_size, proof_id, publish? } }`.

## 4. `GET /api/v1/jobs/{job}`: follow the reading

`job.status` is `queued`, `running`, `syncing`, `ready` or `error`. Once read:

| Field | Meaning |
|---|---|
| `name` | The job name read from the proof sheet |
| `product` | What was read: type, label, material, thickness, size, shape, effects such as foil or raised UV |
| `faces` | The sides with artwork, such as front and back |
| `warnings` | Anything to check before publishing |
| `error`, `problem` | When the reading failed: a short code, and `problem.message` and `problem.fix` in plain English |
| `published`, `proof` | Whether its link shows this reading, and the link |
| `publish`, `publish_error` | Sent with `publish` and not live yet (`when_ready`), and why a publish was refused |

## 5. `POST /api/v1/jobs/{job}/publish`: publish the link

Body (all optional): `slug` (a new link's code; random when left out), `proof_id` (a reserved link), `title`
(max 120; the proof sheet's job name on a new link when left out), `client_name` (max 120), `password` (4+
characters; `null` removes it). Left out or empty keeps the link's value; `null` clears it.

Answer `200`: `{ ok: true, rev, proof }`. `proof.url` is the address the client opens.

## 6. `POST /api/v1/proofs`: reserve a link

Body: `slug` (1 to 60 letters, digits, hyphens or underscores, starting and ending with a letter or digit; random
when left out), `title`, `client_name`, `product_type` (max 60), `password`. The link is live at once, shows that the
proof is being prepared, and takes one of the plan's live links. Answer `201`: `{ ok: true, proof }`.

## 7. `GET /api/v1/proofs` and `GET /api/v1/proofs/{proof}`

- List: `limit` 1 to 200 (default 200), `before` = the `next` value of the previous page. Answer
  `{ proofs: [...], next }`, newest first; `next` is null on the last page.
- One link: by its id (`prf_...`) or its link code. Answer `{ proof }`.

## 8. The `Proof` object

`id`, `slug`, `url`, `title`, `client_name`, `product_type`, `status` (`active` and `approved` are live, `draft`,
`archived` is offline), `offline`, `protected` (asks for a password), `file_name`, `file_size`, `has_og`,
`view_count`, `last_viewed_at`, `created_at`, `updated_at`, `settings`.

## 9. Errors

Every error is JSON with a stable `error` code.

| Status | Codes |
|---|---|
| 400 | `bad_slug`, `bad_url`, `blocked_url`, `empty_upload`, `weak_password`, `bad_form`, `bad_json` (the body is not one JSON object), `password_needs_reserved_link` (`publish` at upload came with a password) |
| 401 | `auth_required`, `bad_key` |
| 402 | `quota_exceeded` (with `limit`, `used`, `plan`, `resets_at`), `link_limit` (with `limit`, `live`) |
| 403 | `verify_required` |
| 404 | `not_found`, `link_not_found` |
| 409 | `slug_taken`, `name_required`, `link_attached` (the link has its 3D proof, or one being read), `job_has_link` (publish named another link than the job's own, with that link as `proof`), `job_not_ready` (with `status`), `publish_in_studio` (with `studio_url`), `publish_in_progress`, `link_offline`, `scene_changed` |
| 411 | `length_required` (a form upload without a declared length) |
| 413 | `too_large` (over 32 MB) |
| 415 | `not_pdf`, `pdf_or_json_required` |
| 422 | `url_unreachable`, `url_timeout` |
| 429 | `rate_limited`: over 60 proofs sent in 10 minutes by one workspace (with `limit`, `window_seconds`) |
| 502 | `engine_unreachable`: reading could not start; send again in a minute |
| 503 | `viewer_unavailable`: publishing could not finish; try again in a minute |
