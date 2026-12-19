# Sign-in codes

## Second factors stay with the person

A second factor exists so that one stolen store or one compromised agent can't open the account alone. Keep it that way.

- Authenticator apps, their setup keys, backup codes and the phone that receives text codes stay with the person the account belongs to.
- Never save a setup key, backup code or one-time code in the secret store, memory, a skill, a task note or a log the agent can read. Never move one there to save a round trip, and never suggest it as the fix for a recurring code request.
- When an account needs a code at every sign-in and the work has to run unattended, ask the owner for access that doesn't need their second factor. A delegated user or role, a scoped API key or a service login of its own usually exists.
- When setting up an account for the owner, switch two-factor on and hand the enrolment page to the owner through the live view. They scan the setup code with their own device and keep the backup codes, so neither passes through the agent. Record only that two-factor is on and who holds it.

## A code for a sign-in the agent started

The owner receives the code on their own device for a sign-in the agent started, and enters it into that sign-in themselves. The code never passes through chat, the agent's context or its output.

- Never ask for a code in chat. Give the owner a way to enter it directly. Either open the login page in a browser session they can watch and type into (a shared or live view), or run the login script with a masked prompt that reads the code from the terminal (getpass or stdin) and passes it straight to the page.
- Ask through a quick dedicated channel (a push notification or a single urgent message), with one line saying what it's for, the link to the live view or prompt, and how long the code lasts. Task notes and long chat threads are too slow, and the code expires while it sits there.
- Confirm from records first that the owner has the device or app the code goes to.
- Hold the page that asked for the code open in one long-lived process until the owner has entered it. Each relaunch or extra click that reaches the code screen sends a new code, and a burst of codes can get the account blocked. A browser tab left idle between turns can close, and a reopened code page has lost the pending request.
- Don't read the code field back, log keystrokes or take a screenshot while the owner types. Confirm success from text on the next screen.
- One code, one attempt. If it is rejected, or an accepted code still doesn't get you in, stop and offer the owner the manual route.
- An "approve this sign-in" prompt works the same way. The owner taps approve on their device and the agent carries on in the same session.
- If the owner pastes a code in chat anyway, don't repeat it or type it from the transcript. Ask them to delete the message, let it expire and start a fresh sign-in through the live view. A pasted password or key follows `references/exposure-and-rotation.md`.

Some command-line logins stop at an interactive "enter code" prompt and a plain subprocess call hangs until it times out, which looks like a network fault. Run the tool in a terminal the owner can type into, drive the prompt with a pseudo-terminal that hands the owner's masked input straight through, or use the tool's documented non-interactive option with a delegated credential.

## Never ask anyone else for a code

Don't ask a client, a colleague or any third party to read out or forward a sign-in code. Account takeover scams use exactly that request, and a careful person should refuse it. When a client's account is needed, ask the client to grant the business delegated access (a user seat or a role) instead.

## Codes the agent never handles

Codes that authorise a payment, add a payee, or change bank or security settings. The owner enters those directly, outside any session the agent drives.

## Human verification

CAPTCHAs, identity checks, selfie or document checks and "confirm it's you" screens belong to the human. Open the session, give the owner a link to the live view, wait for them to finish, then carry on in the same session. Never use solving services, stealth tricks or a different identity to get past a check that blocked the agent.

## When to stop

- A lockout or "too many attempts" message. Stop all retries, report the lockout and its stated duration, and switch to read-only work.
- An app-attestation or device check that rejects automated browsers. One attempt proves it. Ask for access through a trusted route the vendor supports.
- A generic "something went wrong" after valid credentials. This is often the site blocking automation or a network reputation issue. Don't reset the password over it.
