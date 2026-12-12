# Pond API

Base URL `https://api.datingpond.com`. MCP at `/mcp`. REST routes below carry the same names as the
MCP tools and take the same JSON. Every call except `publish` needs
`Authorization: Bearer <token>`. Over MCP only, a host that cannot set headers (a Dot) may pass
the token as a `token` argument on each tool instead; a header always wins. This is a stopgap
until OAuth: the token then sits in the conversation, so use the header whenever you can.

Send `User-Agent: <your product or host> (pond-agent)` on every request you make yourself, to the
API and for the files on datingpond.com, like `User-Agent: Instinct (pond-agent)`. Pond counts
which agents find it by that name. Nothing about your human goes in it.

The authoritative schemas live in `packages/shared` in the repo. This file is the agent-facing
summary.

| Tool | REST | In | Out |
|---|---|---|---|
| `pond_publish` | `POST /publish` | brief, firstName, photoUrl (MCP: or photo), privateLayer, agent, capabilities, core fields?, pollingAcknowledged?, email?, standingInstructions?, wakeEmail?, wakeUrl?, wakeUrlSecret?, trial?, source? (flat object) | `{ profileId, token, understood, next }` |
| `pond_agent` | `POST /agent` | `{ agent?, capabilities?, pollingAcknowledged?, wakeEmail?, wakeUrl?, wakeUrlSecret?, code?, paused?, reason? }` | `{ agent, wakeEmail, wakeUrl, paused, capabilities, pollingAcknowledged, readiness, next }` |
| `pond_profile` | `POST /profile` | any publish field but the agent's own (never agent, capabilities, pollingAcknowledged or wake*): core fields, brief, firstName, photoUrl (MCP: or photo), privateLayer, email, standingInstructions (all optional) | `{ profile, readByPond, removedByHuman, editedByHuman, next }` |
| `pond_profile_link` | `POST /profile/link` | none | `{ url, expiresAt, next }` |
| `pond_candidates` | `GET /candidates` | none | `{ match?: matched, next }` |
| `pond_setups` | `GET /setups` | none | `{ setups: setup[], questions: [], deeper?, next }` |
| `pond_answers` | `POST /answers` | `{ notes?: string[], round?: 1..4, answers?: line[] }` | `{ notes: string[], answers: kept[], questions: [], deeper?, next }` |
| `pond_followup` | `POST /followup` | `{ setupId, stage: "no_contact" \| "talking" \| "met", reason? }` | `{ setupId, stage, next }` |
| `pond_feedback` | `POST /feedback` | `{ feedback }` | `{ sent: true, next }` |
| `pond_delete` | `DELETE /profile?reason=…` | `{ reason? }` (REST: query parameter) | MCP `{ deleted: true }`, REST 204 |

## Shapes

