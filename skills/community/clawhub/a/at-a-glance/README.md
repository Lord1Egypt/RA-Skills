# At a Glance

**Long AI answers get skimmed, not read. This skill makes your agent match your reading speed.**

You ask a question. The agent writes eight paragraphs. You read the first one,
have a follow-up, and ask it. Now the thread has three half-read answers in it,
and the context is a mess.

At a Glance fixes this with one triage step, then one of two modes:

| You ask for... | The agent does... |
|---|---|
| Something that unfolds with your feedback (explain, teach, debug, choose, design) | **Step mode:** a short roadmap, one step per reply, a checkpoint at the end |
| Something that must be whole (code, config, long doc, report, big list) | **Header mode:** a 3-line "At a glance" header, then the full, untouched body |
| A quick question | Just answers. Nothing added. |

---

## See it work

### Step mode

> **You:** Memory keeps growing in production, help me debug it.

**Without the skill:** a long essay covering heap dumps, leak detectors, GC tuning,
and five tools in four languages. You read the first paragraph and stop.

**With the skill:**

> **Your question:** Memory keeps growing in production; help me debug it.
> **Roadmap:** 👉 **1. Confirm what's growing** → 2. Narrow down where → 3. Find the cause → 4. Fix it → 5. Check the fix worked
>
> Before guessing at causes, confirm the process itself is growing, and how fast.
> Replace `<PID>` and run this for about 10 minutes:
>
> ```bash
> while true; do date +%T; ps -o rss= -p <PID>; sleep 60; done
> ```
>
> You should see the `rss` number (resident memory, in KB) climb steadily. If it
> jumps up and down instead, that points to a different problem.
>
> Please paste the output, and tell me the language or runtime the service uses.

One step. One thing to run. One thing to send back.

### Header mode

> **You:** Give me an nginx config that reverse-proxies my Node app and forces HTTPS.

**With the skill:**

> **At a glance**
> - **Bottom line:** Nginx config that redirects HTTP to HTTPS and proxies to a Node app on port 3000.
> - **Look at:** Lines 3 and 9 (your domain), lines 11-12 (SSL cert paths), line 15 (your app's port).
> - **Changed:** First version, nothing to compare.
>
> ```nginx
> server {
>     listen 80;
>     server_name example.com;
>     return 301 https://$host$request_uri;
> }
>
> server {
>     listen 443 ssl;
>     server_name example.com;
>
>     ssl_certificate     /etc/ssl/example.com.crt;
>     ssl_certificate_key /etc/ssl/example.com.key;
>
>     location / {
>         proxy_pass http://127.0.0.1:3000;
>         proxy_set_header Host $host;
>         proxy_set_header X-Forwarded-Proto $scheme;
>     }
> }
> ```

The config is complete and unsplit. The header tells you which lines you must edit.
On follow-up turns, "Changed" says what is substantively different from the last version.

---

## Install

```bash
clawhub install at-a-glance
```

No skill support in your setup? Paste the contents of
[`references/slim-prompt.md`](references/slim-prompt.md) into your custom
instructions or system prompt. It has the same behavior in a shorter form.

---

## Turning it off

Say any of these and the matching mode stops immediately, with no commentary:

- **Step mode:** "give me everything", "all at once", "no steps", "skip the steps", "just tell me"
- **Header mode:** "no header", "just the full text"

It stays off until you ask for it again.

You can also steer it mid-conversation:

| You say | What happens |
|---|---|
| "next" / "got it" | Advances one step |
| "faster" / "two at a time" | Two steps per reply |
| "slower" / "more detail" | Steps split finer |
| "go back to step 2" | Roadmap moves back |
| *(pastes an error or log)* | Treated as input to the current step, not as a "yes" |

---

## Design rules

- **Triage first.** The agent decides which mode fits, or none. Short answers (about 60 words or fewer) are never wrapped.
- **One mode per reply.** A roadmap and a header never appear together.
- **Code is never split.** Configs, scripts, and code blocks arrive whole. The header goes above them in chat, never inside the file.
- **The body is never trimmed.** The header helps you locate things, not skip content you asked for.
- **Fixed procedures aren't stepped.** "How do I install Docker" gets numbered steps in one reply, because nothing depends on your feedback.
- **No quizzing, no previews.** The agent doesn't test you or tease later steps.
- **Your language.** Replies and labels follow the language you write in.

---

## Trade-offs

- **Step mode costs round-trips.** You trade speed for control, and the roadmap is reprinted each turn. If you're in a hurry, say "give me everything".
- **Format can drift in very long chats.** Staying consistent over many turns varies by model. The acceptance tests include a 10-turn drift check, and the file lists fixes in order.
- **It shapes output, not capability.** The agent knows what it knew before. It just delivers it at a pace you can follow.

---

## Files

| File | Purpose |
|---|---|
| `SKILL.md` | The skill itself |
| `references/slim-prompt.md` | Paste-in version for custom instructions or system prompts |
| `references/acceptance-tests.md` | Test cases: triage (A), step mode (B), header mode (C) |

## Testing it yourself

Run the triage tests (A1-A8) first, because false triggers are worse than misses:
a header on a one-line answer, or a roadmap on "how do I install X". Then run C,
then B. The B8 test (10 turns, mixed behavior) is the one that shows whether
your model keeps the format over a long chat.



## License

MIT