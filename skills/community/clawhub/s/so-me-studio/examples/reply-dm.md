# Example — Triage and reply to inbox conversations

> **User:** "Any new DMs? If anyone is asking about pricing, send them my saved 'pricing reply'."

**Agent's reasoning:**
1. Fetch open conversations via `inbox:list`.
2. For each, fetch its messages via `inbox:messages` and check for keywords ("price", "pricing", "cost", "how much").
3. Find the saved reply named "pricing reply" via `inbox:saved-replies`.
4. The user asked for exactly this reply, so send it without a second confirmation. Summarize the rest for the user and send nothing else.

**Agent execution:**

```bash
# 1. List open inbox threads
so-me inbox:list --status unresolved

# 2. For each, read its messages
so-me inbox:messages <conversationId>

# 3. Find the saved reply
so-me inbox:saved-replies            # read the "pricing reply" entry from the JSON

# 4. Reply
so-me inbox:reply <conversationId> --message "<saved-reply-content>"
```

**Reply to user:**

> 4 open conversations:
> - **@designer_jen** (Twitter): asked about pricing → replied with your saved "pricing reply" template ✓
> - **@hello_eric** (Instagram): collaboration request → flagged for your review
> - **+1-555-...** (WhatsApp): order status question → flagged
> - **@maria_b** (LinkedIn): said "thanks!" → no reply needed
>
> Want me to draft replies to the two flagged ones?

## Notes for the agent

- Saved replies live under `inbox:saved-replies` (all) / `inbox:saved-replies <id>` (one).
- A reply the user did not ask for (the two flagged ones here) waits for their yes before it is sent.
- Match keywords case-insensitively. Don't rely on exact title matches — let the user disambiguate if multiple saved replies could fit.
- WhatsApp has stricter rules: only **template messages** outside the 24-hour customer service window. Use `whatsapp:templates <accountId>` and `whatsapp:send <accountId>` for proactive outreach.
