# FaceNinja API: compact notes for agents

Base URL `https://faceninja.net` (or `$FACENINJA_API_BASE`). Every call except the device sign-in sends
`Authorization: Bearer fn_live_...`. JSON in, JSON out. The full reference is https://faceninja.net/docs/ and the
OpenAPI 3.1 file https://faceninja.net/docs/openapi.yaml. `scripts/faceninja.py` wraps all of this; read on only for
what it does not cover.

## Workflow

```
POST /v1/photos?filename=me.jpg   body = the image bytes, Content-Type: image/jpeg   -> 201 {"id": "ph_..."}
POST /v1/heads                    {"photo_ids": ["ph_..."], "name": "Ana",
                                   "attestation": {"rights_and_consent": true, "adult": true}}   -> 202 {"id": "hd_...", "status": "queued"}
                                  header Idempotency-Key: <uuid>  (a retry returns the same head, no second charge)
GET  /v1/heads/{id}?wait=60       holds up to 60 s; loop while status is queued | processing; then it is
                                  completed | failed | deleted (stop on any other status too, and send the
                                  user to https://faceninja.net/factory#/heads/{id})
POST /v1/heads/{id}/files         {"format": "glb"}  -> {"url", "filename", "bytes", "sha256"}; the url works for 60 s
GET  <url>                        download, without the API key
```

Free sample heads (nothing is taken from your balance, any account): `GET /v1/samples` lists them with each file's `bytes` and `sha256` (no key
needed to list). They download on the website only (https://faceninja.net/samples, signed in; 30 files a day per account), never
through the API: `GET /v1/samples/{id}/files/{kind}` answers `403 samples_web_only`, and `download.url` in the list is the page to
send the user to. Licence: /samples/LICENSE.txt.

Test mode (a private test environment, on request from support@faceninja.net): the same API with Stripe's test cards (4242 4242 4242 4242, any future
expiry, any security code) and no real heads: each head gets a sample head's files after about a minute (`test_build` in the
head; a first photo named `fail-<code>.jpg` fails with that code). Every answer has `FaceNinja-Test-Mode: true` and
`"test_mode": true`. Accounts and keys are separate from production and deleted 30 days after sign-up. Details:
https://faceninja.net/docs/#test-mode

Statuses: `queued` (waiting in line; `queue_position`, `queue.eta_s`) → `processing` (`progress` 0–100; `stage` and `message`
for display: `preparing`, `building`, `finishing`) → `completed` or `failed` (`error.code`, `error.message`; its credits go back
to your balance). `DELETE /v1/heads/{id}` before it finishes also returns its credits to your balance.

Early preview (optional): while `processing`, `viewer_ready_at` (ISO 8601, `null` until then) may be set once the 3D web
preview can be fetched. `assets` then lists `preview_glb` (and `render_front` when it is ready) and
`POST /v1/heads/{id}/files {"format": "preview_glb"}` gives its link. `status` stays `processing` and the credits stay held;
every other file answers `425 head_not_ready` (with `Retry-After`) until `status` is `completed`. The event stream sends a
`viewer` event `{viewer_ready_at}`; no webhook. If the build is abandoned, `viewer_ready_at` is `null` again.

