# Running the sharks in Codex

The panel needs four sub-agents, one for each shark. The founder asked for them by running this skill, so you do not need to ask again.

## Find the tool
`spawn_agent` is usually in your tool list, under `collaboration`. With some models it is listed as a deferred namespace instead, such as `multi_agent_v1`: load it with tool search first. Only when neither is there do you have no tool that starts sub-agents.

## Start the sharks (Round 1)
Codex runs three sub-agents at a time by default, so the fourth shark starts when one of the first three is done.

1. Call `spawn_agent` for Finance, Market and Product. Name them `finance`, `market` and `product`.
2. Call `wait_agent` until one of them has returned its answer.
3. Call `spawn_agent` for `founder`.
4. Call `wait_agent` until all four answers have arrived. It returns after each update, so call it again while any answer is missing.

For every `spawn_agent` call:
- Set `fork_turns` to `"none"`, or `fork_context` to `false` if that is the field your tool has. The default can copy this whole conversation to the shark, and then it no longer judges the brief on its own.
- Leave the model and the reasoning effort unset, so that all four sharks think with the same model.
- Put everything the shark needs in the message: the text from section 2, with full file paths and the full brief.

If a call fails with "agent thread limit reached", nothing is wrong with that shark. Wait for a running one to finish, then make the call again. Never write a shark's part yourself because of this limit.

## Continue with the same sharks (Rounds 2 and 3)
Send the next round with `followup_task`, or with `send_input` if that is the tool you have. `send_message` does not make a finished shark work again. The same limit applies: send to three sharks, and to the fourth when one has returned.

Wait for all four cards before you start the next round. When you return a card for correction, send it to its shark the same way.
