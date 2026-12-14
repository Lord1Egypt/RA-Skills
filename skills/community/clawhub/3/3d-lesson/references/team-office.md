# Scheduled Pix · Team office

Build the full eight-person office with the shared template dependencies. Use a fresh directory outside the skill.

```sh
node "{baseDir}/scripts/create.mjs" ./scheduled-pix --team-office
cd scheduled-pix
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run build
npm run preview
```

Open `dist/index.html`. The opening view fits the entire office, including the meeting table, development desks, lounge and server area. Use **Overview** to restore this view. Select a person or a desk to inspect it. Use **Follow the action** to switch to directed camera shots. Reduced-motion mode starts paused.

## Scene sequence

The [script](../assets/team-office/story.json) follows a fictional request for a banking app. It adapts the ten opening scenes of the MR-MPS-SW 2023 simulator. The client’s business rule applies to this example only.

| Scenes | What to watch |
| --- | --- |
| 1–2 | Fernanda sends Ana the complete request. The envelope crosses the office. |
| 3–5 | Ana implements cancellation but omits the condition from Pedro’s brief. The monitors show conflicting behavior. |
| 6 | Lucas reproduces the missing button on the phone and records defect 14. |
| 7 | Mariana, Ana, Pedro and Lucas stand up and walk to the meeting room. Allow 15 seconds for the last person to arrive. |
| 8–9 | The team compares the original request and the brief. Mariana assigns work and changes the delivery date. |
| 10 | Lucas asks when the button belongs on screen. A correct quiz answer reveals the proposed interface. A retest remains pending. |

## Adapt the example

- In `story.json`, keep the ten scene positions aligned with the event and movement code. Each entry sets the speaker, timing, speech, notes and camera framing. Coordinates use the XZ floor plane.
- In `learning/story.ts` and `interface/roles.ts`, keep character IDs consistent with the clothing, gestures and route definitions. For different names, update every reference, including the validator.
- Coordinate signs and phone screens in `simulation/events.ts` with monitor textures in `world/props.ts`. Change the office geometry and inspection text in `world/office.ts`. Check walking routes in `simulation/movement.ts` whenever desks or chairs move.
- Keep guided camera shots in `core/stage.ts` synchronized with events. The overview should remain available throughout. Check the labels against the speech card and scene objects at desktop and mobile widths.
- Update the case introduction in `index.html`, notes and quiz in `main.js`, and checks in `validate.mjs` and `preview.mjs`. Test the corrected and incorrect answers, seeking, replay, inspection and reading mode. For a different lesson structure, update the scene-indexed logic before changing the number of scenes.
