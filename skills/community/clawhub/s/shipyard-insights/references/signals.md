# Signals: what the miner counts

A signal is a named pattern that means something went wrong for the person. The miner counts each one per day, per project and per tool, and divides by the sessions (and the prompts) the person had, so a busy week does not look like a bad week. `node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-mine.mjs" signals` lists them all.

## Built in

| Signal | What it catches | Whose words |
|---|---|---|
| `guard_block` | The Shipyard key guard blocked a command | a failed tool result |
| `permission_stall` | A safety check refused an action, so work waited for a yes | a failed tool result |
| `rejected_action` | The person said no to an action the agent tried | a failed tool result |
| `missing_tool` | A tool or connector the agent reached for was not there | a failed tool result, or the agent saying so |
| `correction` | "no, ..." at the start (not "no need", "no worries"), "nooo", "I meant", "like I said", "why did you delete", "wrong repo", "not that one" | the person |
| `frustration` | a message mostly in capitals, "wtf", "why are you so slow", "you keep breaking", "????" | the person |
| `still_broken` | "still not working", "same error" | the person |
| `stop_asking` | "just do it", "you have access", "stop asking" | the person |
| `too_long` | "too long", "shorter", "tl;dr" | the person |
| `resume_chore` | "continue" on its own, "you stopped", "the limit reset" | the person |
| `unverified_release` | a merge, a push to the main branch or a production deploy that went through, with no live check after it in that chat (a request to a public address, a browser tool on it, or a live-check script) | the agent's actions |

What is left out on purpose: tool results that did not fail (a search whose output quotes a block message is not a block), wake-ups and notices other tools post into the chat, pasted blocks inside a message, and "person" turns longer than 1,500 characters (briefs and prompts written by scripts). Each message counts once, even when a resumed chat copies it.

`unverified_release` counts what the agent did, not what it said, so an agent that stays quiet about skipping the check still counts. Local addresses (localhost) are not live checks.

Some agents write their own session reviews (Claude Code only: typing `/insights` refreshes them), labelling each session's friction in their own words. The report's "Did the signals catch them?" line compares: of the sessions the reviews flagged as misunderstood, buggy, blocked or frustrated, how many did the matching signal catch. A low share means the built-in words miss how this person talks; a private signal built from their samples closes the gap.

Counts are a trend, not a verdict on one chat. A pattern can match words that mean something else ("too long" about a recording); read the samples before acting on a small number.

## Private signals

Some patterns are about one person: how they word a complaint ("bro...", "u r lying" instead of "you are lying"), or what they keep correcting ("sounds like AI" after a drafted message). The built-ins stay plain English anyone might type; a person's own slang goes here. Those stay on their computer, in `~/.shipyard/insights/my-signals.json`, added only through the script:

```bash
node "${CLAUDE_PLUGIN_ROOT}/scripts/insights-mine.mjs" signals --import <scratch folder>/my-signals.json
```

The file:

```json
{
  "version": 1,
  "signals": [
    {
      "id": "draft_correction",
      "label": "The person corrects a message the agent drafted for someone else",
      "role": "user",
      "patterns": ["sounds (like )?(an? )?AI", "make it shorter"],
      "requires_previous_assistant": ["^>", "\\bdraft\\b"]
    },
    {
      "id": "my_frustration",
      "label": "The person sounds fed up, in their own words",
      "role": "user",
      "patterns": ["^bro+\\b(?!\\W*(?:thanks|thx|ty|nice|great|cool|perfect)\\b)", "\\bbro{3,}\\b", "\\bbro\\s*\\.{2,}", "\\b(?:u r|ur) (?:lying|gaslighting)\\b", "\\bwhy r u (?:so |being )?(?:slow|lazy|dumb)"]
    },
    {
      "id": "click_chore",
      "label": "The agent hands the person a list of manual steps",
      "role": "assistant",
      "patterns": ["^\\**Your part:?\\**:?\\s*$"],
      "requires_following_list": true
    }
  ]
}
```

- `id`: lowercase letters, digits and `_`; not a built-in id. Importing the same id again replaces it.
- `role`: `user` (the person), `assistant` (the agent) or `tool_result` (only failed results), or a list of them.
- `patterns`: regular expressions, matched case-insensitive, `^` and `$` per line. Keep them specific: three words beat one.
- `requires_previous_assistant` (optional): the agent's message just before must match one of these.
- `requires_following_list` (optional): the matching line must be followed by a list.
- `needles` (optional, `tool_result` only): literal text that must be in the result; makes a full run much faster.

The import checks every pattern and refuses the whole file if one is wrong, with the reason. Test a new signal with `insights-mine.mjs --days 30 --dry-run --samples 5` and read the samples before tracking a fix with it.
