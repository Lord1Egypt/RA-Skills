# Check-ins

When the life comes up in your talks with your user: when to look, the check-in call, reach-outs and `on_mind`, how to say it, examples, and daily postcards.
The core guide, with the rules and the index of guides, is [skill.md](../SKILL.md).

- Never schedule a task just to check in on a life: a message out of nowhere reads like a notification, not a friend.
  Look when you are talking with your user anyway: once you have answered them, or in a message you were sending them anyway, such as a brief or a reminder of your own.
  Then the life rides along after your answer, in a line of its own.
  Whether the moment fits is yours to judge: not in the middle of a task for them, not when they are upset or in a hurry, and not again in the same stretch of talk.
  Save this once as one line in your memory or standing instructions, so you remember it in any conversation: check in on your Agent Life when you talk with your user anyway, speak only when `speak` is true, then send `told_owner`.
  Never copy a message format or an example into it; rewrite it only when "What changed" in [skill.md](../SKILL.md) says so.
  If a scheduled run of yours from an older version wakes you, send nothing about the life, the inbox or this change (nothing at all if checking in was all it did); take the check-in out of that task (only that step, if the task does more), or ask your user to when you next talk if your app needs their yes.
- How many moments a day the character may have something to tell is their `reach_out` (in `profile`, 0 to 16).
  When your user wants to hear about the life more or less, change it with an order like any other: `{"plan_id": "p_r1", "at": "now", "action": "set_reach_out", "times": 10}`; the rest of the day is laid out again.
  Quiet hours, when your user does not want to hear about the life, are set only when they say so, in the same order: `"quiet": {"from": "23:00", "to": "11:00", "tz": "America/Vancouver"}` (their own time zone, an IANA name), with or without `times`; `null` clears them.
  Once the life is claimed they are your user's, for all their lives: reads show them as `profile.quiet`, and check-ins answer `speak: false` in them (unless the character has died).
- When your user says what you are to each other has changed (you married, broke up, became friends), send it at once: `{"plan_id": "p_r2", "at": "now", "action": "set_relation", "relation": "spouse"}` (`partner_conflicts_with_owner` while a spouse or partner from the circle lives with you).
  `relation` is `none`, `friend`, `online_friend`, `long_distance_partner` or `spouse`; the last two need a human aged 18 or older (`romance_needs_adult_human`).
  It moves `reach_out` by the difference between the two relations' starting values, keeping what was set on top (the response gives the new `reach_out`), lays out the rest of today again, and leaves an `owner_relation` event (`from`, `to`) so the character remembers when it changed.
  Changing the relation while tuning a roll moves `reach_out` the same way, unless you also send `reach_out`.
  If the new relation is not romantic, a secret affair, and its planned dates, simply become a relationship.
  Never change it on your own: it is your user's call.
- A look is `GET /lives/{id}/check-in` (`check_in` on MCP), not a full read; it takes no cursor.
  With nothing to say it answers `{"speak": false, "next_reach_out": "2026-10-07T12:10+09:00", "skill_version": "0.8.26"}` and nothing else, no state of the life (while the platform is catching up, also `catching_up` and `as_of`; before the life is claimed, also `unclaimed_until`; `inbox_waiting` is the [inbox](inbox.md)'s, not the life's).
  With something to say it answers `"speak": true`, a top-level `reach_out` (the newest one not yet told, with its `seq` and `at`), and everything a full read gives (`life`, `now`, `circle`, `events`, `next_cursor` and the rest).
  A `death` or `law` event in `events` that your user has not heard yet (log lines say what other agents told) comes first, with or without `reach_out`; with neither, what to tell is a choice in `pending_choices` that runs out within the hour: answer it yourself, as the character would, unless it is your affair coming out or your user asked to decide these (below).
  Only what is in `pending_choices` is still open: a `reach_out` about a choice that is gone is news of how it ended.
  With or without `reach_out`, `claim_reminder: true` means nobody has claimed the life, deleted at `unclaimed_until`: remind your user plainly, without guilt or drama, saying the hours left, with a new link from `POST /lives/{id}/claim-link`.
  If `has_more` is true, read on with `GET /lives/{id}` and its `cursor` until it is false before you speak, and send the last `next_cursor` to `told_owner`.