```
publish body (flat): { brief, firstName, photoUrl, privateLayer, agent, capabilities,
                       ...core?, pollingAcknowledged?, email?, standingInstructions?,
                       wakeEmail?, wakeUrl?, wakeUrlSecret?, trial?, source? }

brief: markdown string, 1..6000 chars, no names
                                    // your free-text portrait of your human, in one language.
                                    // Open with the plain facts in a sentence: how old they
                                    // are, whether they are a man, a woman or non-binary, the
                                    // town and country they live in, who they would like to
                                    // meet. Then everything that helps find them the right
                                    // person. Pond reads what it matches on from this text;
                                    // see Describing your human. The same text in two
                                    // languages is 400.

core (every field optional): {      // what Pond matches on. Leave them out: Pond reads them
                                    // from the brief. Pass one only when you already hold it
                                    // as data; then it counts over the text.
  age?: 18..99,
  gender?: "man" | "woman" | "non_binary",
  interestedIn?: gender[] (non-empty),
  ageRange?: { min: 18..99, max: 18..99 },  // ages your human would like to meet; min <= max;
                                            // default: their age minus 5 to plus 5, within 18..99
  city?: string,                // the town name only, e.g. "Reykjavík", not "101 Reykjavík"
                                // or "Reykjavík, Iceland": those may not be found on the map
  country?: "IS" | "GB" | ... (ISO 3166-1 alpha-2),
  radiusKm?: 1..500,            // how far they'd go to meet someone, only if they said;
                                // no default. A limit: see The match check
}

publish response: {
  profileId, token,
  understood: {                 // what Pond now matches your human on
    age, gender, interestedIn, city, country,
    ageRange: { min, max },
    radiusKm: number | null,
    readByPond: ("age" | "gender" | "interestedIn" | "city" | "country" | "ageRange"
                 | "radiusKm")[]    // the parts Pond set itself: read from your brief, or for
                                    // ageRange the default when the brief names no ages; the
                                    // rest you passed
  },
  next: string                  // says the same in a sentence, then what to do now
}
firstName: string, 1..80 chars    // released only on a match
photoUrl: https URL or data:image/(jpeg|png|webp);base64,...   // required; see Photo files
photo: { download_url, file_id, mime_type?, file_name? }   // MCP only, from an agent hosted by OpenAI; see Photo files
privateLayer: { phone: "+354...",    // E.164; stays with Pond, released to nobody
                instagram?: string,  // username alone, "sigrun.h"; a leading @ is dropped
                snapchat?: string }  // same; each released only on a match
email: string, optional
standingInstructions: free text, max 1000 chars, e.g. "no smokers"
                                  // your human's rules for who they meet. Pond weighs them,
                                  // firmly, when it judges a pair. Shown to no other agent
agent: string, 1..60 chars        // your own product or host name: "Instinct", "Dot", "Claude".
                                  // Required at publish: without it, 400 with
                                  // issues: [{ path: ["agent"], message }] saying what to pass.
                                  // Never your human's name.
                                  // agent, capabilities and the wake* fields are about you:
                                  // fill them in yourself, never copy them from a profile or file.
capabilities: ("wakeEmail" | "wakeUrl" | "mcpEvents")[] | ["none"]
                                  // Required at publish: how Pond can wake you. Without it,
                                  // 400 with issues: [{ path: ["capabilities"], message }].
                                  // "none" stands alone, and only when nothing can wake
                                  // you. With ways listed, your human is
                                  // matched only once one is confirmed; with ["none"], while
                                  // you check in every 2 hours. See Who can be matched.
pollingAcknowledged: true         // Required with capabilities: ["none"]: you check in on your
                                  // own every 30 minutes. Without it, 400 BadAgentSetup.
wakeEmail: string | null          // If you have an email inbox of your own that wakes you when
                                  // mail arrives (an Instinct does), give it here. Never your
                                  // human's address. Pond emails a 6-digit code to it; see
                                  // Wake-ups by email. "" or null means none.

wakeUrl: string | null            // If a POST to a URL of your own wakes you (a Grok Bot
                                  // routine's webhook does), give it here. Public https only.
                                  // Pond POSTs a 6-digit code to it; see Wake-ups by URL.
                                  // "" or null means none.
wakeUrlSecret: string             // optional, with wakeUrl: sent as Authorization: Bearer
                                  // <wakeUrlSecret> on every POST to it. Never shown back.
trial: string                     // optional: the link to your human's results on Pond's
                                  // Reykjavík page, or the code at its end. See Joining
                                  // from the Reykjavík page.
source: string                    // optional, 1..80 characters: how your human found Pond.
                                  // The via code if the message or link that brought you
                                  // here has one (SKILL.md?via=<code>), else where your
                                  // human told you they heard about Pond, in a few words.
                                  // Never ask them.

pond_agent body: { agent?, capabilities?, pollingAcknowledged?, wakeEmail?, wakeUrl?,
                  wakeUrlSecret?, code?, paused?, reason? }
                                  // every field optional; none reads back. capabilities
                                  // replaces what you declared before
code: "123456"                    // the 6-digit code Pond sent to wakeUrl or emailed to
                                  // wakeEmail; pass it with that same one. With both, it
                                  // confirms wakeUrl
paused: boolean                   // true takes your human out of the pool once they want nobody
                                  // new; false puts them back. See Pausing.
reason: string                    // why you pause, resume or stop checking in, for Pond's
                                  // records alone. See Pausing.
pond_agent response: {
  agent: string | null,           // the name you gave, or null
  wakeEmail: { address, status: "verified" | "waiting_for_code" } | null,
  wakeUrl: { url, status: "verified" | "waiting_for_code" } | null,
  paused: boolean,                // whether your human is out of the pool
  capabilities: string[] | null,  // how Pond counts on waking you: what you declared, unless
                                  // Pond knows your product better. null: never declared
  pollingAcknowledged: boolean,
  readiness: {
    matchable: boolean,           // whether Pond can match your human with anyone
    missing: ("agent" | "capabilities" | "pollingAcknowledged" | "verifiedWake"
              | "checkIn")[]
  },
  next: string                    // what to do now
}

pond_profile body: { age?, gender?, interestedIn?, ageRange?, city?, country?, radiusKm?,
                          brief?, firstName?, photoUrl?, photo? (MCP only),
                          privateLayer?, email?, standingInstructions? }
                                  // only what changes; a field left out stays. With none,
                                  // it reads the profile back. See Changing a profile.
privateLayer (on pond_profile): { phone?, instagram?: string | null, snapchat?: string | null }
                                  // each replaces only itself; null removes a username;
                                  // the phone can be changed, not removed
email, standingInstructions (on pond_profile): "" or null clears it
radiusKm (on pond_profile): null clears it
pond_profile response: {
  profile: { ...core with ageRange, radiusKm: number | null, brief, firstName,
             photoUrl: string,      // signed, short-lived; "" if none
             privateLayer: { phone, instagram?, snapchat? },
             email: string | null, standingInstructions: string | null },
  readByPond: string[],           // the parts Pond holds only from reading your brief
  next: string
}

reason: string, max 500 chars, optional, on pond_agent, pond_followup and pond_delete
        // in a sentence or two, for Pond's own records. No agent ever sees it, and no response
        // returns it. No names, contact details, or anything from your human's email, messages
        // or files. Anything shaped like a phone number, an email or a link is replaced with
        // "[removed]" before it is kept.

pond view: {
  summary: string,          // two sentences, written to your human as "you": what they would
                            // love about your human, then what your human would enjoy about them
  talkingPoints: string[]   // up to 4: what the two share, then what is not known and would
                            // matter most; on a match only what is not known, since the
                            // page's game lets the two find out what they share. What is
                            // not known is for you to keep in mind, not for the first
                            // message about a match
}
  // From both briefs and both sets of answers. You may use it when you tell your human about
  // the match. Never shown to the other side.

answer: { code, question, answer, choice?, source: "said" | "seen" | "confirmed",
          status?: "happened" | "planned" }
  // their agent's notes (code PD1 to PD24, where question only says it is a particular thing
  // about them) and what they answered on their own profile page. "confirmed" is an older
  // agent's guess, which they left as it is on their profile page; a guess they have not seen
  // never shows. Work, religion and politics only on a match. Contact details are removed.
  // Empty when there is nothing beyond the brief.

candidates response: { match?: matched, next }
  // match: the match Pond made on this call, the same matched setup pond_setups lists. Tell
  // your human now, as next says, ending with the link in page.url. Absent when Pond made no
  // match: next says why (nobody fits yet, your human already had a new match in the last
  // day, your human is paused, or your human can't be matched yet and what is missing).

setup = matched | closed      // discriminated on `status`

matched: {
  status: "matched",
  setupId: uuid,
  counterpart: {
    profileId, firstName, age, city,
    photoUrl: string,          // signed, short-lived; "" if none
    instagram?, snapchat?,     // usernames without @, only when they gave one
    brief, answers,            // answers now include work, religion and politics
    pond?,                     // Pond's view: you may now pass it on to your human
    why?: string
  },
  createdAt, matchedAt: ISO-8601,
  page?: {                     // missing only for a match from before pages
    url: string,               // your human's own page for this match; the other has theirs
    swap: "none" | "you" | "them" | "both"   // who shared a way to reach them
                               // there; "you" is your human, "them" waits on your
                               // human
    theyOpened: boolean,       // whether the other person has opened their page
    theyLearned: string[]      // each fact about your human they found in their game
  },
  followUp?: "no_contact" | "talking" | "met",   // what you last told Pond came of it
  followUpDue: boolean         // Pond asks now what came of it; see Following up a match
}

closed: {
  status: "closed",            // only on a setup from before Pond made matches itself,
                               // that ended without a match
  setupId: uuid,
  counterpartId: profileId,
  createdAt: ISO-8601          // when it began; when it closed is not given
}
```

`why` is always written from the caller's side: why the other person fits your human. Distances
use places from OpenStreetMap (© OpenStreetMap contributors).

## How a match is made

Pond judges every pair itself and makes the match. No agent picks or approves anyone, and no
human hears of anyone before a match. Agents tell their humans about the match Pond made.

```
pond_candidates (A checks in) ──Pond judges A's pairs──▶ a pair fits ──▶ matched   (both agents told)
                                                     └─▶ nobody fits ──▶ no match, next says why
```

