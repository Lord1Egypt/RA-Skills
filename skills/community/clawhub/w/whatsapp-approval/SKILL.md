---
name: whatsapp-approval
description: Ask the user on WhatsApp before you spend money, delete or publish, and send a WhatsApp message when a job is done or fails. Needs a pingwa key.
homepage: https://github.com/grzgrzgrz3/pingwa-plugin/tree/main/skills/whatsapp-approval
metadata:
  openclaw:
    emoji: "✅"
    homepage: https://github.com/grzgrzgrz3/pingwa-plugin/tree/main/skills/whatsapp-approval
    os:
      - macos
      - linux
    requires:
      env:
        - PINGWA_KEY
      bins:
        - curl
    primaryEnv: PINGWA_KEY
    envVars:
      - name: PINGWA_KEY
        required: true
        description: pingwa API key (pw_...). It sends WhatsApp messages to the phone that owns the key.
---

# WhatsApp approval and notify (pingwa)

This skill does two things on the user's WhatsApp:

1. **Ask:** send a question with buttons and wait for the choice.
2. **Notify:** send one message when a job is done or fails.

It is this one text file. It has no script and no installer. It calls only
`https://pingwa.dev` with `curl`. The messages come from pingwa's own WhatsApp number, so
the user does not link a WhatsApp account.

## Rules

- **Only a clear Approve is approval.** No answer, a timeout, an error, or any other text
  means **not approved**. Do not do the action.
- Send messages only to the owner of the key. Do not add a `to` field. Do not use this
  skill to message customers, leads or other people.
- Never put a password, an API key, a token or other secret in a message. Do not paste raw
  logs or file contents. Write a short summary.
- Never print any part of `PINGWA_KEY`. To check that the key is set, use only this command:
  `test -n "$PINGWA_KEY" && echo "key is set"`. Do not use `curl -v` or `set -x`.
- Copy the commands below as they are. Change only the text, the button names and
  `MESSAGE_ID`.
- Every message counts toward the user's monthly limit. Send one message per finished job,
  not one per step.
- Do not use this skill for conversation. It asks for a decision or reports a result. If the
  user types a question or an instruction there, do not reply to it on WhatsApp.

## Ask before a risky action

Ask before you spend money, delete data, publish, or send something in the user's name.
Also ask when the user told you to ask first.

Put the exact action in the question: what, where, and how much. Keep Approve first.

```bash
curl -sS --max-time 100 -w '\nHTTP %{http_code}\n' \
  -X POST https://pingwa.dev/v1/ask \
  --oauth2-bearer "$PINGWA_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @- <<'JSON'
{"text": "Delete 14 backups older than 90 days from the bucket \"site-backups\"?", "buttons": ["Approve", "Reject"], "timeout": 60}
JSON
```

The command waits up to 60 seconds for the choice. `--max-time` must stay longer than
`timeout`, or you lose the answer and the `message_id`. Wait for its output (with the `exec`
tool, set `awaitResults: true`). A command that still runs is not an answer.

Do the action only if **all three** are true:

- the last line is `HTTP 200`
- `answered` is `true`
- `reply.button_id` is `"b0"` (the first button, Approve)

```json
{"message_id": "abc123", "answered": true, "reply": {"text": "Approve", "button_id": "b0"}}
```

| Result | Meaning |
|---|---|
| `HTTP 200`, `button_id` is `"b0"` | Approved. Do this action once. If an older question was still open, step 3 below applies first. |
| `HTTP 200`, `button_id` is `"b1"` | Rejected. Do not do it. |
| `HTTP 200`, `button_id` is `null` | The user typed other text. Not approved. Send nothing more on WhatsApp, not even an answer. Stop, and tell the user in this session what they wrote. |
| `HTTP 408` | No answer yet. Not approved. Do not send the question again. Get the late answer (see below). |
| Any other code, or `curl` fails | Not approved. The user can still have the question, so do not send it again. |

One approval covers one action. If the action, the amount or the target changes, ask again.
Put a batch in one question: give the count and say what is in it.

Ask one question at a time. A typed answer goes to the newest open question, even if the
user meant an older one. If an older question has no answer yet:

