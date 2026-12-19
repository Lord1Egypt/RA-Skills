# Blocker report templates

## A real blocker, to the owner

Lead with the block and the action. Keep the evidence short and put the rest in the task notes.

```
Blocked on <step>. <Person> needs to <one exact action>, which lets me <what it allows>.

Tried: <route> (<result>), <route> (<result>), <route> (<result>).
Done meanwhile: <independent parts finished>.
Next once cleared: <what you do straight after>.
```

An example with an invented business.

```
Blocked on publishing the bookshop's new opening-hours page. Alex needs to approve the sign-in prompt on his phone for the website admin, which lets me save the page.

Tried: the site API with the stored key (401, key revoked), the hosting file manager (no account for this site in either hosting login), the stored admin login (sign-in code goes to Alex's phone).
Done meanwhile: page written, images resized, preview checked on mobile and desktop.
Next once cleared: publish, clear the cache, check the live page.
```

Put the action in the message itself, with any link or reference the person needs. Never put a secret value or a sign-in code in it, and never ask for one back.

## A blocker that turned out not to be one

Say what was believed, what was found and what changed. Then correct the record that holds the old belief.

```
The access problem on <task> is cleared. It looked like <old diagnosis>. It was <real cause>. I used <route> and finished <deliverable>, checked on <consumer path>. I've corrected the task note that said we needed new credentials.
```

## Answering a helper agent's blocker

Helpers are usually right about what failed. Confirm that part first, because it tells you how far to trust the rest. Then reply with the route, or with the verified negative.

```
Your diagnosis is right, <system> has no record of <object>. The conclusion doesn't hold. <Route> already gives access, it's stored under <item name>, and I've checked it can <action> on <target>. Carry on with <next step>.
```

When the blocker is real, give the helper what it can do meanwhile and keep the ask to the owner in your own hands.

## Waiting on an outside party

How to record a wait (who, next check, give-up date, retrying the step on each check) is in the work-in-the-open skill. When the outside party is a vendor whose error says to contact support, open the ticket first and then set the task to waiting, with the ticket as the named party.