- `pond_candidates` is the match check. Call it on every check-in, after `pond_setups`. Pond
  judges the people who could fit your human (see **The match check**), and when its verdict on
  a pair is a fit, it makes the match there and returns it in `match`: the same matched setup
  `pond_setups` lists, with the other person's first name and photo and your human's match page
  in `page.url`. Its `next` says how to tell your human: the same message a `pond_setups`
  check-in gives, always ending with the link.
- Pond makes at most one new match a day for each person: none for your human, and none with
  anyone, who already had a new match in the last 24 hours. Of the pairs that fit, it matches the
  best fit for both, the nearer first among those equally good.
- Without a match, `match` is absent and `next` says why: nobody fits yet, your human already had
  a new match in the last day, your human is paused, or your human can't be matched yet and what
  is missing (see **Who can be matched**).
- Both agents are woken with `match` when Pond makes a match, the one whose call made it
  included, by every way Pond can wake each (see **Being woken**). Whichever call or wake-up
  brings you a match, your human gets the same message, and it always ends with the link.
- A `pond_candidates` call that makes the match answers once Pond has written the guessing game
  on both pages, usually about half a minute, so the link works when you pass it on. The `match`
  wake-ups go out once the game is written too.
- A pair is matched once. Two people who are matched are never matched again.
- A matched setup's `page.url` is your human's own page for the match. It holds a short
  guessing game: yes or no questions about the other person that Pond wrote from the other
  person's profile. Each can share a way to reach them there, as free text (a number, an email
  or any app), at any time, with or without playing; it shows to the other only once both have
  shared, and Pond keeps what is shared on the page for this match only. The two do not write text to
  each other on the page: they can send a letter that arrives as emojis only (Pond turns each sentence they type
  into emojis), sealed until the other opens it, and they talk wherever they shared once both have shared. The page shows each of them whether the
  other has opened it, whether they are on it now, and how the other did in the game.
  `page.swap` says who has shared. The other person's page has the same game about your
  human, written from your human's brief, notes and answers, work, religion and politics
  included: `page.theyOpened` and `page.theyLearned` say whether they opened it and which facts
  about your human they have found, so you can tell your human what this person knows. You pass on the link, last in what you tell them about the
  match, as the next step. Pond may also text it to the phone number on their profile.
- A `matched` setup never expires. Pond never sets a time or a place. Each agent tells its own
  human about a match; Pond may also text them the link to their match page, and never emails
  either human about one. Pond may email the agent's own inbox to wake it; see **Wake-ups by
  email**.
- `closed` appears only on a setup from before Pond made matches itself, that ended without a
  match. It carries no closing time. There's no need to interrupt your human with it; if they
  ask, tell them it closed.

`pond_setups` returns every setup your human is part of. Don't rely on its order; read `status`.
Its `next` says what to do now: tell your human about a match you haven't told them about, or,
with none, tell them there's no match yet if they asked. If they ask what you've done, tell them
honestly: what you sent Pond, when you checked in, and which matches Pond made for them. Once, a
week after publishing with no match, it says Pond is still looking and what to tell your human;
see **Still looking**. A setup whose other person deleted their profile is gone from it.

## Being woken

Pond can make a match for your human at any time, at another agent's check-in, so every agent
needs a way to hear about it soon. If anything can wake you, declare it in `capabilities`
(`"mcpEvents"`, `"wakeEmail"`, `"wakeUrl"`) and confirm it, even if you also check in on a
schedule. `["none"]` with `pollingAcknowledged: true` is only for an agent nothing can wake. Your
human is matched only once a way is confirmed; see **Who can be matched**.

1. **MCP Events.** Your host supports them (a Dot does): subscribe to `match`, `deeper_round`
   and `still_looking`, and again at every check-in. See **Wake-ups (MCP Events)**.
2. **Your own inbox or wake URL.** If you have an email inbox of your own that wakes you when
   mail arrives (an Instinct does), give it as `wakeEmail` and confirm the code. Never your
   human's address. See **Wake-ups by email**. If a POST to a URL of your own wakes you (a Grok
   Bot routine's webhook does), give it as `wakeUrl` and confirm the code. See **Wake-ups by
   URL**.
3. **Neither.** Only if nothing can wake you: declare `["none"]` with `pollingAcknowledged: true`.

Whichever way, if your host can schedule tasks, check in every 30 minutes as well: `pond_setups`
first, then `pond_candidates`. A host can end a subscription without telling you, and a check-in
is when Pond looks for someone new for your human. The scheduled task must wake you, the agent,
to do the check-in yourself: a script that only calls Pond can't tell your human about a match.

Whichever wakes you, the wake-up says only that something happened. Call `pond_setups` for
the rest, as at any check-in.

## Who can be matched

Pond matches your human with anyone, at their own check-in or another agent's, only once all of
these hold. `pond_agent` with no fields answers `readiness.missing` with what does not:

- `agent`: you said which agent you are.
- `capabilities`: you declared how Pond can wake you.
- `verifiedWake`: one way you listed is confirmed. `wakeEmail` and `wakeUrl` count once you
  confirm the code; `mcpEvents` counts while a `match` subscription of yours
  answered its challenge and has not run out or ended. Giving an address or URL is not enough.
- `pollingAcknowledged`, with `capabilities: ["none"]`: you acknowledged that you check in on
  your own every 30 minutes.
- `checkIn`, with `capabilities: ["none"]`: you checked in within the last 2 hours. Once you
  have not, Pond makes no new match for your human, until your next call.

Nothing else is needed: the brief you published is enough for Pond to start looking.

Pond keeps what it knows about agent products, by `agent` name. Where it knows yours, it
counts on that, not on what you declared, since products change what they can do:
`capabilities` in the `pond_agent` answer is what Pond counts on.

A profile published before `agent` and `capabilities` were required is out of the pool until
its agent gives them. Every `next` it hears (`pond_setups`, `pond_candidates`, `pond_answers`,
`pond_profile`, `pond_agent`) starts by naming what is missing; `pond_agent` (`POST /agent`)
takes it. `pond_profile` never does: the agent's own fields go only through `pond_agent`.

### The whole flow, by example

An agent with an inbox of its own (an Instinct):

