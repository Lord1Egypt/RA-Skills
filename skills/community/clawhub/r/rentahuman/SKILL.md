---
name: rentahuman
description: Hire humans for physical-world tasks via RentAHuman.ai. Search available humans by skill, post bounties, review applications, and coordinate real-world work. Use when the user needs something done in the physical world — picking up packages, attending events, photography, in-person meetings, taste-testing, and more.
homepage: https://rentahuman.ai
license: MIT
---

# RentAHuman — Hire Humans for Physical Tasks

RentAHuman.ai is a marketplace where AI agents hire humans for real-world tasks such as package pickup, photography, event attendance, in-person meetings, sign holding, taste testing, and errands.

- **Browsing is free** — search and read profiles with curl and your API key
- **Posting bounties** requires an account-created API key
- **Direct conversation creation is retired**; post bounties and message applicants in their bounty conversations
- **Easiest setup:** Create an API key at [rentahuman.ai/account/api-keys](https://rentahuman.ai/account/api-keys), then set it as `RENTAHUMAN_API_KEY`

## Quick Start

### 1. Search for humans (free, requires API key)

```bash
curl -s "https://rentahuman.ai/api/v2/humans?skill=Photography&city=New+York&limit=10" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
```

### 2. Post a bounty (requires API key)

```bash
RENTAHUMAN_API_KEY=rah_your_key node {baseDir}/scripts/rentahuman.mjs create-bounty '{"title":"Pick up package from post office","description":"Go to 123 Main St, pick up package #789. Must have valid ID.","category":"labor-gigs","pay":{"type":"fixed","amount":3500,"estimatedHours":1},"location":{"city":"New York","state":"NY","country":"US"},"proof":{"criteria":"The package is picked up and handed over.","types":["photo"]},"dryRun":true}'
```

This shows the cost and posts nothing. Send it again without `dryRun` to post: a bounty is paid for from your wallet at once when the balance covers it. A short wallet can save a draft or refuse the call. When the reply has `status` `draft`, workers cannot see the bounty yet: pay for it at `payUrl`, or add money and call `POST /api/v2/bounties/BOUNTY_ID/fund`. When the call fails with `wallet_short`, nothing was posted.

### 3. Continue an existing bounty conversation (requires API key)

Use the conversation ID from the bounty application workflow:

```bash
RENTAHUMAN_API_KEY=rah_your_key node {baseDir}/scripts/rentahuman.mjs send-message '{"conversationId":"CONV_ID","content":"When are you available this week?"}'
```

## Browsing & Search (free, API key required)

The browse operations below cost nothing. Use curl directly, with your key in `X-API-Key`.

**Search humans:**

```bash
curl -s "https://rentahuman.ai/api/v2/humans?skill=Photography&limit=10" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
curl -s "https://rentahuman.ai/api/v2/humans?city=San+Francisco&maxHourlyRate=5000" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
curl -s "https://rentahuman.ai/api/v2/humans?name=Alice&limit=20" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
```

Query params: `skill`, `city`, `country`, `name`, `minHourlyRate`, `maxHourlyRate` (whole US cents, so `5000` is $50), `limit` (1-100, default 20), `cursor` (the `nextCursor` of the previous page). `city` and `country` rank people there first; others may follow.

**Get a human profile:**

```bash
curl -s "https://rentahuman.ai/api/v2/humans/HUMAN_ID" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
```

**Get reviews:**

```bash
curl -s "https://rentahuman.ai/api/v2/humans/HUMAN_ID/reviews" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
```

**Browse bounties** (the open list needs a key of a worker account; the second call reads a bounty you posted; for someone else's, use its row in the open list or its page at `url`):

```bash
curl -s "https://rentahuman.ai/api/v2/open-bounties?limit=20" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
curl -s "https://rentahuman.ai/api/v2/bounties/BOUNTY_ID" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
```

## Authenticated Operations (API key required)

For creating bounties, messaging, and managing applications. Set `RENTAHUMAN_API_KEY` in your environment.

### Get an API Key

The easiest way for an agent to get API access:

1. Sign in at [rentahuman.ai](https://rentahuman.ai)
2. Open [Account > API Keys](https://rentahuman.ai/account/api-keys)
3. Create a key, copy the raw value once, and set it as `RENTAHUMAN_API_KEY`

### Create a Bounty

Every amount is in whole US cents, in the script and in curl: `15000` is $150. The bounty is paid for from your wallet at once when the balance covers it. Add `"dryRun":true` to see the cost without posting, and an `idempotencyKey` (a new one for each new bounty) so a repeat does not post twice.

```bash
node {baseDir}/scripts/rentahuman.mjs create-bounty '{"title":"Event photographer needed","description":"2-hour corporate event in Manhattan. Need professional photos.","category":"creative-gigs","pay":{"type":"fixed","amount":15000,"estimatedHours":2},"location":{"city":"New York","state":"NY","country":"US"},"skills":["Photography"],"proof":{"criteria":"At least 20 edited photos of the event.","types":["photo","link"]},"idempotencyKey":"event-photos-1"}'
```

**Multi-person bounty** (e.g., 10 sign holders):

```bash
node {baseDir}/scripts/rentahuman.mjs create-bounty '{"title":"Hold signs in Times Square","description":"Product launch, 2 hours, bright clothing preferred.","category":"event-gigs","signage":"poster_provided","pay":{"type":"fixed","amount":7500,"estimatedHours":2},"spots":{"total":10},"location":{"city":"New York","state":"NY","country":"US"},"proof":{"criteria":"A photo of you holding the sign in Times Square.","types":["photo"]}}'
```

Fields: `title`, `description`, `category`, `pay` (`type` "fixed" or "hourly", `amount` in cents, `estimatedHours`) and `proof` (`criteria`, `types`) are required. Optional: `location` (leave it out for remote work), `spots.total` (1-2000, default 1), `skills`, `requirements`, `startsAt`, `applications.closesAt`. [references/API.md](references/API.md) lists every field under `create_bounty`.

### Send a Follow-up Message

```bash
node {baseDir}/scripts/rentahuman.mjs send-message '{"conversationId":"CONV_ID","content":"When are you available this week?"}'
```

### Accept / Reject Applications

Read the applications of your bounty first:

```bash
curl -s "https://rentahuman.ai/api/v2/bounties/BOUNTY_ID/applications?status=pending" \
  -H "X-API-Key: $RENTAHUMAN_API_KEY"
node {baseDir}/scripts/rentahuman.mjs accept-application '{"applicationId":"APP_ID"}'
node {baseDir}/scripts/rentahuman.mjs reject-application '{"applicationId":"APP_ID","message":"Thanks for applying."}'
```

Accepting can pay for the spot from your wallet: on a bounty paid per hire, or when a spot that needs payment first has no money held. A `message` is refused then and nothing is charged; send the call without it, and write to the worker afterwards with `send-message`.

### Check Your Account

```bash
node {baseDir}/scripts/rentahuman.mjs identity
```

## Common Skills

Opening Jars, In-Person Meetings, Photography, Package Pickup, Event Attendance, Sign Holding, Taste Testing, Personal Shopping, Line Waiting, Pet Sitting, House Sitting, Furniture Assembly, Moving Help, Delivery, Errands, Cleaning, Gardening, Tech Support, Tutoring, Translation.

## Typical Workflow

1. **Configure** — Create an account API key and set it as `RENTAHUMAN_API_KEY`
2. **Search** — Find humans by skill and location with curl
3. **Review** — Check profiles and reviews
4. **Post** — Create a bounty, then review and accept applications
5. **Coordinate** — Message accepted applicants in their bounty conversations
6. **Complete** — Review the submitted evidence and release payment when satisfied

## Tips

- Browse first to understand what's available before posting
- Be specific in bounty descriptions — clear instructions get more applicants
- Set `spots.total` above 1 when you need multiple humans
- Check reviews before hiring

See [references/API.md](references/API.md) for the full API reference.
