---
name: exit-survey
description: Build an exit survey that finds out why people really leave - staff who resigned or customers who cancelled - and let them answer by video, voice or text. Use when someone says "I need an exit survey", "why are my people quitting", "exit interview questions", "find out why customers cancel" or "offboarding survey". Not for people who are staying (that is a stay interview or engagement survey), and not when they only want a list of questions written out as text.
license: MIT
metadata:
  topic: exit-survey
  guide: https://www.clipform.io/blog/exit-survey-questions/
  template: https://www.clipform.io/templates/exit-survey/
---

# Exit survey

Find out why people leave, in their own words, while there is still time to fix it for the people who stay.

## Why it is worth doing

- 42% of employees who quit say their manager or company could have done something to keep them, and 45% say no leader talked to them about their job in the three months before they left ([Gallup, 2024](https://www.gallup.com/workplace/646538/employee-turnover-preventable-often-ignored.aspx)). An exit survey is how you hear the reasons you missed.

## Rules, and why

1. **Send it 2-4 weeks after the last day, not during the notice period.** People still need a reference while they work their notice, so they play it safe. A few weeks later the reference worry has gone and they can look back with some distance. Keep it short to make up for the lower reply rate.
2. **About 10 questions, under 10 minutes.** People who have already left owe you nothing, so every extra question costs you answers.
3. **One question per screen.** One question at a time feels lighter than a wall of fields, so more people reach the end. Clipform works this way by default.
4. **Order the questions: warm-up, why they left, what pulled them elsewhere, their manager, the culture, then one thing they would change.** The hardest questions land better after an easy opener, and ending on "what would you change" gives you something to act on.
5. **Mostly open answers, and let people choose video, voice or text.** Typed answers shrink to "better opportunity". Speaking is quicker and people say more. Never force the camera: a voice or typed option keeps camera-shy people answering.
6. **Say up front whether it is anonymous or confidential.** Anonymous means no name on the answer; confidential means HR knows but managers only see themes. People are only honest when they know which one it is.
7. **Act on what you hear, and tell the team what changed.** If last year's answers sat in a spreadsheet, the next leaver knows and fills it in on autopilot.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: is it for staff or customers, and anonymous or confidential?
2. Call `clipform_get_workflow` with `type: "survey"`, `topic: "exit survey"` and `anonymous` set from the answer.
3. Build it with `clipform_create_form`, using the order in rule 4. Make most questions open answers with video, voice and text all allowed.
4. Call `clipform_get_share_code` and give them the link.
5. When answers come in, use `clipform_get_results` to pull out the themes. Report themes and quotes, not names.

## Read more

- The full guide, with 10 questions in order: [Exit survey questions: why people really leave](https://www.clipform.io/blog/exit-survey-questions/)
- For a live conversation instead: [Exit interview questions](https://www.clipform.io/blog/exit-interview-questions/)
- Try the example, then copy it: [Exit survey template](https://www.clipform.io/templates/exit-survey/)