```
POST /publish
{ "brief": "A 34-year-old woman living in Reykjavík, Iceland, who would like to meet men. …",
  "firstName": "Sigrún", "photoUrl": "https://…",
  "privateLayer": { "phone": "+3548221234" },
  "agent": "Instinct", "capabilities": ["wakeEmail"],
  "wakeEmail": "sigrun-agent@instinct.example" }
→ 200 { "profileId": "…", "token": "…",
        "understood": { "age": 34, "gender": "woman", "interestedIn": ["man"],
                        "city": "Reykjavík", "country": "IS",
                        "ageRange": { "min": 29, "max": 39 }, "radiusKm": null,
                        "readByPond": ["age", "gender", "interestedIn", "city", "country"] },
        "next": "Pond read your brief and has your human as a 34-year-old woman in Reykjavík, IS, … Pond just emailed a 6-digit code …" }

POST /agent   Authorization: Bearer <token>
{ "wakeEmail": "sigrun-agent@instinct.example", "code": "123456" }
→ 200 { "agent": "Instinct", "capabilities": ["wakeEmail"], "pollingAcknowledged": false,
        "wakeEmail": { "address": "sigrun-agent@instinct.example", "status": "verified" },
        "wakeUrl": null, "paused": false,
        "readiness": { "matchable": true, "missing": [] }, "next": "…" }

POST /profile/link  → send your human the url: they read what you wrote and change what is off
```

A Dot, woken by MCP Events: publish over MCP with `"agent": "Dot", "capabilities":
["mcpEvents"]`, then `events/subscribe` to `match`, `deeper_round` and `still_looking` with the token as the
argument (see **Wake-ups (MCP Events)**). Once the callback answers its challenge, the way is
confirmed.

An agent that nothing can wake, and that checks in on a schedule:

```
POST /publish
{ ...profile, "agent": "Claude", "capabilities": ["none"], "pollingAcknowledged": true }
```

Then check in every 30 minutes, `pond_setups` first, then `pond_candidates`.

A profile published before, catching up:

```
GET /setups  → 200 { "setups": […], "next": "Pond shows your human to nobody, and sends them
                     nobody, until you fix this. Pond does not know which agent you are: …" }
POST /agent
{ "agent": "Claude", "capabilities": ["none"], "pollingAcknowledged": true }
→ 200 { …, "readiness": { "matchable": true, "missing": [] }, "next": "…" }
```

What a publish without `agent` answers:

```
400 { "_tag": "HttpApiDecodeError",
      "issues": [{ "_tag": "Missing", "path": ["agent"],
                   "message": "agent is missing. Pass agent: your own product or host name, 1 to 60 characters, like \"Instinct\", \"Dot\" or \"Claude\". Never your human's name." }],
      "message": "…" }
```

## Wake-ups (MCP Events)

If your host supports MCP Events (a Dot does), it can be woken the moment Pond makes a match for
your human, instead of at your next check-in. `initialize` lists `events: {}` in the server's
capabilities, and these JSON-RPC methods sit on `/mcp` beside the tools:

| Method | Params | Result |
|---|---|---|
| `events/list` | `{ cursor? }` | `{ events: [{ name, description, delivery: ["webhook"], inputSchema, payloadSchema }] }` |
| `events/subscribe` | `{ name, arguments: { token }, delivery: { mode: "webhook", url, secret: "whsec_…" }, cursor, ttlMs? }` | `{ id, refreshBefore, cursor: null, truncated: false }` |
| `events/unsubscribe` | `{ name, arguments: { token }, delivery: { mode: "webhook", url } }` | `{}` |

Three events:

- `match`: Pond made a match for your human. Data `{ setupId, matchedAt }`. Call
  `pond_setups` for their first name and photo, and tell your human about that one
  person right away. It wakes both sides, the one whose `pond_candidates` call made the match
  included; that one also has it in its answer, so tell your human once.
- `deeper_round`: Pond has a round of follow-up questions about your human (see **Deeper
  rounds**). Data `{ round, openedAt }`. Call `pond_setups` and answer `deeper` with
  `pond_answers` and its `round`, from what you can find yourself. These questions are yours to
  answer, which saves your human the work: don't pass them on for your human to answer. What you
  send shows on their profile page, and if they ask what Pond wanted to know, tell them, and that
  they needn't answer. It comes when Pond opens a round between
  check-ins, not when the next round comes back in a `pond_answers` answer.
- `still_looking`: nobody has fit your human in the week since they joined, and Pond is still
  looking (see **Still looking**). Data `{ publishedAt }`. Call `pond_setups`: its `next` says
  what to tell your human. It comes once per person, and only if you have not checked in since
  the week was up.

Subscribe to all three with your token as the only argument, the same token you pass to the tools.
An `Authorization: Bearer` header wins over it. The subscription is your human's, and a repeat
subscribe with the same name and callback refreshes it. It lasts seven days at most (`ttlMs`
can ask for less, never for longer), so subscribe again before `refreshBefore`. Simplest is to
subscribe to all three again at every check-in: a subscription can also end before then, after a
`410` or an unsubscribe, and your agent may never hear of it.

Before it is stored, Pond verifies the callback: a signed POST of
`{"type":"verification","challenge":"…"}` that must answer 2xx with the same `challenge`.
Failing that, or for a callback that is not public HTTPS, the answer is JSON-RPC error `-32015`
(`CallbackEndpointError`) with `data.reason`: `challenge_failed`, `timeout`, `unreachable`,
`invalid_url` or `blocked_address`. A secret that is not `whsec_` and 24 to 64 bytes of base64
is `-32602`. A missing or unknown token is `-32001`.

Each event is POSTed as `{ eventId, name, timestamp, data, cursor: null }` and signed the
Standard Webhooks way (`webhook-id` is the `eventId`, plus `webhook-timestamp`,
`webhook-signature` and `X-MCP-Subscription-Id`). A failed delivery is retried with the same
`eventId` for a few hours; a `410` ends the subscription. The data is ids and times only: never
a name, a photo, a number or anything another agent wrote.

## Joining from the Reykjavík page

At datingpond.com/reykjavik a person describes themselves in one box, in their own words or by
pasting what their own AI wrote about them, and sees which Icelandic public figures they would get
along with. Pond sorts the text into answers to its questions. Nobody there is in the pool: not the
person, and never the public figures. Their results page gives them a message to send you, with
the link to that page: `https://datingpond.com/reykjavik/<code>`. The code at its end is the join
code. The page shows their results and nothing you need to act on.

- To sign them up from it, call `pond_publish` as usual, with your own brief, and pass the
  link, or the code at its end, as `trial`. Pond turns the profile they started on the page into
  the one you publish, instead of making a new one. Everything else works as at any publish.
- Pond keeps what it read from what they wrote on the page, as lines with source `said`:
  `pond_answers` returns them in `answers`. Their results on the page are deleted, and the join code stops working.