Progress and estimate (every head, the list and the event stream's `progress` events): `stage_detail`
`{index, count, key, phase, started_at}` is the stage among 7 (`queued`, `preparing`, `shaping`, `texturing`, `exporting`,
`packaging`, `done`; a failed head keeps the stage it stopped at). While in line or building: `eta_at` (when it should be
ready, to the minute) with the range `eta_low`–`eta_high`, `eta_confidence` (`normal` or `low`) and `eta_note` (why it is
rough or missing: `limited_history`, `capacity_starting`, `running_long`, `no_capacity`, `on_hold`). Tell the user the
range when it is wide, not a precise time.

Automatic checks: every head goes through them before it is built (a usable face, one person, the same person in all
the photos, sharpness and colour, and an automatic public-figure screen). A head that passes is built straight away, in
10–20 minutes; one that does not is refused automatically: `failed` with `public_figure` (the photos may show a public
figure; FaceNinja does not make heads of public figures) or `likeness_unverified` (the check could not clear the photos;
try other photos), and its credits go back to your balance at once. No head waits for staff. `public_figure` is for a near-certain match only: when the check is merely unsure, or gave no answer, the head pauses with `status: awaiting_confirmation`
(stage `likeness_confirmation`; held on the balance, not charged) and `confirmation` has `reason` (text), `statement` (`version`, `text`) and `expires_at` (48 h). The person confirms with
`POST /v1/heads/{id}/confirm-likeness {"statement_version": ..., "confirmed": true|false}` (idempotent; 409 `statement_version_mismatch`, `not_awaiting_confirmation`, `confirmation_expired`);
never on their behalf. Declining or no answer fails the head as `likeness_declined` or `confirmation_expired` (back on the balance). Webhook `head.awaiting_confirmation` fires when it pauses.

A photo that may show a different person: with two or more photos, when one (not the main photo) may show someone else,
the head stops before building with `status: awaiting_photo_choice` (stage `photo_choice`; held on the balance, not charged)
instead of failing `not_same_person`. `photo_choice` has `photos` (`id`, `position` in the head's order, `filename`),
`photos_left` (the photos it is built from if the person continues; the main photo is always among them and may be the only
one), `accuracy` (fewer photos can make the head less
accurate: tell the person), `expires_at` (72 h), and ready-made `continue` / `cancel` requests. The person chooses with
`POST /v1/heads/{id}/photo-choice {"choice": "continue", "leave_out": [the photo_choice.photos ids]}` (built from the other
photos, every check again, no new charge) or `{"choice": "cancel"}` (credits back); never on their behalf. The same answer
again returns the head; 409 `not_awaiting_photo_choice`, `photo_choice_changed` (leave_out must be exactly the asked photos),
`photo_choice_expired`. A second photo may be asked about after a continue. No answer fails it as `photo_choice_expired`, a
cancel as `photo_choice_cancelled` (both back on the balance). Webhook `head.awaiting_photo_choice` fires when it asks;
afterwards `photo_choice.status` is `continued` (with `left_out`), `cancelled` or `expired`, and `GET /v1/heads/{id}/photos`
marks a left-out photo `left_out: true`. A head whose main photo is the odd one fails `not_same_person` as before.

Formats for `files`: `glb`, `fbx` (both with `arkit: true|false`), `obj`, `stl`, `ply`, `metahuman_zip`. Optional download
options: `texture` (jpg|png|none), `normal_map` (opengl|directx), `texture_size` (4k|2k|1k), `cornea`, `scale` (standard life size | measured); a new
option set answers `202` while it is prepared once (pass `wait` up to 25).

Formats made on request: a build delivers the GLB and FBX (in the head's ARKit setting) and the MetaHuman ZIP. OBJ, STL,
PLY and GLB/FBX without ARKit are made from the GLB the first time they are asked for: `202 {"status": "preparing",
"eta_s"}` with `Retry-After`; ask again until you get the link (`faceninja.py download` does). The head's `downloads`
array shows each format as `ready`, `preparing`, `on_request` or `expired`.

Photos: 1 to 15 of one person, the front photo first, the same neutral expression (mouth closed) in every photo, with
nothing over the face: glasses (even clear ones), sunglasses, hats and caps, large earrings and face jewellery off, hair
off the eyes and forehead (https://faceninja.net/photo-tips#before). Up to 8 are used: with more than 8, the 8 that show
the face from the most directions, the sharpest first.

The main photo (the one the head starts from): put a front photo first, or set `main_photo_id` (one of `photo_ids`, top
level) on create; otherwise, when the first photo is turned 25 degrees or more and another is frontal, the most frontal
photo is used automatically. A photo object has `pose: {yaw, frontal}` once it is checked (POST /v1/photos);
`POST /v1/photos/check {"photo_ids": [...]}` gives each photo's pose plus `first_photo_turned` and `suggested_main`.
The head's `main_photo: {id, chosen_by: "you" | "automatic"}` is there only when the main photo was chosen.

Options on create (in `options`; `makeup` and `makeup_options` also at the top level):
- `formats` (the formats to deliver first; others are made on request), `arkit` (default `true`), `groom` (default `true`:
  the hair groom recipe; the script's `--no-groom`), `stubble` (`keep`, default, or `none`: removed from the skin).
- `sex`: `auto` (default: read from the photos), `female` or `male`. The person's sex, used for the neck and shoulders and
  the groom recipe. `auto` stores nothing; `female`/`male` are echoed in the head's `options`. Not with
  `scan_reconstruction` (`400 field_not_applicable`).
- `refine`: a whole percent 0 to 30, a slightly slimmer, sharper face. Default 0 (exactly as in the photos; the website's
  slider starts at 10). Offered while `prices.refine` is not `null` (else above 0 is `403 not_available`).
- `makeup`: `none` (default), `natural`, `cloud`, `glass`, `clean`, `soft_glam`, `latte`, `flush`, `douyin`, `smoky`,
  `groomed`; `makeup_options`: `intensity` (0–1, default 0.7), `tone` (`keep`, `brighter`, `warmer`, `cooler`,
  `sun_kissed`), `tone_amount` (0–1, default 0.5), `coverage` (`sheer`, `medium`, `full`), `lip_color`, `blush_color`
  (`#rrggbb`). Skin colour and shine only; free. Not with `scan_reconstruction` (`400 field_not_applicable`). While
  `prices.makeup` is `false`: `400 makeup_unavailable`. The head's `options` echo it with every default filled in.

A look on a finished head (free during the beta): `POST /v1/heads/{id}/files {"format": "glb", "makeup": "latte",
"makeup_options": {...}}` (`glb`, `fbx`, `obj`, `metahuman_zip`; `preview_glb` gives a light web copy). `202` with
`Retry-After` until it is made, then the link. **One look a head** (its formats count once; asking for it again is free):
a second look is `429 makeup_limit` with `limit` and `looks`. A new look is made only when a builder is free: otherwise
`503 builders_busy` with `Retry-After` (about 180 s), nothing queued or charged. `makeup: "none"` on a head ordered with a
look is the bare head (it counts as the look). The head's `makeup_looks` is `{beta, credits: 0, limit, made: [...]}`.

Versions: FaceNinja may rebuild a finished head after an improvement (free). The head keeps its id; `version` is the
current one (1 until then) and `versions` (on `GET /v1/heads/{id}`) lists `{version, current, new, ready_at, note,
note_key, files, assets}`. The head's `files` are always the current version's. An earlier version's files: `POST
/v1/heads/{id}/files {"format": "glb", "version": 1}` (`404 version_not_found` for a version it does not have; not with
download options or a look). To notice a new version, read `version` (also in `GET /v1/heads` lists); the account owner
gets an email; no webhook.

Premium preview: Factory shows still images of every finished head with hair and an outfit (free, made a few minutes after
it finishes). `GET /v1/heads/{id}/premium-preview` (`?version=N` for an earlier version's) answers `{status: "none" |
"pending" (eta_s) | "done" | "failed", version, current_version, images: [{view: "hero" | "front", url, download_url,
width, height}], previous?}`; links work for 60 s. The script: `download ID --formats premium`.

Extra files of a finished head (listed in `assets`; a scan's cameras in `files`), each with `POST /v1/heads/{id}/files
{"format": KIND}` and no `arkit`: `preview_glb` (the web preview), `render_front` (a front render), `groom_json` and
`groom_md` (the hair groom recipe), `metahuman_match`, `texture_masks`, `cameras_json`, `cameras_gltf`. The script:
`download ID --formats extras` (every one the head has) or by name.

Stream links for OBS (while `prices.live` is `true`): `POST /v1/heads/{id}/live-links {"days": 1-90, "label"}` → `201
{id, label, expires_at, token, url}` (the url is shown once: it works for anyone who has it, until revoked or expired);
`GET /v1/heads/{id}/live-links` lists them; `DELETE /v1/heads/{id}/live-links/{link}` revokes one. 5 active a head, 20 new
a day. The camera itself (Factory → Live) runs in the person's browser and has no API. The script: `live ID`.

Creator Kit (the importers for your 3D tools and engines; included with the first purchase): `GET /api/kit/access` →
`{signed_in, allowed, version}`; `GET /api/kit/download` with the key → `302` to a signed link (`403
kit_requires_purchase` before a purchase). The script: `kit`.

Buying credits (while `prices.payments` is `true`): `POST /v1/billing/checkout {"pack": "heads5", "promo_code"?, "country"?}`
→ `201 {checkout_id, url, pack, pay, discount_percent, discount_kind, total_credits, ...}`. `url` is the payment page: the
person opens it in a browser signed in to the same account and pays there; the call itself charges nothing and uses no saved
card. Packs and prices: `prices.packs` in `GET /v1/account`. The welcome offer is Factory's only (`400
offer_factory_only`); the invite discount or a coupon the account holds is applied by itself, as in Factory. 12 checkouts
per 10 minutes per account (`429`). The script: `buy`.

`GET /v1/billing/purchases?before=<ISO time>` → `{data: [{id, status, created_at, completed_at, pack {id, name}, credits,
heads, credits_reversed, amount, currency, paid_total, paid_currency, auto_reload}], has_more}`, 20 a page, newest first
(no invoices: they are in Factory). `GET /v1/referral` → the invite link (`url`, `code`), its terms and counts (`invited`,
`active`, `paying`), coupons and the last invitees (masked). The script: `purchases`, `referral`.

Only in Factory, on purpose: refunds, invoices, turning auto-reload on or raising it, the billing portal, the welcome
offer, new API keys (a key cannot make keys; `DELETE /v1/keys/current` revokes the one it is), the app sign-ins, email
preferences, accepting new terms (`403 terms_not_accepted` names the Factory page where the person accepts them), the
recovery address, deleting the account, and sample downloads.

## Scan (beta): 3D reconstruction from several photos

**Not available right now.** Scan is switched off on the server (`prices.scan` is `false` in `GET /v1/account`): a head with `scan_reconstruction: true` is refused with `403 not_available` (field `options.scan_reconstruction`) before anything is charged. Make the head from the photos without it. This section describes the mode for when it is back.

`"options": {"scan_reconstruction": true}` (or `scan_reconstruction` at the top level) builds the head from **2 to 15
photos** of one session. How to shoot: https://faceninja.net/photo-tips#scan (at least the front and about 20 to 30
degrees to each side; about 9 photos, 15 degrees apart and within 60 degrees of the front, measure best). Same price.

Options of a scan: `focal_length` (`"auto"`, the default; or a 35 mm-equivalent focal length in mm, 1 to 2000; or
`{photo: mm}`, keyed by photo id, file name or 1-based position), `texture` (`pbr`, the default: evenly lit skin with
PBR maps; `raw`: the skin as the photos show it), `cleanup` (`pbr` only; `false` keeps hair and stray marks on the
skin). Without `scan_reconstruction` they are `400 field_not_applicable`, as is `groom` set to `true` with
it. A scan head also has the files `cameras_json` and `cameras_gltf` (each photo's camera and focal length).

The head's `scan`: `source` (`photos`), `photos` and `photos_used`, `cameras` (null until completed) and the **capture
check** `capture` (null until the photos were analysed; also on failed heads): `quality` (`good`: no issue; `fair`: minor
issues only; `poor`: a major issue, the head is built but a retake will be clearly more accurate), `source`, `issues`
(most severe first: `code`, `severity` `major` or `minor`, `message` in English, `photos` concerned, measured `values`),
`coverage` (`photos`, `photos_used`, `turn_span_deg`, `turn_one_side_deg`, `turn_other_side_deg`, `nod_span_deg`),
`perspective` (`focal_length_35mm`, `distance_per_face_width`). Issue codes: `missing_side`, `too_little_turn`,
`long_lens_flat`, `few_photos`, `blur`, `lighting_change`, `low_resolution`, `expression_change`, `few_matches`,
`photo_not_used`, `inconsistent_photo`, `glasses`; a newer server may add others.

## Attestation and terms (required)

Every `POST /v1/heads` carries `"attestation": {"rights_and_consent": true, "adult": true}`: the user who uploads the photos
confirms that they have the right to use them and the consent of the person shown, that the person is 18 or older, and
that they follow the Content & Likeness Policy (https://faceninja.net/legal/content-policy). Without it: `400
attestation_required` (with `docs_url`), nothing is created. Ask the user; never send it on their behalf without asking
(`faceninja.py attest` asks once per computer). In multipart requests send it as the field `attestation` (the same JSON)
or as `rights_and_consent=true` and `adult=true`. `POST /v1/account/attestation {"attestation": {...}, "client": {"agent",
"host", "version"}}` records that the user confirmed it on a computer. An account that has not accepted the current
terms gets `403 terms_not_accepted`: the user accepts them once in Factory (https://faceninja.net/factory).

## Money

`GET /v1/account` → `credits` (the balance in credits; 1 head = 100 credits) and `held_credits` (credits held by heads
still being built), `heads` and `held_heads` (the same two numbers in heads, credits / 100, e.g. 4.25 heads for 425
credits), `prices.credits_per_head` (100; older servers send only `prices.head`, the same number, which was 1500 until
credits became the unit: divide by the server's own value), `prices.price_per_head` (9.99, USD, so USD 9.99 per 100
credits in every pack), `prices.packs` (`credits`, `heads`, `price`: 100 credits / 1 head, 500 / 5 and 2,000 / 20 at
USD 9.99, 49.95 and 199.80), `prices.enterprise` (`above_heads`, `above_credits`, `contact_path`, `email`: above that
there is no price list; the user contacts FaceNinja), `prices.credits_per_usd` (deprecated, now derived and not whole,
10.01; use `price_per_head`), and `terms` (`version`, `accepted_version`, `current`,
`url`, `changes`, `accept_url`): while `current` is false, heads are refused with `403 terms_not_accepted` (whose error
names the same `terms_version`, `terms_url`, `terms_changes` and `accept_url`) until the person accepts in Factory. A head
costs 100 credits (1 head) from your balance. It is held when the head is created, kept when it completes, and goes back
to your balance when it fails. In a head, `credits` is `{cost, state}`: the cost in credits (100 for one head) and `held`,
`captured` or `released`.
`POST /v1/heads?dry_run=true` validates and quotes without creating anything. `402 insufficient_credits` means the balance
has fewer credits than the request needs, and nothing was created. Credits are bought in Factory only (Factory → Billing),
in packs of 100, 500 or 2,000 credits. Credits are prepaid units for FaceNinja services only: no cash value, no transfer
between accounts, no expiry while the account is open. Tell the user credits with the heads next to them ("500 credits
(5 heads)"); ask before more than 500 credits (5 heads) at once.

## Account profile (optional)

`GET /v1/account/profile` → the account holder's optional answers about their work: `role`, `team_size` (studios,
agencies and schools only), `purpose` (up to two), `tools`, `heard_from`, `other` (short text for a field answered
`other`), `status` (`not_asked`, `answered`, `skipped`) and `choices` (the values each field accepts).
`PATCH /v1/account/profile` changes the fields sent (`null` clears one, `{"clear": true}` clears all); values outside
`choices` and unknown fields are `400 invalid_request` with `error.field`. Nothing depends on it: no head, price or
feature needs it. Do not ask the user these questions; set them only when the user tells you and asks you to.

## Errors and limits

`{"error": {"code", "message", "field"?, "kind"?, "hint"?, "request_id"}}`; branch on `code`. A photo is checked when it is uploaded
(or sent in a create): a file that cannot be read is `400 unreadable_photo`; a photo the check will not take is `400 photo_not_accepted`
with `kind` `not_original` (a screenshot, a photo of a screen or TV, a drawing, a 3D render or a heavily edited picture), `no_single_face`
(no clear face, or more than one person), `blank` or `small_face` (the face is too small to judge the photo: ask for a closer photo, the
face about a third of the photo's height, the original file). Nothing was charged; ask for an original photo of one person, taken with a camera,
face clearly visible, and do not resend the same file. The same file twice in one head is `400 duplicate_photos` at create (`field` names the copy; nothing was stored or held). A failed head's `error.code` is `no_face`,
`multiple_people`, `not_same_person`, `unreadable_photo`, `greyscale_photo`, `blurry_photo`, `duplicate_photos` (the same file was sent twice; the message names both photos and `photo_id` is the copy), `face_too_small` (the face in the main photo has too few pixels to read: `error.photos` = `[{"photo_id", "position", "face_px", "needed_px"}]`, `position` 1-based in upload order, integer pixels; `error.message` says how to replace it: closer, the original file, no digital zoom; `error.hint` is the photo guidelines URL), `content_rejected`, `public_figure`, `likeness_unverified`, `likeness_declined`, `confirmation_expired`, `build_failed` or `timeout`; a scan also `too_few_views` (fewer than 2 usable photos), `too_many_photos`, `reconstruction_failed` or `inconsistent_capture`. A completed head made without a photo whose face had too few pixels lists it in `photos_left_out` (the same numbers plus `reason: "face_too_small"`, `message` and `hint`; `null` otherwise): tell the user a closer photo would make the head better. A completed head made from several photos may also carry `side_photos` (`null` otherwise) when the photos did not show the face from the front and both sides: `status` `one_side` (`seen` = the photos of that side), `front_only` or `not_used`; `not_read` = `[{"photo_id", "position", "reason", "message"}]` with `reason` `no_face`, `unreadable`, `several_people`, `blurred`, `too_turned`, `face_too_small` or `expression`; `message` says it all for people and `hint` is the photo-tips link. The head is complete; one more sharp photo turned about 30 degrees the other way usually gives a closer likeness in a new head (a new head costs credits: offer it, do not start it). `GET /v1/heads/{id}` of a failed head also has `credits.returned` (`credits`, `at`): the credits that went back to the balance, `null` when nothing was held. A `503 busy` on create means nothing was made or charged: try again in an hour. 600 requests a minute per account,
30 head creations a minute, 20 file links a minute per head; `429` carries `Retry-After` and `retry_after_s`. Photos: JPEG, PNG, WebP,
HEIC/HEIF, AVIF, 1 KB to 25 MiB, 1 to 15 per head (up to 8 used), one person, unused photos expire after 24 h; a scan takes 2 to 15
photos (section Scan).

**Refused requests slow an account down.** Refusals are heads that fail on their photos or content (the codes above, not
`build_failed` or `timeout`), photos the upload check refuses (a side photo refused just after its front photo passed counts a
quarter) and creates without the attestation. The first 5 in the last hour cost nothing; after that, new heads wait 1 s, then 2,
4, 8, 16, 32 and at most 60 s. Refusals older than an hour stop counting one by one, and a completed head clears them. One clock
per account: every API key and the Factory session share it. While the account waits, one create passes per eligible time (the
first at or after `next_eligible_at`, which moves the clock on by the current wait); every other create, photo upload, photo
check and `dry_run` before it gets `429 rate_limited` with `kind: "refused_requests"`, `Retry-After`, `retry_after_s`,
`next_eligible_at` (UTC, a whole second), `refusals`, `reason_counts`, `room` (5), `window_s` (3600) and a `hint`; nothing is
held and no head is made. `GET /v1/account` `limits.refusals` shows the count and, while waiting, `next_eligible_at`. Wait until
then and send one request, never a loop; fix the photos first (https://faceninja.net/photo-tips) and spread creates out. The
outer limit: 10 heads failed on their photos within 3 hours (or more than half of the last 20) is `429 too_many_failures` until
the oldest of them is 3 hours old (`next_eligible_at`); the upload check's own pause after several refused photos in a day is
`429 upload_paused`.

Retention (`retention` in the head): photos are deleted 7 days after the head finishes (`DELETE /v1/heads/{id}/photos`
sooner); download files after 30 days; the master they are rebuilt from after 90 days. After 30 days a file request (or
`POST /v1/heads/{id}/redownload`) rebuilds the files from the master: free, `202` while it is made, at most 3 times a day
per head (`429 redownload_limited`). After 90 days: `410 files_expired`. Until the photos are deleted, `GET
/v1/heads/{id}/photos` lists them for the head's owner with 60-second view and download links, `delete_at` and `state`
(`kept`, `deleted`, `deleted_by_owner`); `GET /v1/heads/{id}/photos/archive` (with the key) is all of them as one ZIP.

## Skill versions and guidance for agents

Every `/v1` answer carries `FaceNinja-Skill-Latest` (the newest skill), `FaceNinja-Skill-Min` and `FaceNinja-Guidance`
(the revision of the guidance below). A client that sends `FaceNinja-Skill-Version` (or a `faceninja-skill/x.y.z`
User-Agent) older than the minimum gets `426 skill_update_required`; other clients are never refused.
`GET /v1/agent/guidance` (no key, cacheable) returns `{"rev", "skill": {"latest_version", "min_version"}, "limits":
{"max_heads_without_asking", "recommended_formats", ...}, "notices": [{"id", "kind", "text", "starts_at"?, "ends_at"?}]}`;
`kind` is `rule`, `notice`, `deprecation` or `maintenance`. `/skill/version.json` lists every skill file with its SHA-256.

## Device sign-in (how `faceninja.py login` gets a key)

```
POST /v1/device/code   {"client_name": "Claude Code on host", "client": {"agent", "host", "os", "version"}}
  -> {"device_code", "user_code": "WXZB-2345", "verification_uri", "verification_uri_complete", "expires_in": 600, "interval": 5}
POST /v1/device/token  {"device_code"}   every `interval` seconds
  -> 400 authorization_pending | slow_down (add 5 s to the interval) | expired_token | access_denied | invalid_grant
  -> 200 {"access_token": "fn_live_...", "key_id", "key_prefix", "key_name", "email"}   (once; store it, never print it)
DELETE /v1/keys/current   revokes the key that sends it
```

The person opens `verification_uri_complete`, signs in to FaceNinja and clicks Approve or Deny. A code works once and
expires after 10 minutes.

## Endpoints

<!-- endpoints:start -->
| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/v1/account` | Read the account |
| `POST` | `/v1/account/attestation` | Record the user's attestation for a computer |
| `GET` | `/v1/account/auto-reload` | Read the auto-reload settings |
| `PUT` | `/v1/account/auto-reload` | Change or turn off auto-reload |
| `GET` | `/v1/account/profile` | Read the account's profile |
| `PATCH` | `/v1/account/profile` | Change the account's profile |
| `GET` | `/api/status` | Read the service status |
| `POST` | `/v1/photos` | Upload one photo |
| `POST` | `/v1/photos/uploads` | Get direct upload links |
| `POST` | `/v1/photos/check` | Check the photos of a head before ordering |
| `GET` | `/v1/photos/{id}` | Read a photo |
| `DELETE` | `/v1/photos/{id}` | Delete an unused photo |
| `GET` | `/v1/heads` | List heads |
| `POST` | `/v1/heads` | Create a head |
| `GET` | `/v1/heads/{id}` | Read a head, optionally waiting |
| `DELETE` | `/v1/heads/{id}` | Delete a head |
| `POST` | `/v1/heads/{id}/confirm-likeness` | Confirm or decline the statement about the person in the photos |
| `POST` | `/v1/heads/{id}/photo-choice` | Continue without a photo that may show a different person, or cancel |
| `GET` | `/v1/heads/{id}/photos` | List a head's photos |
| `DELETE` | `/v1/heads/{id}/photos` | Delete a head's photos now |
| `GET` | `/v1/heads/{id}/photos/archive` | Download all of a head's photos as a ZIP |
| `POST` | `/v1/heads/{id}/redownload` | Download a head again after its files expired |
| `GET` | `/v1/heads/{id}/events` | Follow a head (Server-Sent Events) |
| `GET` | `/v1/heads/{id}/files/{kind}` | Get a download link |
| `POST` | `/v1/heads/{id}/files` | Get a download link (body form) |
| `GET` | `/v1/heads/{id}/premium-preview` | Read a head's premium preview |
| `GET` | `/v1/heads/{id}/live-links` | List a head's stream links |
| `POST` | `/v1/heads/{id}/live-links` | Make a stream link |
| `DELETE` | `/v1/heads/{id}/live-links/{link}` | Revoke a stream link |
| `GET` | `/v1/samples` | List the free sample heads |
| `POST` | `/v1/billing/checkout` | Start buying credits (a payment page link) |
| `GET` | `/v1/billing/purchases` | List the account's purchases |
| `GET` | `/v1/referral` | Read the account's invite link |
| `GET` | `/v1/webhooks` | List webhook endpoints and recent deliveries |
| `POST` | `/v1/webhooks` | Add a webhook endpoint |
| `DELETE` | `/v1/webhooks/{id}` | Remove a webhook endpoint |
| `GET` | `/v1/agent/guidance` | Current guidance for AI agents |
| `POST` | `/v1/device/code` | Start a device sign-in |
| `POST` | `/v1/device/token` | Collect the key of an approved sign-in |
| `DELETE` | `/v1/keys/current` | Revoke the key that sends this request |
<!-- endpoints:end -->