1. Check the older question for a late answer first (see below).
2. Start the new text with "This replaces my question about ...".
3. Accept only a `reply.text` that is exactly the button name (`"Approve"`), not `"1"` or
   `"approve"`. If it is different, ask once more: the user has now written to pingwa, so
   the question has buttons.

### Get a late answer

After `HTTP 408` the question stays open. Do not send it again. Take `message_id` from the
408 answer and wait for the reply. This check does not count as a message:

```bash
curl -sS --max-time 100 -w '\nHTTP %{http_code}\n' \
  "https://pingwa.dev/v1/messages/MESSAGE_ID/reply?wait=60" \
  --oauth2-bearer "$PINGWA_KEY"
```

Read the result with the same table. If there is still no answer, stop. Tell the user that
the action was not done, and give the `message_id`. Before you act on a late Approve, check
that the action is still the same and still needed. If not, ask again.

### What the user sees

- If the user wrote to pingwa in the last 24 hours, the question has buttons.
- If not, the question has numbered options, and the user replies with the number or the
  word. You get the same `button_id`. If several questions are open, the user must reply to
  the message itself (swipe it).

You can send up to 3 buttons of at most 20 characters each. They are `b0`, `b1` and `b2`,
in your order.

## Notify when a job is done or fails

Send one message at the end of the job, when the user asked for it.

```bash
curl -sS --max-time 30 -w '\nHTTP %{http_code}\n' \
  -X POST https://pingwa.dev/v1/notify \
  --oauth2-bearer "$PINGWA_KEY" \
  -H "Content-Type: application/json" \
  --data-binary @- <<'JSON'
{"text": "Nightly export failed ❌\nStep: upload. Error: disk full.\nIt didn't change any data."}
JSON
```

`HTTP 202` means that pingwa accepted the message. The text can have 1 to 1024 characters.

## Write the JSON

Keep the quotes in `<<'JSON'`, so the shell does not change the text. Keep the JSON on one
line. Inside the text, write `\"` for a quote, `\\` for a backslash and `\n` for a line
break. An apostrophe and emoji need no change.

## Errors

Do not send the same message again after an error. Tell the user what happened.

- **401:** the key is missing or wrong. Show the user the setup below.
- **402:** the monthly limit is reached. Tell the user and stop sending. The answer can
  contain payment links. Do not open them and do not buy a plan.
- **429:** too many messages, or the same text too often. Tell the user and stop sending.
- **403** or **409:** the user stopped messages, or WhatsApp cannot reach the phone. The
  `action` field says what the user can do.

## Setup (the user does this once)

You need a pingwa account. The free plan has 30 messages a month, at most 20 a day,
and every message counts. Paid plans have more: https://pingwa.dev/pricing

1. On your phone, open https://pingwa.dev/join/clawhub . WhatsApp opens with the text
   `join clawhub`. Send it. pingwa replies with a key that starts with `pw_`.
2. Optional, safer: send `newkey openclaw send` in the same chat. You get a second key that
   can only send or schedule messages and read the answers to them. Use that key in step 3.
   If pingwa says that this is not available, use the key from step 1.
3. Give the key to OpenClaw. In the Control UI, open **Skills**, then
   **whatsapp-approval**, and save the key. Or put it in `~/.openclaw/openclaw.json`:

   ```json5
   {
     skills: {
       entries: {
         "whatsapp-approval": { apiKey: "pw_..." },
       },
     },
   }
   ```

   OpenClaw gives it to the skill as `PINGWA_KEY`. If your agent runs in a sandbox, see
   https://docs.openclaw.ai/tools/skills-config#sandboxed-skills-and-env-vars
4. Start a new session and say: "Send me a test message on WhatsApp."

Do not paste the key into a chat with the agent or into a file in a repository. To stop all
messages, send `stop` to pingwa on WhatsApp. To cancel a key, send `keys`, then
`revoke <name>`.

Agent: do not ask the user for the key in chat, and do not open the config file to read it.

## Links

- Source: https://github.com/grzgrzgrz3/pingwa-plugin/tree/main/skills/whatsapp-approval
- API: https://pingwa.dev/llms.txt
- Privacy: https://pingwa.dev/privacy

pingwa is an independent service. It is not part of WhatsApp, Meta or OpenClaw.
