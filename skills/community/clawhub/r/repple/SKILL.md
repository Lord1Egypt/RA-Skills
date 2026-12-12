---
name: repple
description: Save conversations or notes as Repple flashcards, find cards in Repple, and quiz the user on cards due for spaced repetition. Use when the user asks to save, study, or review material in Repple.
---

# Repple

Connect to `https://repple.sh/mcp` over Streamable HTTP. Ask the user to connect Repple in their MCP client if it is unavailable. Repple signs users in through OAuth. [API and MCP reference](https://repple.sh/docs/)

## Save flashcards

- Use `list_decks` to find the requested deck. Pick a clear match that allows new cards. Ask which deck to use if several match, and create a deck when the user requests one.
- Use `generate_flashcards` for conversation material. Pass the relevant turns as `[User]: …` and `[Assistant]: …`, a short descriptive title, and the requested card count or an estimate suited to the material. Put scope, style, or language instructions in `topic`. The drafts appear in the Repple inbox after generation finishes.
- Use `add_cards` when the user provides exact card text or approves cards you drafted. Check `deck_style` for template fields and keep the default inbox review unless the user asks to save directly to the deck.

## Find and review cards

- Use `search_cards` to find a topic and `get_card` to inspect a match. For a quiz, call `get_due_cards` in the requested deck or across all decks.
- Show one question and wait for an attempt before revealing its answer. If the user asks to record reviews, use `submit_review` with that card's `card_id`, `scheduling_key`, and the user's rating. Fetch the due queue again after each batch.
- Due cards returned by MCP are text-only. Image cards are available for review in Repple.

## API-only clients

If Repple MCP is unavailable and the user has configured an API key in their secret store, use `https://repple.sh/api/v1` with bearer authentication. Use `GET /decks` to find deck IDs and `GET /cards/due` for review. `POST /cards` creates a card directly in a deck, so use it when the user asks to save cards directly. See the [API reference](https://repple.sh/docs/) for request fields. Keep the key out of chat and send it only to `repple.sh`.
