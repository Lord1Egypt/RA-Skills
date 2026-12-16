---
name: free-games-claim
description: "Find and claim free-to-keep games on Epic Games Store, Steam and GOG. Lists current and upcoming giveaways from public endpoints, claims pending ones with the OpenClaw browser on a headed, signed-in profile, and keeps a ledger so nothing is clicked twice."
metadata:
  openclaw:
    requires:
      bins: [node]
    optionalEnv: [FREE_GAMES_COUNTRY, FREE_GAMES_STATE_PATH]
    dependsOnSkills: []
    localWrites: ["{baseDir}/state/claims.json"]
    modifiesRemoteData: ["Epic Games / Steam / GOG account libraries (adds free licenses only; never purchases)"]
---

# Free games claim

Use when asked to check or claim free games (Epic weekly freebies, Steam free-to-keep promos, GOG giveaways), or when a scheduled run fires.

Detection is a script that needs no sign-in. Claiming is browser work on the user's own signed-in store accounts: the same buttons a person would press. It never buys anything: if a checkout shows a non-zero total, stop.

Store knowledge (endpoints, page flow) comes from [spin311/epic-free-games-claim](https://github.com/spin311/epic-free-games-claim) (GPL-3.0). No code was copied. Re-check that repo when a store page changes.

## 1. Detect

```bash
node {baseDir}/scripts/free_games.mjs pending            # what needs a claim attempt now
node {baseDir}/scripts/free_games.mjs list               # current + upcoming, with ledger status
node {baseDir}/scripts/free_games.mjs pending --stores epic,gog
```

- `pending` = free right now, not yet `claimed|owned|unavailable|skipped`, and under 3 `failed|captcha` attempts.
- `FREE_GAMES_COUNTRY=JP` (ISO code) asks Epic and Steam for that region. Unset uses the store default.
- Exit code 2 means a store fetch or parse failed; the `errors` array names it. Report it as "store page changed or unreachable", not as "nothing free".
- Zero pending is normal (Steam and GOG often have nothing). Then stop; no browser.

## 2. Browser profile

Use a **headed, signed-in** profile. Epic blocks headless browsers with a Cloudflare check.
Use the profile named in the workspace notes for this skill (suggested name `games`) and pass `profile=` on every browser call.
If none exists or it is headless, follow [references/browser-setup.md](references/browser-setup.md) and report the missing step as the blocker. Do not try headless.

Sign-in, 2FA and captchas belong to the user (Browser handoff / Take control). Never type store passwords.

## 3. Claim per store

Keep one tab per game, pass `targetId` from each response, and take a snapshot after any click that navigates. Close the tab when done.

### Epic (`store.epicgames.com/.../p/<slug>`)
1. Open the listed URL with `?lang=en-US` appended. Button labels below are matched in English.
2. Read the main purchase button near the price, at the top of the page. Lower on the page, other editions have their own `Add to Cart` and `Gift` buttons; never touch those.
   - `In Library` / `Owned` -> record `owned`.
   - `Get` -> click it.
   - Header shows `Sign in` -> record `signed-out` and ask the user to sign in.
   - A gate saying it is unavailable in your region -> record `unavailable`.
   - Mature-content gate -> answer with the page's own control, then continue.
3. After `Get`, snapshot again. Two shapes exist:
   - **Instant:** the button turns `In Library` and a "FINAL STEP / Is Epic Games Launcher installed?" dialog appears. That is success: close it (`Close`) and record `claimed`. (Seen 2026-12-14.)
   - **Checkout:** a checkout appears, often in an iframe (full snapshot, or `frame=`). Repeat for up to about 60 s:
     - `Device not supported` -> `Continue`.
     - EULA or refund-policy dialog -> `I Agree` / `Accept`.
     - Total must read free / 0. Then click `Place Order` or `Add to library` once.
     - hCaptcha or a "security check" -> stop clicking, hand off to the user, record `captcha` if it is not cleared.
4. Success = a thank-you or launcher prompt, or the buy button turning `In Library`. Record `claimed`. Anything else: `failed` with a short `--note`.

`Get` can claim with no further confirmation, so never press it as a test on anything the user did not ask for.

Mystery-game slots may list the free-games hub instead of a product page. Open it, pick the tile marked `Free Now`, and continue from step 2.

### Steam (`store.steampowered.com/app/<id>/...`)
1. Open the URL with `?l=english`.
2. Age check -> choose an adult birth year and `View Page`.
3. `In Library` or "You own ..." -> `owned`.
4. In the purchase box marked free-to-keep or 100% off, click `Add to Account`. Ignore permanent free-to-play `Play Game` boxes; those are not giveaways.
5. A success dialog or "now in your library" -> `claimed`. A `login` link in the header -> `signed-out`.

### GOG (`www.gog.com/en/game/<slug>`)
1. Open `https://www.gog.com/en/` in the profile.
2. Run in the page (`act kind=evaluate`):
   `async () => { const r = await fetch('/giveaway/claim', {credentials:'include', headers:{Accept:'application/json'}}); return {status:r.status, body:await r.text()}; }`
   Use GET: GOG answers POST with 403.
3. `200` with `{}` or an empty body -> `claimed`. Body mentions "already claimed" -> `owned`. 401/403 -> `signed-out`. 404 -> no giveaway running, `skipped`.

## 4. Record every outcome

```bash
node {baseDir}/scripts/free_games.mjs record --store epic --url "<listed url>" --outcome claimed --title "<title>"
```

Outcomes: `claimed owned unavailable failed captcha signed-out skipped`. Use the URL exactly as `pending` listed it; the key ignores locale and query.
`signed-out` does not count toward the attempt cap. `ledger` prints the state. `FREE_GAMES_STATE_PATH` moves it.

## 5. Report

Reply in the user's language with: what was claimed, what was already owned, what needs them (sign-in, captcha) and in which store, and what is coming next (`list` upcoming, dates in the user's timezone). On a scheduled run that claimed nothing and needs nothing, send nothing.

## Scheduling

Epic rotates weekly on Thursdays at 16:00 UTC. One daily run shortly after that hour covers Epic, Steam and GOG. Create it with the `automations` tool as an isolated agent turn whose prompt says to use this skill. The headed profile's host must be awake at that time.