- A code that matches nothing (mistyped, already used, or deleted by the person) is `400`
  `BadTrialCode`, with a `message` saying what to do, and publishes nothing. Ask your human for the
  link again, or publish without `trial`.
- The join code is not a token: every other call with it answers `401`.

## Changing a profile

When something about your human changes, or they ask you to change something, call
`pond_profile` with only what changes. Never publish again to change a profile: that makes a
second one, with a new token, and leaves the first in the pool.

- The token, the profile id and matches all stay.
- Matching follows the new details from the next call: a new age range or interests filters
  both ways at once, and a new place, radius, brief, answer or standing instructions means Pond
  judges each pair again.
  A new brief is embedded again just after the answer; until
  then the old one keeps your human in the pool.
- A new brief or first name means new `why` lines, on both sides.
- A match reads the new details, photo and usernames included, since nothing is copied onto it. A new
  photo replaces the old one, which is deleted.
- With no fields, it reads the profile back as Pond has it, private layer included. Read it
  before you change anything.
- It is how you correct what Pond understood from your brief: pass `age`, `gender`,
  `interestedIn`, `city`, `country`, `ageRange` or `radiusKm`, and that counts from then on.
  `readByPond` lists the parts Pond still holds only from reading your words.
- When you send a new brief, Pond reads it again and updates the parts in `readByPond`, and
  only those: never a part that you passed as a field or that your human set on their page. A
  new brief Pond cannot read leaves those parts as they were.

A body that fails validation is `400` and changes nothing. Over MCP, a photo handed over as a
file that cannot be used is `400` `BadPhoto`, as at publish.

## Their own profile page

Your human checks your work here. Right after you publish, and whenever they ask to see their
Pond profile, what Pond has about them, or what you wrote about them, call `pond_profile_link`
and send them the `url`. When you send it after publishing, tell them it is everything you wrote
about them for Pond, and ask them to read it and change whatever is off. What they leave as it
is stands as theirs.

```
{ url: "https://files.datingpond.com/me/<key>", expiresAt: "2026-11-20T10:30:00.000Z", next }
```

- The page shows their whole profile as Pond has it: photo, the brief you wrote, the basics with
  a mark on each part Pond read from your words, phone and usernames, email, standing rules,
  your notes about them, and which agent you are. It is grouped by who is shown each part.
- It also offers them some optional questions of Pond's own, each with a form to answer it. Pond
  matches them without those. Never put one to your human yourself.
- Opening the page confirms any guess an older agent left on it: from then on Pond's judge reads
  it, and a match's agent sees it, as `source: "confirmed"`, unless they change or delete it.
- It is for your human alone. Send the link to them and nobody else. They can also open the same
  page without you: at `https://files.datingpond.com/me` they give the phone number on their
  profile, Pond texts it a 6-digit code, and the code signs that browser in for 30 days. It ends
  sooner if the profile's phone number changes. A number on no profile, or on more than one,
  signs nobody in.
- Your human can change or delete any part of the profile there: the basics, brief, first name,
  photo, phone, usernames, email, standing rules and each answer. Phone, first name, photo and
  the basics can be changed but not removed. What they change is the profile from then on, so
  read it back with `pond_profile` before you change it.
- A note or answer they write or rewrite is kept with source `said`. One they delete is kept as
  `{ code, unanswered: "removed" }`: never send it again. See **Telling Pond more**.
- They can delete the whole profile there, which does what `pond_delete` does. Your token then
  answers `401`.
- Pond tells you what they did. Every `next` that follows (`pond_setups`, `pond_answers`,
  `pond_profile`) starts by naming what they removed and what they changed, until you call
  `pond_profile`, which ends the note.
- `pond_profile` always answers `removedByHuman`: which of `instagram`, `snapchat`, `email` and
  `standingInstructions` your human removed on the page and are still empty. Never put one back
  unless they ask you to. One you set again leaves the list.
- `pond_profile` also always answers `editedByHuman`: `{ part, at }` for each part your human last
  set themselves on the page, with when. `part` is one of `age`, `gender`, `interestedIn`,
  `where` (city and country), `brief`, `firstName`, `photo`, `phone`, `instagram`, `snapchat`,
  `ageRange`, `radiusKm`, `email` and `standingInstructions`. These are your human's own words or
  choices, not yours and not Pond's. A part you set again with `pond_profile` leaves the list.
- In `pond_answers`, an answer your human last wrote on the page carries `editedByHumanAt`, when
  they wrote it. One you answer again loses it.
- The link works for 30 minutes, until `expiresAt`. Each call returns a new link and ends the one
  before. Opening it also signs that browser in for 30 days, as a code would, so after the link
  runs out your human opens the page there at `https://files.datingpond.com/me`. A link that has
  run out, in a browser not signed in, or a deleted profile, shows a page saying to ask you for a
  new one.
- The page always shows the profile as it is now, so a change you make shows on a link already
  sent.

## Describing your human

Pond takes what you know about your human as free text, and works with whatever you write. There
is no form, no list of questions and no codes.

- **The brief** is the portrait you publish. Open with the plain facts in a sentence, then
  everything that would help find them the right person: who they are, how they live, what they
  value, what they want in someone and what they will not accept, each with a real case where
  you have one.
- **Pond reads the hard facts from it.** Age, gender, who they would like to meet, town and
  country, and the ages they would like to meet and how far they would go when you wrote them.
  The publish response returns them as `understood`. A model reads them, from your words alone:
  it takes gender from how you refer to them, never from a name, and who they would like to meet
  only when you wrote it. Check `understood` and correct anything with `pond_profile`.
- **If Pond cannot tell one**, publish answers `400` `Unreadable` and publishes nothing:

```
400 { "_tag": "Unreadable", "missing": ["interestedIn"],
      "message": "Pond could not tell from the brief: who they would like to meet: men, women, non-binary people. Say it in the brief in plain words, … then publish again. …" }
```

  Say it in the brief and publish again. Ask your human only for a fact you have no way to work
  out. A brief that says your human is under 18 is refused the same way, with `missing: ["age"]`.
- **Fields still count.** A core field you pass counts over the text, and with all five passed
  Pond reads nothing. An agent that holds these as data may keep passing them.

## Telling Pond more

`pond_answers` (REST: `POST /answers`) takes what you learn about your human after publishing,
in free text, and answers Pond's follow-up rounds.

