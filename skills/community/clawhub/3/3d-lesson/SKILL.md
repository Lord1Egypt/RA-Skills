---
name: 3d-lesson
description: Turn a topic or study material into an interactive 3D lesson with animated scenes, hands-on experiments and a quiz. Use for guided simulations in a working café, on a circuit board, at a service desk or in a full office with eight animated characters. Deliver a standalone offline HTML file and editable source code.
metadata: {"openclaw":{"emoji":"🎓","requires":{"bins":["node","npm"]}}}
---

# 3D Lesson

Build a working simulation that learners can pause, explore and explain. Deliver the **offline HTML file** and **editable project** unless the user asks only for a plan or script.

## Café Sol · Interactive café in Brazilian Portuguese

![Camila orders an espresso and the Café Sol team works through a queue](https://raw.githubusercontent.com/cbbathaglini/skill_3d_lessons/main/docs/images/cafe-sol.gif)

[Read the original prompt](https://github.com/cbbathaglini/skill_3d_lessons/blob/main/3d-lesson/assets/cafe-sol/PROMPT.md) · [Download the generated HTML](https://github.com/cbbathaglini/skill_3d_lessons/raw/refs/heads/main/docs/examples/cafe-sol.html) · [Build from source](https://github.com/cbbathaglini/skill_3d_lessons#cafe-sol)

> Use $3d-lesson to run the Café Sol example with --cafe-sol. Keep it in Brazilian Portuguese and give me the offline HTML and editable project.

In scene 9, compare a second cashier, extra pickup staff and a second espresso machine. All three runs start from the same queue. The skill includes the source, simulation, quiz and original brief.

## Scheduled Pix · Full office example

![Nuvia Tech’s eight-person team follows a requirement from the first message to a meeting](https://raw.githubusercontent.com/cbbathaglini/skill_3d_lessons/main/docs/images/scheduled-pix.gif)

[View the example and download the offline lesson](https://github.com/cbbathaglini/skill_3d_lessons#scheduled-pix). The preview is optional. The skill includes all the source files needed to build the office locally.

## Turn the topic into a scene

1. Use English by default for the entire lesson, including the interface, accessibility labels, feedback and reading mode. If the user requests another language, adapt those strings, the document language and relevant test expectations together.
2. When given only a topic, assume a beginner audience and focus on one concrete question. For a broad topic, choose a clear scope, split the objectives across lessons and follow one case throughout. State the scope when delivering the lesson. Ask for clarification only when an ambiguity would materially change the result.
3. Identify a likely misconception and the observation that will resolve it. Check technical, regulatory or time-sensitive claims against the supplied material or primary sources. Include editions and sections when relevant. Distinguish established facts, modeling assumptions and fictional events. Never invent citations, exam questions attributed to a real institution or author credits.
4. Honor the requested setting. Choose `office` for decisions, approvals and document handoffs. Choose `board` for components, messages, queues and competition for resources. When either setting fits, start with the office. Change the geometry or motion if the analogy could mislead learners.
5. For the standard template, write three steps per lesson. Pose a problem and invite a prediction, show the operation that explains the result, then let the learner change one condition while holding the others fixed. End with a question that applies the rule to a new case. Explain the answer and link back to the relevant step.
6. Specify who acts, what moves, the starting state and the visible consequence. Give each speaker a short line. Use the lesson panel to explain the cause and the tip to address the misconception. The learner should be able to spot the change even with the panel hidden.

## Create the project

Use Node.js 20 or later and npm. Resolve `{baseDir}` to the directory containing this file. Pick a new output folder in the user's workspace outside the skill. When revising an existing project, edit that copy and preserve the user's work.

```sh
node "{baseDir}/scripts/create.mjs" ./my-lesson
cd ./my-lesson
npm ci --ignore-scripts --no-audit --no-fund
```

For Café Sol, append `--cafe-sol` to the first command. Build the supplied example in Brazilian Portuguese unless the user requests a translation. Choose this example for a multi-stage service process with queues and measured throughput.

For the full office, append `--team-office` to the first command. Choose it when the user requests Scheduled Pix or needs a team moving between rooms, a handoff and a meeting. This example follows a ten-scene script instead of the standard three-step structure.

The script copies a starter project. It does not call an AI service or require API keys. Dependency installation uses the npm registry or the local cache.

- **Standard project** — Read the [scene guide](references/scenes.md) and the generated `lesson.json`. For a new topic, replace the entire sample, including the cast, sources, assumptions, quiz and answer choices.
- **Café Sol** — Keep the original example intact when asked to run it. For adaptations, edit `story.json`, `simulation/engine.js`, `simulation/movement.js`, `world/cafe.js` and the matching tests together. Treat `PROMPT.md` as a historical example of the design brief.
- **Full office** — Read the [team office guide](references/team-office.md). For the original example, build it as supplied. When adapting it, synchronize `story.json`, on-screen messages, actor movements, camera cues and quiz logic.

Where appropriate, let the learner compare two outcomes. Make the choice change both the scene and its explanation. Implement any calculations, concurrent paths, level maps or subject-specific objects in the project copy. Check that the movement itself illustrates the rule.

## Verify and deliver

```sh
npm test
npm run build
npm run preview
```

The preview command uses Playwright to test the local file in Chromium or Chrome and save screenshots. If neither browser is available, use another available browser for manual checks or run `npx playwright install chromium` when installation is permitted. Report any gaps in testing.

- Inspect the beginning, middle and end of the action, the alternate outcome and the mobile view. Correct clipping, collisions, hidden objects and unreadable labels. Test rotation, focus, pause, replay and timeline scrubbing. Check the sequence against the source and solve the quiz independently.
- Open `dist/index.html` directly without a server. Keep dependencies, the font and license notices inside the HTML. Verify that reading mode still works when WebGL is unavailable.
- Share the HTML and project paths, one interaction to try and the verification results. Exclude `node_modules` from archives. Publish only when asked.
