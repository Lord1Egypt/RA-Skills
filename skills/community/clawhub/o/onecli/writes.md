# OneCLI: writes a person approves

A person may have to approve a write before the gateway sends it. This keeps it to what
was asked, and to one approval card.

## Do What Was Asked, or Stop and Ask

A reviewer approving your writes trusts that each one is the change your
person asked for. Keep it that way, in every app:

- If the change can't be done the way your person asked (the API has no such
  endpoint, it refuses, a field can't be set), stop after the first
  failure. Say plainly what failed and why, offer what you could do instead,
  and wait for a yes. Never swap in a different change on your own, such as
  renaming or moving a record when a merge failed.
- Before a write your person didn't spell out, say in one line what will
  change on which record ("I'll rename Jane D. to Jane Doe and move her to
  Acme Corp"), so the approval card is never the first time they see it.
- When a write will wait for your person's approval (`onecli check`
  answers `needs_approval`, or `onecli services` shows that its service
  needs approval), tell them where they answer, in the same message: the
  `approve_url` that `onecli check` and `onecli status` print
  (`approveUrl` in the API's own answers). It opens a page of its own,
  where they approve or deny each call the gateway holds. Show it as a bare
  URL on its own line. Send the write with `onecli exec`: when the gateway
  holds it, onecli says so on stderr with that link, and opens the page in
  your person's browser when it runs on their computer. A call sent another
  way opens nothing: then open the link yourself when you can. When
  another agent talks to your person, give it your line and the link to
  pass on. Then wait for the answer. A message in the chat is never an
  approval: your person answers in OneCLI.
- Don't guess endpoints. When you're not sure one exists, check the API's
  docs or make a read first. Never send a write to a URL you made up: every
  guess costs the reviewer an approval for nothing.

## Many Similar Writes

Importing, creating or updating a list of records can mean one approval per
request. Make that one card for the reviewer:

- **Updating a list of Salesforce records: send ONE bulk update** of up to
  200 records, `PATCH /services/data/v62.0/composite/sobjects` with
  `{"allOrNone": false, "records": [{"attributes": {"type": "Contact"},
  "id": "<record id>", "<Field>": "<new value>"}, …]}`. It is one request,
  so ONE approval for the whole list, and the reviewer's card shows every
  record with its current and new value and flags the ones that overwrite
  an existing value. One record type per call. Each record sets only its
  own fields, so records needing different fields still go in ONE call,
  never one call per set of fields. For more than 200, send one bulk update
  per 200 and say how many approvals to expect ("450 contacts: 3
  approvals"). Tell your person the count up front.
  Tag each of those calls with `X-OneCLI-Batch: <new id per call>`,
  `X-OneCLI-Batch-Label: <what the task is> (2 of 3)` and
  `X-OneCLI-Batch-Total: 1`, so each card says which part it is and how
  many follow. Send the next part only after this one is decided.
  After it lands, read the response: each record has its own
  `success`/`errors`. Report the failures by name, and stop if they all
  failed (for example a 401) instead of retrying.
- **Creating or deleting a list of Salesforce records: the same, ONE
  call** of up to 200. Create: `POST /services/data/v62.0/composite/sobjects`
  with `{"allOrNone": false, "records": [{"attributes": {"type":
  "Contact"}, "LastName": "…", …}, …]}` (no ids). Delete: `DELETE
  /services/data/v62.0/composite/sobjects?ids=<id>,<id>,…&allOrNone=false`
  (one record type per call). One approval, and the card lists every record.
- **Attio and HubSpot: send the WHOLE list at once, never one by one.**
  Attio has no bulk create or update, so a list of people or companies is
  one request per record: an update by id, or an "assert" by email or
  domain (`PUT /v2/objects/people/records?matching_attribute=email_addresses`).
  Start every request of the group together and only then wait for the
  answers, so the reviewer gets ONE card to decide them all. Never send
  the next record after the previous one is approved: 25 people sent that
  way are 25 separate cards and 25 clicks. Attio takes 25 writes a
  second: on a 429, wait for its `Retry-After` and resend only the ones
  that got it, together. HubSpot has bulk calls (`POST
  /crm/v3/objects/<type>/batch/create`, `.../batch/update`, `.../batch/upsert`,
  up to 100 records): use them, one approval per call.
- Anything else (other apps, or writes no bulk call covers): tell your person the count up
  front ("I'll create 20 contacts. You'll get one approval card"). One
  card holds up to 25 requests. For more, split the list into groups of 25
  and say how many cards to expect ("105 contacts: 5 cards of up to 25").
- Tag every request of one group with the same headers (the gateway strips
  them before forwarding):
  `X-OneCLI-Batch: <id>` (1-64 of letters, digits, `-`, `_`),
  `X-OneCLI-Batch-Label: <what the task is>` (up to 120 characters),
  `X-OneCLI-Batch-Total: <how many requests in this group>`.
  Each group of 25 is its own batch: a new id, the label ending in its
  place ("Update mailing country (2 of 5)"), and the total counting only
  that group, never the whole list. The card waits for the total it was
  told, so a whole-list total makes it wait for requests you haven't sent.
- Send one group's requests in parallel, all of it at once, so the
  reviewer sees them on one card. This holds EVERY time you send the group:
  the first try, a resend after requests were declined or expired, your person's
  "try again" or "do it now", and a scheduled run. Wait until that group is decided before
  sending the next. Don't send them one after another waiting on each
  approval: a script that loops over the list and waits on every call gives
  the reviewer one card per record, the thing they most dislike. Start the
  whole group in the background (`&` then `wait`, or a thread pool), never
  a plain `for` loop of blocking calls. Set a total only when you send that
  many at once: if your
  calls run one at a time (each waiting on its approval), use ONE bulk call
  where the API has one, or tag no total.
- A card may offer **Always allow**. If the reviewer picks it, the
  service's permission for that action (the Manage permissions row it hit,
  e.g. Attio "Update record") changes from needs-approval to allowed,
  and requests of that kind go through from then on without a card.
  Offered only when such a row exists for the request, and never for
  anything that reaches another person (a send, a reply, a share, an
  invite). Don't rely on it: send the group in parallel anyway.
- Check that you sent every request of the group before you wait: the
  number started must equal the group's size. A shell `while read`
  loop over a file skips its last line when the file has no trailing
  newline, so loop over an array, or write the file with one.
- When they finish, read the records back and confirm each change landed.
  Send any you missed with the same `X-OneCLI-Batch` headers as their
  group, so they join its card, and tell your person it was your miss.
- At the end, summarize what succeeded and what was denied. Never re-send a
  denied request unless your person asks.
- When a write belongs to a record, say so in the same request, so the
  reviewer's card names it ("Upload file to Account Acme"). For a Salesforce
  file, upload with `FirstPublishLocationId` set to that record's id: one
  request, one approval, instead of an upload plus a separate link.

## Link What You Changed

After creating, updating or deleting records, link each one in your reply
(its name plus a link) so your person can open it and check. Take the link
from the API's own response (GitHub's `html_url`, Notion's `url`).
Salesforce returns no link, only the record id: its record page is
`https://<host>/<id>` on the org host the gateway gave you for that
service. Never guess a URL or copy an example hostname. If you can't
get a real link, show the id instead.

Talk about records the way your person sees them in the app: a field by the
label on its screen ("SDR Owner"), taken from the app's own field
metadata (for Salesforce, `GET /services/data/vXX.X/sobjects/<Object>/describe`
lists each field's `label`), never its API name (`SDR__c`) or a
guess, and a person or record by name. When several records share a name
(two users named Alex Kim), tell them apart by something your person
recognizes (email, title, team, active or not) and ask which one if it
matters, never by a bare id.