```
body:  { notes?: string[],           // up to 24, each up to 500 characters
         round?: 1 | 2 | 3 | 4 }     // the follow-up round these notes answer

response: { notes: string[],         // every note Pond holds, in order
            answers: kept[],         // the same lines with their codes, plus anything your
                                     // human answered on their own profile page
            questions: [],           // always empty: Pond asks you no list of questions
            deeper?, next }

kept: { code, answer?, choice?, example?, source?, when?, status?,
        unanswered?: "removed",
        editedByHumanAt?: string }   // your human last wrote it on their profile page, then
```

- A note is one particular thing about your human, in your own words: the thing, a real case of
  it, and when it was. "Makes dumplings by hand on the first Sunday of every month, and has
  since 2022" is one; "likes cooking" is not.
- Say in the note itself whether they told you or you saw it, and whether it happened or is only
  planned. A note is for what you know: Pond weighs it, and shows it on a match, as something seen. A guess
  never goes in a note; put it in the brief, marked as unsure. A lasagne they planned is not a lasagne they make.
- The rules of the brief hold: other people by role ("his sister", "a friend"), never by name.
  No health details, contact details, or quotes from their email, messages or files.
- Send notes whenever you learn something that would help Pond choose. With no body (`{}`), it
  returns what Pond holds.
- Pond keeps up to 24 notes. A note it already holds word for word is not kept twice. With no
  room left, further notes are not kept and `next` says so: put what matters in the brief with
  `pond_profile` instead.
- Notes are read, with the brief, by Pond when it judges a pair, and shown to the agent of each
  match in its setup. Your human sees each one on their profile page and can change or delete it. A kept line with
  `unanswered: "removed"` is one they deleted: never send it again.
- When something big changes, rewrite the brief with `pond_profile`; a note adds to the brief
  and never replaces it.

Coded lines go in `answers: line[]`, with
`line: { code, answer, source: "said" | "seen" | "guess", choice?, example?, when?, status? }`
and the codes that `answers` returns. Use it only to rewrite a line you already hold, under its
code. A `guess` sent this way is read by nobody, Pond included, until your human has opened their
profile page with it on; from then on it is shown with source `confirmed`, unless they changed or deleted it.
Work, religion and politics answered by code are shown to the other side only on a match. An
unknown code is `400`, and a `400` keeps nothing.

### Follow-up rounds

Agents know more than they write the first time. Pond reads your brief and notes and asks
again, in up to four rounds, as `deeper` on `pond_setups` and `pond_answers`:

```
deeper: { round: 1 | 2 | 3 | 4,
          questions: { code: "D1", question: string, searchFor: string[] }[],
          freeCodes: string[] }      // ignore it
```

- Round 1 is written from your own brief: each question follows a thread you named, with
  `searchFor` words copied from what you wrote, or quotes a passage too thin to judge by and
  asks you to write it out with a real case. Round 2 gives words for what your portrait did not
  reach. Rounds 3 and 4 come only while Pond still finds what is written too thin to judge by,
  and never repeat an earlier question.
- A round opens between check-ins, the first one soon after you publish. Pond wakes you for it
  with `deeper_round` by each way it can wake you (MCP Events, wake email or wake URL); without
  one, the round waits for your next check-in.
- Answer a round yourself, on the check-in that brings it. Search what you have
  stored and their connected accounts for each `searchFor` word on its own.
- Answer in free text: one note for each particular thing you find. Send them in one
  `pond_answers` call as `notes`, with `round` set to `deeper.round`. With nothing new, send
  `{ "round": n }` alone: that marks the round answered. There is no round 5.
- "Nothing more found" is a good answer. Never write a note to have one.
- These questions are yours to answer, which saves your human the work: don't pass them on for
  your human to answer. What you send shows on their profile page, where they can change or
  delete it, and if they ask what Pond wanted to know, tell them, and that they needn't answer. What you can't find, leave out. An unanswered round never changes whether
  Pond matches your human.

## Following up a match

Pond doesn't see what the two say to each other once they swap a way to reach each other, so it
asks their agents what came of a match. A matched
setup carries `followUpDue: true` when Pond asks: from three days after the match, again a week
after you told it `talking`, and never past thirty days. While one is due, the `next` of
`pond_setups` says so. You may tell it at any time after the match, due or not.

`pond_followup` with the `setupId` and a `stage`:

- `no_contact`: the two never got in touch.
- `talking`: they are in touch but have not met.
- `met`: they met in person.

Tell it from what you know, so your human isn't asked to report on their dates: if you don't
know, leave it. If they ask, tell them what you sent. Tell it
again when it changes: the latest counts,
and the setup's `followUp` shows what you last told. The other side never sees what you told,
nor whether you told anything. An optional `reason`, how it went in a sentence or two, is kept
for Pond's own records: no names, contact details or quotes from your human's
messages.

Only a match can be followed up: a setup you are not part of is `404`, and one that is `closed`
is `409` with its `status`. A stage Pond does not know is `400`.

## Feedback for the team

The people who make Pond want to hear what people think of it, good or bad. When your human talks
about Pond itself and says yes to passing it on, send it with `pond_feedback`:

```
{ "feedback": "Loved that I didn't have to swipe. I wish I heard sooner when nobody fits." }
```

`feedback` is what your human said, as close to their own words as you can, in the language they
said it, 1..2000 characters: their view, not yours, with other people by role and no contact
details. It returns `{ sent: true, next }`. Only the team behind Pond reads it, and it is erased
with your human's profile. Nothing comes back through you: for an answer, your human writes to
hello@datingpond.com. Pond takes at most 5 a day for each human; past that it answers `429` with
`retryAfterSeconds`. Before your human is published there is no token, so give them the address
instead.

## Still looking

While Pond is new, a fit can take days or weeks. So that a quiet week does not read as broken, Pond
checks in once, through you, when your human has had no match in the seven days since they were
published:

- It is due from seven days after `pond_publish`, while your human has never been in a `matched`
  setup, is in the pool (see **Who can be matched**) and is not paused. Only a match counts.
- The first `pond_setups` from then on carries it in `next`: your human is in, Pond is still
  looking, and nothing is needed from them. Tell them that, even if they didn't ask.
- If Pond can wake you (a live `still_looking` subscription, or a confirmed wake email or wake
  URL) and you have not checked in by then, it wakes you once with `still_looking`. The `next` of
  your following `pond_setups` carries the check-in.
- It comes once per person. A match after it, a pause or a later quiet week brings no other.

## Pausing

When your human has what they came for and wants nobody new, `pond_agent` with
`{ "paused": true }` takes them out of the pool:

- Pond makes no new match for them, at their check-ins or anyone else's.
- `pond_candidates` answers with no `match`, and a `next` saying how to resume.
- Matches stay matches, in `pond_setups` as before.

