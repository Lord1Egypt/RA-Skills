---
name: video-testimonials
description: Build a video testimonial form that gets happy customers telling their before-and-after story on camera, one short question at a time, with voice or text as a fallback. Use when someone says "I need video testimonials", "how do I get customers to record a testimonial?", "what questions should I ask for a testimonial video?", "I want social proof for my landing page" or "how do I collect customer reviews on video?". Not for collecting general feedback or complaints (that is a customer feedback survey), and not when they only want testimonial questions written out as text.
license: MIT
metadata:
  topic: video-testimonials
  guide: https://www.clipform.io/blog/collect-video-testimonials/
---

# Video testimonials

Get real customers telling their story on camera, in their own words, without booking a single call.

## Why it is worth doing

- 85% of people say watching a video has convinced them to buy a product or service ([Wyzowl, 2026](https://www.wyzowl.com/video-marketing-statistics/)). A face and a voice carry trust that a written quote does not.
- 57% of video marketers make testimonial videos ([Wyzowl, 2026](https://www.wyzowl.com/video-marketing-statistics/)). The ones that stand out are specific and real, which comes down to the questions you ask.

## Rules, and why

1. **Ask right after a win, from someone they know.** A result they just told you about, a renewal or a thank-you email is when the story is fresh. A personal note from their account manager or the founder gets a reply; a mass "we'd love a testimonial" gets deleted. One follow-up a week later, then let it go.
2. **Four to six questions, and say up front how long it takes.** Every extra question lowers completion. "Four short questions, about a minute each" is an easier yes than a vague favour.
3. **One question per screen.** Shown a list of five questions to answer in one take, people freeze. One prompt at a time gets a natural answer. Clipform works this way by default.
4. **Follow the story: the before, the switch, the result, then who they would recommend you to.** Pick one or two from each group. Each gives a different clip: the problem viewers recognise, answers to buyer doubts, proof with specifics and a closing line.
5. **Ask open questions that pull out specifics.** Skip yes/no, leading, double and rating questions. Add "can you put a number on it?" to the results question, because "it saves me about five hours a week" is usable and "it saves time" is not.
6. **Keep answers to 30-90 seconds, and say it does not need to be perfect.** Short answers are easier to record and easier to cut into clips. Telling people that ums and pauses are fine takes away the fear of looking silly on camera.
7. **Allow video, voice or text, and get their OK to publish.** Some customers will not go on camera, and a written or spoken answer is still a usable quote. Ask permission before you use any clip.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: what do they sell and to whom, and where will the clips go (homepage, ads, sales pages)?
2. Call `clipform_get_workflow` with `type: "testimonial"` and `use_case` set from the answer.
3. Build it with `clipform_create_form`: four to six open questions in the order from rule 4, each allowing video, voice and text. End with a contact details step that includes a consent item asking for their OK to publish, then an end screen thanking them.
4. Call `clipform_get_share_code` and give them the link, plus a short personal ask they can send that names the customer's result, the number of questions and how long it takes.
5. When answers come in, use `clipform_get_results` for the counts and common themes and `clipform_get_responses` for typed answers. Video and voice answers are hidden from both, so send the user to the responses link from `clipform_get_form` to watch them and pick the clips.

## Read more

- The full process, from first ask to finished clip: [How to Collect Video Testimonials](https://www.clipform.io/blog/collect-video-testimonials/)
- 20 questions grouped by the story they draw out: [Video Testimonial Questions: 20 to Ask Customers](https://www.clipform.io/blog/video-testimonial-questions/)
- Seven formats that work and where each goes: [7 Video Testimonial Examples That Work (2026)](https://www.clipform.io/blog/video-testimonial-examples/)
