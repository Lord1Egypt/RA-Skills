---
name: one-way-video-interviews
description: Build a one-way video interview - candidates or performers open a link, answer your questions on camera in their own time, and you review when it suits you. Covers screening job applicants and collecting self-tape or dance auditions for a casting call. Use when someone says "I need to screen 200 applicants", "how do I set up an async video interview?", "one-way interview questions", "I need an audition form for self-tapes" or "how do I collect dance audition videos?". Not for a live interview or call, not for collecting customer testimonials, and not when they only want interview questions written out as text.
license: MIT
metadata:
  topic: one-way-video-interviews
  guide: https://www.clipform.io/blog/async-video-interview/
  template: https://www.clipform.io/templates/job-application-form/
---

# One-way video interviews

Screen candidates or collect audition tapes without booking a single call, and compare everyone on the same questions.

## Why it is worth doing

- 67% of recruiters spend 30 minutes to 2 hours just scheduling a single interview ([Yello, 2020](https://yello.co/blog/interview-scheduling-statistics/)). A one-way interview needs no scheduling: both sides do their part when it suits them, and every candidate gets the same questions.
- Self-tape auditions are now the industry standard ([allcasting, 2025](https://allcasting.com/blog/audition-tips/self-tape-audition-guide-2025-2026)). An audition form gets every tape, headshot and detail into one place instead of an inbox of files and expiring links.

## Rules, and why

1. **4-6 questions, 10-15 minutes in all.** Every extra question loses candidates, and good ones have other options. For a casting call, about ten fields is the ceiling: each one is a drop-off point when 100 people apply.
2. **Open with a short video of you.** Thirty seconds on who you are, how many questions there are and how long it takes. Text-only prompts feel cold, and seeing who is asking makes the camera feel less like a test. Attach your clip (a link or a file) once the draft is built, or record it in the Clipform builder.
3. **Ask short, specific questions that are hard to fake.** "Walk me through your last role in 60 seconds" beats "tell me about yourself", which gets rambling answers. Skip anything already on the CV. There is no live follow-up, so build it into the question: "Describe a problem you solved, then what you would change if you did it again."
4. **Put the exact brief on the recording screen.** For a self-tape: the length (60-90 seconds, with a maximum), landscape, chest-to-head framing, a short slate with name and role, and the sides. For dance: the whole body in frame, under three minutes, and what to perform. Vague instructions get tapes you cannot compare, and specs in a separate email get missed.
5. **For casting, ask which role and whether they can make the dates.** A role choice lets you review every tape for one character in one sitting. A plain yes/no against the dates you show catches the schedule clash that most often breaks a casting decision later.
6. **Tell people what to expect before they start.** Mention the video step in the job ad or casting call, not after they apply. Say how many questions, how long, that notes are fine, and that you want clear communication, not perfection. A surprise camera step feels like a bait-and-switch.
7. **For a job screen, never make the camera the only way in.** Some candidates find recording hard, and some have a disability that makes it difficult. Allow voice or text answers, or offer a live call. For an audition the tape is the point, so keep video there.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: is it a job screen or a casting call, and what role is it for?
2. Call `clipform_get_workflow` with `type: "application"` and `role` set from the answer.
3. Build it with `clipform_create_form`: a contact details step, then for casting a role choice, a yes/no on the dates and a photo step for the headshot, then the 4-6 questions as open answers, one per screen. Put the brief from rule 4 in the prompt. Allow video, voice and text for a job screen; video for an audition.
4. Call `clipform_get_share_code` and give them the link for the job ad or casting call.
5. When answers come in, use `clipform_get_results` for the overview. It and `clipform_get_responses` show video answers as placeholders, so send the user to the responses link from `clipform_get_form` to watch each person's videos. It is a filter, not a verdict: a person decides who gets a live call.

## Read more

- The full guide, with questions to ask and avoid: [Async Video Interviews: How They Work](https://www.clipform.io/blog/async-video-interview/)
- For casting calls: [Audition Form: Collect Video Submissions](https://www.clipform.io/blog/audition-form/)
- Recording tips to pass on to actors: [How to Make a Self-Tape Audition: Actor's Checklist](https://www.clipform.io/blog/self-tape-audition/)
- For studios, companies and competitions: [Dance Audition Form: Collect Video Submissions](https://www.clipform.io/blog/dance-audition-form/)
- Try the example, then copy it: [Job application form template](https://www.clipform.io/templates/job-application-form/)
- Try the example, then copy it: [Casting form template](https://www.clipform.io/templates/casting-form/)
