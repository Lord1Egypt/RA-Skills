---
name: suggestion-box
description: Build a digital suggestion box or anonymous team feedback form that people trust enough to be honest in - no name or email needed, a specific prompt instead of "any suggestions?", and answers by text, with voice or video for people happy to be identified. Use when someone says "I need a suggestion box for work", "how do I get honest anonymous feedback from my team?", "set up an anonymous feedback form for staff", "what should I put in our suggestion box?" or "how do I make a digital suggestion box?". Not for named surveys like performance reviews, not for people who are leaving (that is an exit survey), and not when they only want suggestion prompts written out as text.
license: MIT
metadata:
  topic: suggestion-box
  guide: https://www.clipform.io/blog/suggestion-box-ideas/
---

# Suggestion box

Give your team a safe, always-open place to say what would make work better, and show them you act on it.

## Why it is worth doing

- Only 20% of employees worldwide were engaged at work in 2025, down from 21% the year before ([Gallup, 2026](https://www.gallup.com/workplace/697904/state-of-the-global-workplace.aspx)). When people do not feel heard, they stop talking.
- 43% of US workers who stayed silent about misconduct feared it could cost them their job ([IBE, 2024](https://ibe.org.uk/ethicsatwork2024.html)). A channel that is truly anonymous is how you hear what they will not say to your face.

## Rules, and why

1. **Ask one specific prompt, and change it every one to two weeks.** "Any suggestions?" gets silence or complaints about parking. "What is the most frustrating process you deal with?" gets something you can act on. A new prompt also shows someone is reading.
2. **Keep it short: a category, the suggestion, and an optional follow-up.** If it feels like filing a report, people will not bother. A category (culture, processes, management, perks, customers) lets you route each idea to the right person.
3. **Never ask for a name or email up front.** Even a visible optional email field makes people assume you will see it, so they soften their answers or skip the form. If someone wants a reply, let them opt in at the end.
4. **Text first, with voice and video optional.** Text is the most anonymous format. A voice or a face identifies people, so offer them only for those who are happy to be known.
5. **Say exactly what the reviewer can see, at the top.** People only speak up when they trust the form is private. Clipform does not ask for a name or email, but each response still records the device and rough location, so tell people that too.
6. **One or two background questions at most, and one link sent to everyone at once.** Department plus role plus tenure can narrow a small team down to one person. If the filters could leave fewer than five people, drop one. Personal links and staggered send times leak identity too.
7. **Review every two weeks and post what you are doing about it.** Sort ideas into acting on it, not now, and not feasible, and say why. When people see suggestions lead to action, more come in. When nothing happens, they stop.

## Build it with Clipform

This needs the Clipform connector. In Claude Code and Cursor it comes with this plugin. In Claude or ChatGPT, add Clipform from the directory first. In OpenClaw, run `openclaw mcp add clipform --url https://mcp.clipform.io/forms --transport streamable-http --auth oauth`, then `openclaw mcp login clipform`. In any other MCP client, connect `https://mcp.clipform.io/forms`.

1. Ask at most two things: what is the first prompt (or which area: culture, processes, management, perks, customers), and should people be able to ask for a reply?
2. Call `clipform_get_workflow` with `type: "survey"`, `topic: "suggestion box"` and `anonymous: true`.
3. Build it with `clipform_create_form`: an opening screen saying what is and is not collected, a category choice, then the prompt as an open answer with text first and voice and video optional. If replies are wanted, add a "Want us to follow up?" choice and use `clipform_set_logic` so only a yes leads to a contact details step. End on a screen that says when you review and where updates are posted.
4. Call `clipform_get_share_code` and give them one link for everyone. Suggest pinning it in the team chat and putting a QR code to it in the break room.
5. Every two weeks, use `clipform_get_results` to pull out the themes. Report themes, never individual answers. Swap in the next prompt with `clipform_update_node`.

## Read more

- The full guide, with 26 prompts in six categories: [26 Suggestion Box Ideas and Questions for Work](https://www.clipform.io/blog/suggestion-box-ideas/)
- What breaks anonymity and how to fix it: [Anonymous Feedback Forms: Keep Replies Private](https://www.clipform.io/blog/anonymous-feedback-form/)
