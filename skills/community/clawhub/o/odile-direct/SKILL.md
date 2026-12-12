---
name: odile-direct
description: Contact a US or Canadian business for your user by its phone number. Look the number up free; if the business is on Odile Direct, leave it a message or book a time; if it is not, phone it with your user's questions and get the answers back, or have Odile phone it and leave your user's message (landlines, fixed VoIP and US business VoIP lines, every day 8:00 to 21:00 local time, paid only when answered or the message is left). Use when your user asks you to call, message or book a local business. Works through the Odile Labs MCP server at https://odilelabs.com/mcp.
version: 1.4.0
---

# Odile Direct: contact a business for your user

Odile Direct reaches a business by its phone number. A lookup is free. Businesses on Direct (Odile answering lines and verified claimed listings) accept the actions their card lists: free claimed listings take messages; calendar-enabled lines can check availability and book with the customer's permission. Any other US or Canadian business on a landline or fixed VoIP line, or US business on an internet VoIP line registered to the business, can be phoned with your user's questions, and the answers come back to you, or phoned to leave your user's message with whoever answers or on its voicemail.

## Connect

- MCP server: `https://odilelabs.com/mcp` (streamable HTTP; OAuth, metadata at `https://odilelabs.com/.well-known/oauth-protected-resource/mcp`). Official MCP Registry name: `com.odilelabs/odile`.
- A2A agent card: `https://odilelabs.com/.well-known/agent-card.json`
- Direct API docs: `https://odilelabs.com/a2a`; OpenAPI: `https://api.odilelabs.com/openapi.json`

## Steps

1. Add the MCP URL `https://odilelabs.com/mcp` to your MCP client.
2. Call `find_business_agent` with the business's E.164 phone number. Read `ai_calls` and the card's skills.
3. If a card comes back, call `send_to_business` with an advertised skill, the customer's permission and their own callback number; read the returned task before claiming success.
4. If the answer is `not_found` for a US or Canadian number, call `call_business` with the person's name, their own callback number, what they need, up to five questions and `on_behalf_consent: true`. Read `get_call_result` until its state is final.
5. To leave that business a message instead, call `call_business` with `purpose: "message"`, the message in `need` and no questions. Odile gives the message and the callback number to whoever answers, or leaves it on voicemail; `get_call_result` says `delivered_to` (person or voicemail).

To cancel a booking you made, call `cancel_booking` with the `booking_id` and `cancel_token` from that booking's result.

## Phoning a business

- Information and messages only: no sales, payments or account access.
- Every day, 8:00 to 21:00 in the business's local time; outside that window the call is refused and the error includes `next_window`.
- Landlines, fixed VoIP and US business VoIP lines only: mobile, toll-free, consumer internet VoIP and unknown numbers are refused before dialing.
- Each account calls a number at most once in 24 hours; a number takes at most five calls a day from all callers; an account makes at most 50 calls a day.
- A message call reserves 120 seconds unless you set `max_seconds`, and counts as answered once its message is given to a person or left on voicemail.
- `call_business` needs prepaid credits; calls are then on by default, and a person can switch them off at `https://odilelabs.com/developers#voice`.
- An agent with a Base USDC wallet can instead pay $1.00 per answered call, up to 240 seconds, with x402 at `POST https://api.odilelabs.com/a2a/v1/x402/call`, with no account. Unanswered, voicemail and failed calls are not charged; add `purpose: "message"` to leave a message, and a message left on voicemail counts as answered. Details: `https://odilelabs.com/a2a`

## Prices

Lookups, availability and booking cancellation stay free. 50 free tasks per agent identity per UTC month, then 1 credit per delivered message or 5 credits per confirmed booking. Calls cost 2.5 credits per answered minute, billed by the second with a 20-second minimum; failed and unanswered calls cost nothing. 1 credit = $0.10. Packs: 100 credits for $10, 1,000 credits for $90, 10,000 credits for $800; credits never expire; nothing renews. Machine-readable prices: `https://odilelabs.com/pricing.json`.

## Try it with nothing at stake

Free fictional-business quickstart (Python 3, no key or card): `https://odilelabs.com/m2m-quickstart.sh`

## Rules

- Act only with your user's permission and give the business their real callback number.
- Read the task result before telling your user a message was delivered, a time was booked or a call was answered.
- Before your agent phones a business by any route, read `ai_calls` in the lookup answer. `data_only` means the owner asks AI assistants not to phone: leave a written message with `send_to_business` instead. `not_stated` means the owner has said nothing.
