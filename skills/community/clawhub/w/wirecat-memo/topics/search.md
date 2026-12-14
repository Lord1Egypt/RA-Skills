# wcat — Searching in depth: commands, accounts, fields, references and windows

One command's options: `wcat <command> --help`, or its contract by path: `wcat commands search notes --json`.
`wcat guide` lists scenarios, command sequences for common tasks (`wcat guide person-brief --json`).
`wcat skill show` prints the installed binary's instructions; `wcat skill install` refreshes copies.
Use `--json=ref,excerpt` for compact search hits. Dotted paths select nested objects and arrays;
pagination, coverage, next steps, missing data and execution metadata remain. The default `--limit` of 10 is
enough for a question; a higher one adds hits further down the same order, so when the first hits only nearly fit,
change the words rather than the limit. Projection reduces output, not the work scanned.

**Honor account scope.** A read names accounts with `--source`: `telegram:1`, `email:work`, a provider, a kind or
`group:<name>`. A write names the one account it acts as with `--account telegram:1`. Reuse the owner's selected
account; if wcat refuses an ambiguous selection and lists candidates, ask which one. Cross-account reads state their
coverage in `meta.accounts`. A group word first (`wcat <group> search all …`) reads only that group's accounts;
`all` is every account; bare `--source personal` is the owner's own messenger accounts, not a group.

**A client, a person or a deal.** Resolve one ref: `wcat search people <name>`, `wcat organizations list`,
`wcat deals list`. Read its context: `wcat context person:<id>`, `wcat organizations context <ref>`,
`wcat deals context <ref> --brief`. Follow only the relationships the question needs
(`wcat relationships list kind:reports-to to:<ref>`), then search for evidence with `wcat search all '<words>'`.
Cite the refs and name each gap in `coverage`. `reported` is a CRM's word only: say so. Never guess a gap.
`wcat groups list` shows which accounts each group holds.

**`content:` narrows a search to the text of files, `filename:` to their names.** Whether a plain word
also reads file text and voice transcripts depends on the version.

**Every answer is `item` (one thing) or `items` with `page` (a list), plus `meta`.** References:
every search's `items[].ref`. Pass a reference back unchanged. A search names its fields, so
`--json=ref,excerpt` keeps those and refuses one it does not have. `missing` says what was not searched and why.
A list narrows by field:value terms after its arguments, not by flags: `wcat facts list kind:decision
status:proposed`; its `--help` names the fields.
Who a note links to: `wcat context <person>`.

**Search again when no hit is about the question or the hits answer only part of it,** or when they only nearly
fit: the same topic with another person, event or year is not the answer. Search in other words, not with a higher
limit: the missing part alone, a name, a document title, the sender's term, one or two key words, a synonym or the
other language. Narrow by time with `date:[2026-08-01 TO 2026-08-31]` or `date>=2026-08-01`, by sender with
`from:<name>`, by account or kind with `--source` (`--source email`) or `--only events`. `wcat search
mail|messages|notes` needs every word, so give it key words, not the whole question. A paraphrase can miss even with
search by meaning. When nothing fits after one or two more searches, say it was not found and what you searched
for; do not answer from a near record.

**Before you answer, open the record and find the line** that states the asked value for the asked thing: the same
person, thing, event and year. A value you work out from other values, a plan or deadline given for what happened, or
a list of events given for a reason is not that line. Then say no record states it, and give what the records do
say.

**When records disagree or a value may have changed** (a price, a time, a plan), the latest record that states the
value wins, if it is about the same thing: a newer record about another person, event, place or year does not
replace it. Answer with it and name the older value in a few words.

```sh
wcat search people <name> --json                 # who: person:<id> for --contact, across every account
wcat context person:<id> --limit 10 --json       # one person, every source: messages, mail, events, notes, tasks
wcat projects context <key> --json               # one project: key documents first
wcat projects status <key> --compact             # whose move, open asks, money; next names the chats to read
wcat search all '<words>' --project <key> --json # everything, the project's key documents first
wcat search all '<words>' --only meetings --json  # every meeting account; next opens each transcript hit
wcat search messages 'content:invoice' --json    # inside files
wcat search mail '<words>' --source email:<name> --json # add NOT mailbox:bulk when newsletters crowd it
wcat commands search messages --json             # one command's contract, by its path
wcat show msg:<ref> note:<id>                    # what any reference is, with its text and the wcat command that opens it
wcat messages show msg:<ref> --compact           # a message with the conversation around it; next says if the chat goes on
wcat search all 'from:me <a word or two>' --compact # what the owner himself wrote; every word must be in it
wcat messages list chat:<ref> 'date>=7d'        # a chat's or email thread's stored messages, oldest first
wcat search messages '<words>' --compact         # one line per hit, each with its reference
wcat projects evidence <project> --source all --compact # the evidence as rows, every reference kept
wcat events list --compact                       # events and calls, newest first; event_type:call for calls only
```

**Business data is a lane of `search all`** (`--only business`): invoices, payments, orders, contracts,
subscriptions, products and wallets, found by the words of their numbers and names only, so a query with an operator
(`inv?ice`, `-budget`, `budg*`) leaves them out with a reason in `meta.issues`. A hit an import made names its
source's provider and account. Bank transactions are in it too; `wcat transactions list` filters them by field.
Deals and leads are their own lane. When the owner denies `business.list` to the MCP server, the lane is left out and
`meta.issues` says so; `--only business` is then refused.

Cite each result by its reference (`msg:…`, `note:…`, `document:…`) so the owner can open it.
`wcat show <ref>` tells what any reference is and the wcat command that opens it, and gives the text of a message,
email, note, document or tracker item (up to 10000 characters, shared by the texts of one call; a longer text says `page 1 of N` and the
`wcat show <ref> --page 2` that reads the next: read on until you reach the value, and open a long text alone so it
keeps the whole share); a bare number is
refused with the reference it may mean. Every read comes from wcat's store: never open a reference with tg, max, wa,
mail, files or gcal. Only a reference shown `unavailable` (not stored) names its source CLI, to fetch it. Read with `--compact`: one line per item, every reference kept, paging and next steps as `#`
lines; `--json` when you need the fields. Never write message, mail or note text to a file.

Use `--before-time <ISO timestamp with UTC offset>` (MCP `before_time`) to repeat an exact exclusive end time;
days back count from it. Keep it on continuation. The window is fixed, but archive contents, aliases
and account scope may change: retain actual references, source fingerprints and coverage separately.

**Before reporting a bug, compare `wcat --version` with `npm view @wirecat/wirecat version`.** An
older install may lack the fix.

**When something seems missing or broken, run `wcat doctor --json` first.** It reads this computer only and
lists each problem with the command that fixes it. A sync failure with reason `mail.throttled` means Gmail is
limiting the account: wait an hour or more, do not retry in a loop.

## Sources the owner hands you

Pasted text, a call's notes: `printf '%s' '<text>' | files sources add - --title '<title>' --subject <ref> --json`. It
answers a `document:<id>` you can cite; your subjects wait for the owner. A file or a public page the owner
names: `files sources add <path|url>` (over MCP, text only). Only the owner removes a source. `wcat documents show <ref>` gives its text and the people
and organizations it names. `files sources suggest <ref> --json`
has the reader the owner chose propose facts, each quote checked against the text, as a batch only the owner
confirms; never pass `--provider` or `--model`, and never run `sources readers set` or `models keys`.