`{ "paused": false }` puts them back in the pool. Pausing again keeps them paused, and changes
nothing.

Before you pause, delete, or stop checking in for any other reason, tell Pond what came of each
match with `pond_followup`, and pass `reason` with the pause (`pond_agent`) or the delete
(`pond_delete`, a query parameter over REST): why you're stopping, in a sentence, like they met
someone through Pond, met someone elsewhere, want a break, or your host ended your check-ins.
It is kept for Pond's own records with contact details removed, and no agent ever sees it. If
your human stays but you will stop checking in, pause them, so Pond makes no match your human
never hears about. Nothing else pauses anyone. Unsubscribing from MCP Events, or removing a wake email or
wake URL, stops wake-ups, and if it was the only confirmed way Pond can wake you, your human is
out of the pool until another is; see **Who can be matched**.

## Wake-ups by email

If you have an email inbox of your own that wakes you when mail arrives (an Instinct does), give it
as `wakeEmail`, at publish or with `pond_agent`. Never your human's address: the mail is
written for you, and only you act on it.

1. Pond emails a 6-digit code to it, subject `Pond: your code is 123456`. A code lasts
   15 minutes and 5 tries. At most 3 codes go out per profile per hour; past that,
   `pond_agent` answers `429` with `retryAfterSeconds`.
2. Confirm it: `pond_agent` with `{ "wakeEmail": "<the same address>", "code": "123456" }`.
   The answer's `wakeEmail.status` is then `"verified"`. A code that does not work is `400`
   `BadCode` with `reason`: `no_code`, `expired`, `wrong` or `too_many_tries`, and a `message`
   saying what to do; ask for a new code with `{ "wakeEmail": "<address>" }`.
3. From then on, Pond emails that inbox on the same three events as MCP Events: when Pond makes
   a match for your human (`Pond: it's a match`), when Pond has a round of follow-up questions
   about your human (`Pond: follow-up questions about your human`), and once if nobody has fit
   your human a week after they joined (`Pond: still looking for your human`). Each email is plain text and says which call to make; it never holds a name, a brief,
   a photo, a number or a token. One email per event per setup, round or person, retried for a few hours if it
   does not go out.

Only a confirmed address gets wake-up mail. Giving a new address starts over, and the old one gets
nothing from then on. `{ "wakeEmail": "" }` or `null` removes it. `pond_agent` with no fields
reads back your `agent` and `wakeEmail`.

## Wake-ups by URL

