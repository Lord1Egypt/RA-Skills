---
name: people-also-ask
description: Research the questions people search on Google about a topic with PeopleAlsoAsk.ai, then turn them into article outlines, FAQ sections, content briefs or video ideas. Use when the user asks what people ask or search about a topic, wants "People also ask" questions, question-based keyword research, an FAQ built from real questions, or content ideas grounded in search demand.
---

# People Also Ask research

This skill uses the PeopleAlsoAsk.ai MCP server (`https://peoplealsoask.ai/mcp`). If its tools (`find_questions`, `get_related_questions`, `answer_question`, `list_searches`, `get_search`, `get_account`) are not available, tell the user to add that address as a connector and sign in. Setup steps: https://peoplealsoask.ai/mcp-server

## How to research a topic

1. Reduce the request to a short topic of 1 to 5 words ("standing desk", not "what should I know before buying a standing desk for my home office"). Short topics return far more questions.
2. Call `find_questions` with the topic. Pass `language` (and `country` when the user names a market) if the work is not in English.
3. Read the groups. Each group is a question word (what, how, why, can, is...). Together they show what people want to know: definitions, how-to steps, comparisons, costs, problems.
4. Only when the user wants more depth on a specific question, call `get_related_questions` for it. Do not expand every question.
5. Use `answer_question` only when the user asks for an answer written in the short "People also ask" style. For ordinary writing, write the answer yourself.

## Using the results

- **Article outline:** pick the 6 to 10 questions that cover the topic from start to finish, order them the way a reader would ask them, and use them (lightly reworded) as headings.
- **FAQ section:** choose questions with one clear answer, keep the user's wording close to the searched wording, and answer each in 40 to 60 words.
- **Content plan:** group questions by intent (learn, compare, buy, fix) and suggest one piece of content per group.
- **Video or post ideas:** prefer "why", "can" and "is" questions; they make stronger hooks than "what is" questions.

Always say where the questions came from. Questions marked "(AI suggestion)" were written by AI because Google had few for that topic; keep that label when you show them, and do not present them as search data.

## Plan limits

The tools run on the user's PeopleAlsoAsk.ai plan. A free account has one search; repeating an earlier topic is free. Linked questions and answers need a paid plan. When a tool says an upgrade is needed, tell the user plainly, share the link it returns, and do not retry. `get_account` shows the plan and what is left. Earlier searches can be reopened for free with `list_searches` and `get_search`.
