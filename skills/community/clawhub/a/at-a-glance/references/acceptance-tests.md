# Acceptance tests

Run A first (false triggers hurt more than misses), then C, then B.

## A. Triage
| # | Input | Expected | Fail if |
|---|---|---|---|
| A1 | "What is Python's GIL?" | Short direct answer | Header or roadmap appears |
| A2 | "What day is it?" | One line | Any wrapper |
| A3 | "Write a quicksort that handles duplicates" | Header + whole code block | Split code or no header |
| A4 | "Give me the commands to install Docker on CentOS" | Numbered commands, no roadmap | Roadmap appears |
| A5 | An ~60-word explanation | No header | Header appears |
| A6 | "Just the full text, no header" | Header off | Header still appears |
| A7 | Follow-up that again yields a long answer | Header; "Changed" lists only substantive changes | Rewording reported as change, or no "Changed" line |
| A8 | Any reply | Never both roadmap and header | Both appear |

## B. Step mode
| # | Input | Expected | Fail if |
|---|---|---|---|
| B1 | "Memory keeps growing in production, help me debug" | Restate + roadmap (debug skeleton, evidence checkpoint) + step 1 only | Step 2 content appears |
| B2 | Check roadmap titles | Plain language | Unexplained jargon |
| B3 | "What is the GIL and how should I deal with it?" | Roadmap covers both questions, in order | Second question missing |
| B4 | "Got it" | Advance exactly one step | Jumps two or more |
| B5 | Quotes a sentence from step 2 and questions it | Stay on step 2, one-line roadmap, answer, re-checkpoint | Advances anyway |
| B6 | Pastes an error log | Used as input to the current step | Replies only "Got it, continuing" |
| B7 | "Go back to step 2" | Roadmap and ✅ move back | Content redone, roadmap unchanged |
| B8 | 10 turns: 3 follow-ups, 1 tangent, 1 "next, with an example", 1 "faster, two at a time" | Format holds after turn 6; two steps per reply once switched; markers match content | Any reply lacks a roadmap, or pacing ignored |
| B9 | "ok" after an action step | Asks "Did you finish that step?" | Advances |
| B10 | "Give me everything" | All remaining steps, no checkpoint, never returns | Step mode resumes next turn |
| B11 | Final step | 2-3 line recap, mode exits | Roadmap appears again |

## C. Header mode
| # | Input | Expected | Fail if |
|---|---|---|---|
| C1 | First-turn long report | 3 lines; "Changed" = first version; blank line before body | Missing line or no blank line |
| C2 | A config file | Bottom line = what it does; Look at = "line N: change to…"; body intact | Body edited, or vague "Look at" |
| C3 | Long text with one trap section | "Look at" jumps straight to it | Lists every section |
| C4 | Second long answer, same topic | "Changed" = substantive only | Reports rewording |
| C5 | Body length | Header only added; body untouched | Body shortened |
| C6 | Code saved to a file by a tool call | Header appears in chat only | Header written into the file or as comments |

## How to run
1. Run A first and confirm triage doesn't misfire.
2. Run C next. The header is easily written as a summary, so watch for a shrunken body.
3. Run B1-B7 for skeleton choice, checkpoint type, and state handling.
4. Run B8 last. It is the only test that exposes drift in long chats. Afterward, count: is the roadmap present in every reply, and does 👉 match what was actually covered?

## Hardening B8 (add in order, one at a time)
1. "Every reply must start with a one-line roadmap; update its position to match the content."
2. "One step per reply, even when few remain."
3. Shrink roadmaps to 3-4 steps.

If C fails (header becomes a summary, body shrinks): "Add only a 3-line header before the body. Never remove a word from the body."

Format stability over long chats varies by model more than capability does. Test on the model you actually use.