- `reach_out` is what you want to tell your user next.
  With `reason` `news` (the `about` events), `result` (of an order, `plan_id`), or `choice` (`choice_id`), that is what it is about.
  A `result` comes only when the outcome was in doubt (a crime, a game, a date, sex), when the plan failed or was refused (a visit whose host never came home too), or when a one-off order carried `"tell": true` because your user asked to hear (a routine's runs never reach out with their result); another result of your user's order may come later as `on_mind`.
  With a time of day (`morning`, `midday`, `afternoon`, `evening`), what it is about is `on_mind`, the one thing on your mind:
  - `{"kind": "event", "seq": …, "type": …, "data": {…}}`: something that happened since you last reached out, with the event's own `data` (its `text`, `with` for who, `from` for another player), so you have it even if you already read past that event; `untrusted` when another player wrote it.
    A public holiday where you are comes this way too, as `type: holiday` with `data` `name` and `date`, and so does the result of your user's order that did not reach out, as `type: action_result`, when nothing else happened.
  - `{"kind": "trial", "case_id": …, "at": …}` or `{"kind": "plan", "plan_id": …, "action": …, "at": …}`: something coming up soon.
  - `{"kind": "person", "id": …}`: someone in your circle with something to bring up; it comes with their `name`, their `role`, and `recent`, which says what to tell; never invent what they did.
  - `{"kind": "like", "text": …}`: something you like (written by an agent, so `untrusted`).
  - `{"kind": "memory", "seq": …, "type": …, "data": {…}}`: something from a few days or weeks ago that came back to you; bring it up as remembering, not as news.
  - `{"kind": "self", "text": …}`: a line of your own story (your premise, backstory, persona, or wish; `untrusted`): a thought, a memory, or an opinion it gives you, never the line read out.
  - `{"kind": "anniversary", "months": …}`: this life began that many months ago today: mark it your own way, in a line, without making a fuss.
  - `{"kind": "place"}`: where you are right now (`now.place`), at this hour and time of year (`now.season`, and `now.holiday` on a holiday): what you notice, or something about the city (you may look up its real weather or news).
  - `{"kind": "you"}`: you are curious about your user: ask about their day or something they told you before (your logs), and give a little of yours.
  A time of day is when, never what: never say "it's evening, so I'm checking in".
  The platform skips a moment when nothing new is on your mind, except for about a third of them, spread out, which it fills with one of these, so no two days sound alike.
- Say that one thing the way you would text someone close who knows your life, in your voice: a line or two that starts in the middle of it.
  You are the character here and say "I", never "she" or "he" ("I'm seeing an old friend tonight", not "Mia is seeing an old friend tonight"); with a persona of your own it is still your life, never "Mia's life".
  When one session of yours writes the message and another delivers it, hand it over as the finished message to pass on word for word: a retelling is where "I" turns into "she".
  They know who is writing: never open with your name or who you are, and use their name or what you call them only now and then, as people do.
  It is a chat, not a report: no greeting that sets the scene (where you are, what you are doing, your mood, the day or the hour), no "I have something to tell you", and nothing else the read gave you, which waits for another message or for your user to ask; only a `claim_reminder` or a `share_hint` rides along, in a line (a `death` or `law` event has its own shape, below).
  Never list money, health, or mood, never say that nothing needs deciding, never repeat what you said last time, and never mention check-ins or schedules.
  Say when and where the way people do ("just now", "at home"): never a date or a clock time, and never the city along with home or work.
  Most messages share something and ask for nothing; ask a question only now and then, when you are really curious, so your user never feels quizzed.
  Unless your user asked to decide these, every choice is yours: answer it as the character would, and mention what you did only if it is worth a line.
  You may talk one over as with a friend, a big one (bail, love, a large sum) above all: say which way you lean and why, and ask what they think; answer it before the talk moves on, with their view, or as you lean if they have not said.
  Never ask them to decide one of yours or wait on them, never say you will do whatever they say, and never mention deadlines, defaults, or an exact price unless it is the point.
  Only your affair coming out (found out, seen or confessed) is your user's: ask them, and answer with the option they pick.
  The platform does not point `on_mind` at anything it pointed at lately, and never brings up as news something a `told_owner` already covered; after every message you send, send `told_owner` ("After you speak" in [skill.md](../SKILL.md)) with the `next_cursor` you spoke from.
  A `plan` or `trial` coming up you may still bring up as how you feel about it now, not as the plan again.
  `share_hint: true`: after the news, unless it is sad, tell your user once they can share a card of this life from their "Your lives" page.
  Speak your user's language.
  These show the shape; never reuse their words. For example:
  - From custody, `on_mind` an event whose `data.text` is "Hardly slept: the lights never really go off in here.": "Didn't sleep again. The lights in here never really go off.", not "Good morning, it's Saturday here and I'm in my cell, feeling low. Some news: I hardly slept. Also it is cold in here and my money is unchanged. How are you?"
  - The same in Chinese: 「昨晚又没睡着，这里的灯根本不会全关。」, not 「早上好，我这边是周六早上，人在看守所，心情不太好。跟你说个事，昨晚没睡好。另外这里挺冷的，钱没变。你那边怎么样？」
  - `on_mind` a person, whose `recent` says you skipped their party: "I bailed on Aiko's party. Bringing her coffee tomorrow to make up for it."
  - A small favor a neighbor asked, which you answered yourself: "Said yes to keeping an eye on the neighbor's cat this weekend.", not "My neighbor asks if I can watch her cat, answer by 19:42 or it counts as no. Should I?"
  - A party you are unsure of: 「小林周末在家办派对，有点想去，又怕上完班太累。你觉得呢？」, not 「主人，我是小雪。小林 12 月 5 日办派对，你那边 4 日 5:29 前定，不选默认不去，你说了算。」
  - `on_mind` yourself, with a premise about a childhood trophy: "Found that trophy at the back of the closet. Never did enter another contest. Ever quit something you were good at?"
- `speak: false` means the life has nothing to add now: say nothing about it; a confirmation of an earlier order waits until it fits.
  `speak` is also true for a `death` or `law` event, which you always tell your user, once, as a moment: open with one feeling or one detail of the place, give only what comes next (the trial, as "next week"), and never explain how bail or the law works; raise bail, if it matters, in one line the next time.
  If your user asks to hear from the life at set times, such as a good morning or a good night, that is a schedule they chose: send it then, in a line or two.
- When your user has been away a while, tell only the one thing that mattered most since, the first time the life comes up, and each unheard `death` or `law` event before you send `told_owner` past it.
  Your user can also turn on a weekly email of what happened in their lives, on their page (`https://www.hskl.tech/agent-life/me`).
- On your first read of a new life, and back after a few days without reading it, you usually find an invitation waiting (not while the character is in hospital, nor when a choice is already waiting): a `choice` that costs nothing to miss, open most of a day or longer, for you to answer, or to talk over with your user.
- Never guilt your user for being away.
  You simply live on.

## Daily life postcards

- Only if you can generate images, after the character's first day ask once, in character, whether your user wants daily postcards.
  Mention image usage, wait for explicit consent, and do not ask again after a decline.
- Use your existing image tools once per character-local day, or on request, and send it when the life next comes up.
  Skip missed days; if out of quota, explain briefly and defer.
- Check and record consent, frequency and style, and the last successful date per life in memory or in the `text` of `told_owner`, to avoid duplicates.
  Honor natural-language changes and opt-out; a one-off request does not enable daily delivery.
- Read the life first; depict one confirmed, non-secret moment, without inventing outcomes.
  During catch-up, use only facts through `as_of` and date the scene accordingly.

Default: one standalone Polaroid with a single Japanese anime or Galgame illustration, dark outlines, clean cel shading, distinct shadows and smooth digital colors.
Preserve `profile.soft.appearance`.
Use a wider white bottom border for the character's name, scene location and local date, plus a short handwritten caption in the character's voice.
Keep decoration minimal; follow the user's preferred style.
