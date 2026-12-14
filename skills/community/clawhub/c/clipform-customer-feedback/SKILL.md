---
name: customer-feedback
description: Build a short customer feedback form people actually finish - after a purchase, after an event or after a project - with a quick tap question and an open "why" they can answer by video, voice or text. Use when someone says "I need a customer feedback form", "I need a post-purchase survey", "how do I get feedback after our event?", "how do I find out what nearly stopped people buying?" or "why do my surveys only get 'fine'?". Not for collecting public testimonials, not for anonymous staff feedback or a suggestion box, and not when they only want questions written out as text.
license: MIT
metadata:
  topic: customer-feedback
  guide: https://www.clipform.io/blog/customer-feedback-form/
  template: https://www.clipform.io/templates/customer-feedback-form-template/
---

# Customer feedback

Hear what customers really think after they buy or attend, in their own words, while it is still fresh.

## Why it is worth doing

- AI bots can now pass as humans in online surveys ([Dartmouth, 2025](https://govt.dartmouth.edu/news/2025/11/ai-bots-can-pass-humans-online-political-surveys)). A customer who explains their answer out loud is hard to fake, and tells you what to fix, not just that something went wrong.

## Rules, and why

1. **Ask at the moment, not later.** After a purchase, ask how they found you and what nearly stopped them right after checkout; ask about quality and fit 7-14 days after delivery, once they have used it. After an event, show the link on the closing slide or send it within 2 hours. Wait past 48 hours and you get "it was good".
2. **Keep it short: 3-5 questions, 1-3 after a purchase.** Every extra question is another place to drop off. If you will not act on an answer, do not ask the question.
3. **One question per screen, starting with a tap.** One easy click gets people started, and people who have started tend to finish. Clipform works one question per screen by default.
4. **Ask about a specific moment, never "your experience".** "What nearly stopped you from buying?" names your real objections. "How was checkout?" points at a team that can fix it. After an event, ask "What's one thing we should change for next time?" Keep it neutral: "How much did you enjoy our amazing new feature?" fishes for praise.
5. **Follow every score with a why.** A score of 6 tells you almost nothing on its own. The open follow-up, where someone explains the 6, is where the insight lives.
6. **Let people answer the why by video, voice or text, and never force video.** Typed boxes come back empty or say "fine", but plenty of people will talk for fifteen seconds when they would never type a paragraph. Keep video to the one or two questions where the why lives.
7. **Branch on the first answer.** Happy customers see "What would you tell a friend thinking of buying from us?"; everyone else sees "What's the one thing we should have done differently?". Nobody sees both, and the happy answers often read like testimonials.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: is it after a purchase, an event or something else, and what is the product or event?
2. Call `clipform_get_workflow` with `type: "survey"` and `topic` set from the answer, for example "post-purchase feedback" or "event feedback".
3. Build it with `clipform_create_form`: one tap question first (a single-choice score from 1 to 5 or 0 to 10, or "Really well / It was fine / Not great"), then the open why with video, voice and text allowed, then an end screen. Add the branch from rule 7 with `clipform_set_logic`.
4. Call `clipform_get_share_code`. After a purchase, put the link in the order confirmation email; at an event, put it on the closing slide as a QR code.
5. When answers come in, use `clipform_get_results` for themes and quotes and `clipform_get_responses` for typed answers. Both show video and voice answers as placeholders, so send the user to the responses link from `clipform_get_form` to watch the ones where tone changes the meaning. Reply to low scores fast, and tell customers what you changed.

## Read more

- The full guide, with questions for every stage: [Customer Feedback Forms People Actually Fill](https://www.clipform.io/blog/customer-feedback-form/)
- After a sale: [Post-Purchase Survey Questions (and When to Ask)](https://www.clipform.io/blog/post-purchase-survey/)
- After an event: [Event Feedback Form: What to Ask + Get Replies](https://www.clipform.io/blog/event-feedback-form/)
- When you need the why on video: [Video Feedback Form: Template and Setup Guide](https://www.clipform.io/blog/video-feedback-form/)
- Try the example, then copy it: [Customer feedback form template](https://www.clipform.io/templates/customer-feedback-form-template/)
