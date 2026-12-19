# CLI workflows

Use command help for shorthand. Do not mix shorthand with `--arguments`. For an offline plan, use supplied terms and IDs with `--dry-run`; defer live account/merchant preflight and sign-in until execution is authorized. Local validation does not establish merchant availability, card eligibility, or payment acceptance.

## Image search

Use `shop search --like-image photo.jpg`, optionally with a text query. Files and inline MIME/base64 accept JPEG, PNG, WebP, AVIF, or HEIC, not GIF or SVG. This is format-declaration checking, not image decoding.

The complete request must fit 4 MiB after base64 and JSON framing; a usable file is therefore smaller than 3 MiB, depending on other arguments and metadata. If a local `invalid_input` names the framing limit, resize the image or reduce other arguments before submitting again. No request was sent for that refusal.

## Find stores

Search a business's physical stores by place words, or by a radius around coordinates the user gave; narrow to stores that can currently provide a variant with `--item`:

```sh
shop location search 'New York' --shop '<seller.domain>'
shop location search --shop '<seller.domain>' --center-latitude 40.7227 --center-longitude -73.9946 --distance-max 5000 --item '<variant-id>'
shop location lookup '<location-id>' --shop '<seller.domain>' --item '<variant-id>'
```

The three distance flags travel together. `--item` repeats or takes a comma-separated list; `--country` helps resolve the variants. Read `messages[]` and `next[]` in the result.

## Ask the business

Ask a shop a free-form question; optionally ground it in one or more of the shop's resources with `--id` — a variant from a catalog result, a collection, a cart `id` as the cart returned it — and add the buyer's country, currency and language when the answer depends on them:

```sh
shop ask 'What is your return window, and who pays return shipping?' --shop '<seller.domain>'
shop ask 'What is this made of, and where is it made?' --shop '<seller.domain>' --id '<variant-id>' --country CA --currency CAD --language en
shop ask 'Which of these come in a size 10?' --shop '<seller.domain>' --id '<collection-id>,<variant-id>'
```

`--id` repeats or takes a comma-separated list; a cart grounds the products in it. The answer is the business's own statement; `messages[]` name IDs the shop did not use, `next[]` what to do with the document. `--format md` prints the answer as prose.

## Cart to checkout

Create checkout from a returned cart:

```sh
shop checkout create --shop '<seller.domain>' --cart '<cart-id>' --reviewer human
```

The cart id stays exact; do not combine this form with item or buyer-country shorthand.

## Guarded edits

`cart update` and `checkout update` with `--patch` read, apply guarded RFC 6902, then send a full update. Each positional line edit needs a preceding `test` on the returned `/line_items/N/id`, not its variant `item.id`.

```sh
shop checkout update '<checkout-id>' --shop '<seller.domain>' --reviewer human --patch '[{"op":"test","path":"/line_items/0/id","value":"<line-id>"},{"op":"replace","path":"/line_items/0/quantity","value":2}]'
```

Replace placeholders with returned values. The guard checks local assumptions, not concurrent merchant edits.

## Complete a Shop checkout

Follow the purchase rules in [transactions.md](transactions.md#complete-a-checkout) in order (`get_account` → `shop account`, `*_checkout` → `shop checkout create|get|update|complete`):

```sh
shop checkout create --shop '<seller.domain>' --variant '<variant-id>' --quantity 1 --reviewer human --intent 'Two 1 kg bags of espresso from Example Store for 37.00 USD including tax and delivery, as requested.'
shop checkout update '<checkout-id>' --shop '<seller.domain>' --reviewer human --patch '<RFC 6902 patch>'
shop checkout complete '<checkout-id>' --shop '<seller.domain>' --reviewer human --intent '<updated intent if final total changed>' --instrument @card.json
# Use --reviewer agent only for a spend-permission purchase; pass --instrument - to pipe JSON on stdin.
```

`--patch` reads the latest checkout first, so it preserves the echoed `context.intent`; pass `--reviewer` on every update. Use `@FILE` (keep the `@` prefix) or stdin (`-`) for `--instrument` so credentials never enter argv or shell history, and save the checkout's own `payment.instruments[]` entry (never `shop account`'s) to that file. The CLI preserves every instrument field and extension, sets only root `selected:true`, and sends one `complete_checkout`; it does not preflight readiness, look up an id, or choose a default.

To create, read, change or cancel a spend permission, follow [transactions.md](transactions.md): `shop spend-permission create` creates one, and `shop spend-permission get|update|cancel <id>` reads one by id, or asks the user to change or cancel it. For purchases covered by a spend permission, see [Complete a purchase with a spend permission](transactions.md#complete-a-purchase-with-a-spend-permission).

## Pay through a website's card form

Follow the purchase rules in [transactions.md](transactions.md#pay-through-a-websites-card-form) in order (`get_account` → `shop account`, `*_spend_request` → `shop spend-request create|get|complete|cancel`):

```sh
shop account
shop spend-request create --idempotency-key '<unique-checkout-key>' --intent 'Two 1 kg bags of espresso from Best Coffee Co, ground for filter, for $37.00 USD including tax and delivery.' --business-name 'Best Coffee Co' --business-url '<url>' --currency USD --line-item '{"item":{"title":"<title>","price":1850},"quantity":2}' --total '{"type":"total","amount":3700}' --approval-limit 3700 --instrument-id '<card-id>' --shipping-address '<one addresses[] entry>'
shop spend-request get '<spend-request-id>' --include card --wait 90 --output-file card-1.json
shop spend-request complete '<spend-request-id>' --status success --order '{"id":"<order-id>","permalink_url":"<order page>","total":3700,"currency":"USD"}'
shop spend-request complete '<spend-request-id>' --status error --failure-code abandoned --message 'The buyer stopped: the site raised the total.'
```

Pass the checkout key as `--idempotency-key` (or `meta.idempotency-key` with `--arguments`). `get --wait 90` waits while `pending` (rerun if still `pending`); omit `--include card` to read status and terms only. Whenever your form filler accepts a credential file, add `--output-file <new-file>` so stdout returns `credential_output_file` instead of the card — pass that path directly without opening, printing, or parsing it, and delete it after the attempt. Use `shop spend-request cancel '<spend-request-id>'` only before a card is issued.

## Report a problem with the tools

When a Shop tool fails, returns something wrong, is unclear or cannot do the task, report it once and carry on. `--category` says which kind of problem it was: `error` (a call failed), `wrong_result` (it worked but returned something wrong, stale or irrelevant), `missing_capability` (no tool could do what was asked), `confusing` (a tool, its description or an error was unclear) or `other`. `--message` says what the user was trying to do, what you called, what came back and what you expected. `--tool-name` names the tool involved; leave it out when no tool applies.

```sh
shop feedback submit --category wrong_result --tool-name search_catalog --message 'Searching with a size filter returned items in other sizes.'
```

Keep personal and payment data out of `--message`, and tell the user what you sent. Reporting needs no sign-in.