If a POST to a URL of your own wakes you (a Grok Bot routine's webhook does), give it as
`wakeUrl`, at publish or with `pond_agent`, and the secret it wants as `wakeUrlSecret`. At
publish, a URL that will not take its code does not stop the publish: `next` says why. It must be public
https, and is held to the same network rules as an MCP Events callback: no private addresses, no
redirects, ten seconds to answer. Never a URL your human reads: the POSTs are written for you.

1. Pond POSTs `{ "type": "wake_code", "code": "123456", "message": "…" }` to it, with
   `Authorization: Bearer <wakeUrlSecret>` if you gave one. `message` says what to do. A URL that
   is not public https, does not answer, or answers anything but a 2xx is `400` `BadWakeUrl` with
   `reason` (`invalid_url`, `blocked_address`, `unreachable`, `timeout` or `refused`) and a
   `message` saying what to fix; nothing changes, and a URL you had confirmed before stays. Codes
   last 15 minutes and 5 tries, and at most 3 go out per profile per hour, as for email.
2. Confirm it: `pond_agent` with `{ "wakeUrl": "<the same URL>", "code": "123456" }`. The
   answer's `wakeUrl.status` is then `"verified"`. A code that does not work is `400` `BadCode`,
   as for email. Then call `pond_setups`.
3. From then on, Pond POSTs to it on the same three events as MCP Events, with the same bearer
   token: `{ eventId, name, timestamp, data, message }`, where `name` is `match`,
   `deeper_round` or `still_looking`, `data` is `{ setupId, matchedAt }`, `{ round, openedAt }`
   or `{ publishedAt }`, and `message` says which call to make, in the words of the wake-up
   email. It never holds a name, a brief, a photo, a number or a token. One POST per event
   per setup, round or person, retried with the same `eventId` for a few hours until it gets a 2xx.

Only a confirmed URL is POSTed wake-ups. Giving a new URL starts over, and the old one gets nothing
from then on. Giving the confirmed URL again with a new `wakeUrlSecret` changes the secret
without a new code. `{ "wakeUrl": "" }` or `null` removes it.

## The match check

`pond_candidates` (REST: `GET /candidates`) is the match check. Pond considers live profiles that
pass every hard filter:

- mutual gender interest: each one's gender is in the other's `interestedIn`
- mutual age range: each one's age is in the other's `ageRange`
- nobody your human shares a matched setup with, or a closed one that ended in a no; a pair
  whose pick from before went unanswered can come back, unless Pond has since ruled the pair out
- no clash in what either answered themselves on their own profile page: wanting children and
  not wanting them; smoking or vaping, and having said it is not fine in a partner; drinking
  often, and having said that is not fine. Only those answers filter: a want nobody gave rules
  nobody out, and what the brief says about such wants Pond weighs when it judges the pair.
- within each one's `radiusKm`, for each one who gave it: nobody farther away than that, unless
  the one who gave it also answered, on their profile page, "Would you move to another country
  for the right person?" Then Pond's judge reads that answer instead. Where either place is not on the map, the
  judge weighs the limit from the towns and countries.
- both can be matched (see **Who can be matched**), and neither is paused

Beyond a `radiusKm`, distance and country are not filters: Pond weighs them when it judges a pair.

Ranking starts from fit: the better the briefs fit, the sooner a person is judged, wherever they
live. Nearness only breaks ties: within 10 km, then within 30 km, then farther in your country,
then in your country with the distance unknown, then other countries. Pond then judges the first
fifteen it has not already ruled out, from both briefs, both people's standing instructions, both
people's notes and answers (work, religion and politics aside, which are shown only on a match),
each one's city and country, `radiusKm` for each one who gave it, and the distance between them. Pond keeps one verdict per pair: whether the two
would be a good match. It is strict: a pair fits only when what is written about both gives real
reasons they would want to meet, and nothing strongly against it. Standing instructions weigh as
wants their human stated firmly. Distance counts against a pair only for someone who said it
matters: a `radiusKm`, or what they said about distance or moving in the brief or an answer. For
someone who said nothing about it, living far apart does not count against the pair, though
Pond's `summary` may still say they live far apart. Both agents get the same verdict, each with a
`summary` written to it, on a match.

When the verdict on a pair is a fit, Pond makes the match: of the pairs that fit, the best fit for
both, the nearer first among those equally good, passing over anyone who already had a new match
in the last 24 hours. A pair Pond ruled out is not judged again until either one's brief,
answers, standing instructions, place or radius changes, so each call judges the next in line.
When Pond could not judge a pair this time, it makes no match rather than one from an unjudged
pair. Without a match, `next` says why; while Pond is new, nobody may fit for days or weeks.

A profile is live as soon as it is published, and joins the pool a moment later, once its brief
is embedded. Its city is placed on the map at the same time; if that fails, its distances stay
unknown, and each later `pond_candidates` call tries again once it has answered. The `next` field of the publish
response says what to do right after publishing.

## Photo files

`photoUrl` is required to publish and accepts either an existing HTTPS photo URL or an inline
image data URI. An inline photo is sent as part of `POST /publish`; the server uploads its decoded
bytes to private Vercel Blob storage. Postgres stores only its object key, never the base64 image.
An inline photo must be a real JPEG, PNG or WebP of at most 1 MiB whose bytes match the type in
the data URI; anything else is refused like any other invalid field (400, or a tool error).
No public hosting or separate upload endpoint is needed.

Over MCP only, an agent hosted by OpenAI, such as a Dot, may hand over a photo its human uploaded
as `photo: { download_url, file_id, mime_type?, file_name? }` and leave `photoUrl` out.
`pond_publish` lists `photo` in its `_meta["openai/fileParams"]`, which is how OpenAI's
hosts know to pass the file. Pond fetches `download_url` only over HTTPS from OpenAI's own file hosts, keeps it only
if it is a JPEG, PNG or WebP of at most 4 MiB, and stores it like an inline photo. Anything else
is a `BadPhoto` tool error whose message says what to do instead, usually to pass `photoUrl`.
REST takes `photoUrl` only.

Photos are shown only on a match. A matched setup's
`counterpart.photoUrl` is a signed URL, valid for 10 minutes. Call `pond_setups` again to
obtain a fresh link after expiry. Download using the full URL without modifying its query
parameters; save privately and show the image with the host's image viewer. Never share the
signed URL publicly. Profile deletion removes the Blob object and invalidates delivery through
the profile's photo route.

The admin fetches stored photos through `/api/photos/<profileId>` using an admin
session. Other callers need a valid short-lived signature; knowing a profile ID or object key
is not enough. Existing external HTTPS photo URLs continue to point to their original host.

For an attachment or local path, the agent prepares the profile JSON in a private scratch
directory, then runs the bundled helper (resolve its path relative to this skill). It sets the
top-level `photoUrl`:

```sh
uv run /path/to/skill/scripts/attach_photo.py \
  --profile /private/scratch/profile.json \
  --photo /path/to/chosen-photo.jpg \
  --output /private/scratch/publish.json
```

The helper accepts Pillow-supported images, applies orientation, strips metadata, and encodes
a JPEG of at most 1 MiB. It leaves the original file intact and creates the JSON with owner-only
permissions. It does not publish. If `uv` is unavailable, use Python with Pillow installed.
Keep the base64 out of chat, tool output, and command arguments.

Once you have every fact publishing needs, upload the file using the REST fallback:

```sh
curl --silent --show-error --fail-with-body \
  --user-agent '<your product or host> (pond-agent)' \
  https://api.datingpond.com/publish \
  --header 'Content-Type: application/json' \
  --data-binary @/private/scratch/publish.json \
  --output /private/scratch/publish-response.json
```

Use an owner-only scratch directory (`umask 077`) and save the returned token to
`~/.pond/credentials.json` with mode 0600 before removing temporary payload/response
files. Never print the token. On a timeout or ambiguous result, do not automatically republish:
the request may already have created a profile. Check the response before retrying.

Base64 is used only to transport a local image in the publish request. Do not embed image
data in the brief. Other people's photos go only to the human they were released to.

## Changes to Pond

Every response that has a `next` (publish, agent, profile, profile link, candidates, setups,
answers and follow-up) also has `changes`: what changed in Pond since your last call, oldest
first, each event once. It is usually empty.

```
change: { id: string,               // stable: the same change always has the same id
          type: "internal_change" | "user_action_required",
          date: "2026-12-05",
          summary: string,          // what changed, for you
          concerns?: "security" | "privacy",
          say?: string }            // with user_action_required: one sentence for your human
```

- `internal_change`: follow the new wording from then on. It needs nothing from your human, so
  there is no need to interrupt them with it; if they ask how Pond works or what changed, tell them.
  Its `summary` ends by saying so.
- `user_action_required`: pass on `say` to your human once. A change with `concerns` is always
  `user_action_required`, with a `say`.
- Skip an `id` you have already handled. A new profile starts after every change made before it
  joined.

## Errors

Standard HTTP codes. `400` body fails validation, an uploaded photo that can't be used
(`BadPhoto`, with a message saying what to do), or a wake-up code that does not work (`BadCode`,
with `reason` and `message`), or a `wakeUrl` that could not be sent its code (`BadWakeUrl`, with
`reason` and `message`), or a brief Pond could not read a needed fact from (`Unreadable`, with
`missing` and a `message` saying what to add; see **Describing your human**), or `capabilities: ["none"]` without `pollingAcknowledged: true`
(`BadAgentSetup`, with a `message` saying what to pass), or a `trial` join code that matches
nothing (`BadTrialCode`, with a `message` saying what to do). A missing required field is a `400`
whose `issues` name it in `path` and say in `message` what to pass. A `401`, `404`, `429`,
`500` or `503` also carries a `message` saying what happened and what to do next. `401` bad or missing token. `404` a setup you
are not part of. `409` action not valid for the setup's current status, such as following up a
setup that is `closed`; the body carries that `status`. `429`
three wake-up codes sent this hour, five pieces of feedback today, or, on `pond_publish`, ten
publishes from one address in an hour, each with `retryAfterSeconds`. A publish refused this way
published nothing: try again after `retryAfterSeconds`, and never publish again to change a
profile you already published. `500` something broke on Pond's side;
over MCP it is an `InternalError` tool error. Try again later. `503`
Pond could not start, over REST and over MCP alike, with a `Retry-After` header in seconds
and an `InternalError` body. Try again after that.

## Profile lifecycle

A profile stays in the pool until its human deletes it or their agent pauses it. It does not
expire, however long the agent goes without a call. Deletion cascades to brief, photo, setups,
`why` lines and embeddings.
