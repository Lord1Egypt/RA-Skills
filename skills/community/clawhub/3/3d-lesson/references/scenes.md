# Scene guide

## Lesson file

Use [the office example](../assets/template/lesson.json) for queues and stacks or [the circuit board example](board.json) for a route with an intermediate stop. Write plain text in `lesson.json`. All indices start at zero.

| Field | Meaning |
| --- | --- |
| `title`, `world` | Topic in the header and setting, either `office` or `board`. |
| `stations` | Three entries ordered left, center, right. Give each a `name`, a short `role` and an `info` description for the inspector. On the board, set the optional `device` to `ram`, `screen` or `server` to add hardware. |
| `model`, `sources` | Describe assumptions and limitations in `model`. List the references you used as strings in `sources`. If you used no external references, describe the origin of the material and use an empty list. |
| `lessons` | An array of lessons. Each has a `title` that suggests a question or outcome, three entries in `steps` and a `quiz`. |
| `quiz` | Write the question in `ask`, two to five distinct answers in `options`, the correct index in `answer`, the reasoning and likely misconception in `why` and the step index to revisit in `review`. |

Each step lasts ten seconds. Learners advance manually by default. Auto mode plays consecutive steps.

| Step field | Meaning |
| --- | --- |
| `title`, `text`, `tip`, `detail` | A short heading, explanation, key distinction and worked example or limitation. |
| `speaker`, `line`, `event` | Speaker index from 0 to 2, first-person dialogue and a short description of the operation. |
| `from`, `to`, `token` | Origin and destination. Stations use 0 to 2. The front platform is 3. Label the moving object with up to eight characters. |
| `via` | Optional intermediate station from 0 to 2, distinct from both endpoints. For a trip from 2 to 0 through 1, use `"from":2,"via":1,"to":0`. The object pauses there from 4.2 to 4.8 seconds. Incompatible with a blocked route. |
| `before`, `after` | Arrays of zero to five tiles on the platform. Labels must be unique within each array and at most eight characters long. Each label determines the tile color. |
| `layout` | Optional. The default `row` runs left to right in the opening view. A `stack` runs bottom to top. |
| `blocked` | Optional. Set to `true` to interrupt the trip and return the object. Preserve the initial state if the operation has no effect. |
| `choice`, `variant` | Name the base choice in `choice`. In `variant`, give the alternate `choice` and override only the fields that change. The merge is shallow. Use `"via":null` to remove an inherited stop. |

The object leaves at 1.6 seconds and arrives at 7.3 seconds. For a successful departure from the platform, include the token in `before` and remove it from `after`. Reverse this for an arrival. For a message between stations, the arrays can show a record of the action. Use matching endpoints for a local operation.

Each step has its own state. A learner's choice affects only that step. Carry the base state forward or explain why the next step resets it.

## Examples of visual reasoning

- **Office** — An editor reviews version V2, but the printer still has V1. Compare stopping the outdated job with sending the corrected file. Show the reviewed and printed versions side by side. Sending a document alone does not establish approval.
- **Circuit board** — A client requests X. Compare a local hit with a fetch from the source. Change the reply path, cached state and dialogue. Use separate paths when both messages need to be visible. Explain what the compressed timing leaves out.
- **Geometry** — Show a shape and the dimension that changes. Have the team predict and check the area as the base or height varies. The shape itself should demonstrate the relationship.

## Extending the scene

In the project copy, `world.js` builds the Three.js scene. Add equipment in `room` or `circuit` and gestures in `person` or `bot`. Use `draw(s, u)` to reconstruct a step at normalized time 0 to 1. The floor lies in the XZ plane with Y pointing up. Keep the orthographic view, scale and contrast consistent. For walking, route around furniture and coordinate the hips, knees and arms with foot contact.

Create objects once. Derive position, visibility and values from the step and time to keep rewinding deterministic. Share calculations between the scene, panel and quiz through a pure function. When adding stations, update the camera, platform index, labels, reading mode and validator.

In `main.js`, `go` selects a step and `frame` advances the clock. When adding controls, update reading mode and `preview.mjs` as well. Keep touch and keyboard controls usable across the layouts in `style.css`. The build script `build.mjs` assembles the final HTML. Use local textures and data so the lesson works offline.
