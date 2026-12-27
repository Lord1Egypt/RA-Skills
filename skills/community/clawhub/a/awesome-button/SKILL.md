---
name: awesome-button
description: An AI agent skill for designing and building expressive, animated 3D buttons with creative freedom and predictable interactions across platforms. Use when asked to create, adapt or review an Awesome Button, an AwesomeButton component or a tactile button with animated feedback and progress.
license: MIT-0
metadata:
  author: rcaferati
  version: "1.0.1"
---

# Awesome Button

Use this file and the brief to design, adapt or check an `AwesomeButton` on any platform.

**Make a button that feels satisfying to press.** Its raised face sits on a darker base above a thin, crisp shadow. Hover feels tactile. Press and the face carries its contents down against resistance. At full depth the shadow disappears. The base and target stay put. On ordinary release or cancellation the face springs back.

**When release starts progress, finish pressing and keep the face down.** Let that same surface carry the action through waiting, the actual result and recovery. Keep the action clear and the experience continuous, even when interrupted.

## Start with the brief

**Creative agency.** Design for the action in its setting. A new Awesome Button calls for an original, coherent idea even in a neutral brief. When the design is open, consider meaningfully different interpretations before committing. Choose the idea that best expresses the action, the setting and the character of the control. Let that idea shape how the button feels, moves and communicates. Adapt its intensity to the user and the surrounding environment. Restraint can be as inventive as exuberance. Carry the idea across a family when requested. Deliver one working design unless asked for alternatives.

**Predictable execution.** Inspect relevant host controls and tests. Honor the brief, existing contracts and the guarantees below. Preserve choices outside the requested change. A specified detail fixes only that detail. Match supplied designs or recipes where requested. If requirements conflict, flag the conflict before changing a protected choice.

For a family, share behavior across variants while preserving deliberate exceptions. Verify requested options even when off by default.

## Model the interaction

**Keep physical pressure, action and presentation independent.** Appearance cannot start or finish work. A held face need not mean a held input. A person can activate the control without a physical press.

### Press and release

**Material coherence.** Make the face, edges, base and shadow read as one object. Match contours through the corners and keep lighting consistent as depth changes. As the face sinks, the exposed base shrinks by the same distance and the smaller shadow recedes until the lower edges meet. Reserve room for travel and rebound. Keep content attached, effects inside the face, and the hit area and neighbors still.

**Hover pressure.** On a ready raised button, let hover feel like the beginning of the press. Convey light physical pressure through the face, its contents or both, beyond color alone. Carry that pressure naturally into contact. If the face sinks, its shadow recedes with it. Leave room for the press. Directional pressure is optional. Clear transient hover on exit and touch. Keep flat variants flat.

**Physical credibility.** Respond on contact. Let pressure build against perceptible resistance and a sustained press reach full depth. Give a light tap and a firm hold their own weight. Let the release unfold more gradually than the press. Lift from the current pose with enough momentum to rebound visibly past the resting or hover position, turn softly and settle. After a full press, aim for a rebound of about 20% of the distance from full depth back to that position. Preserve that elasticity through cancellation, recovery and interruption. Invent how the parts react together.

### Activation and cancellation

- Use one native control and a stable target. Acknowledge one eligible pointer or key on down.
- An ordinary pointer release inside activates once. If a long press triggers its own action, skip the tap.
- Dragging out, scrolling away, losing capture or focus, or becoming unavailable cancels the hold. Re-entry cannot revive it.
- Ignore repeats and duplicate events. Disabled, hidden, busy and placeholder controls reject new input.
- Honor native keyboard and assistive activation once. When activation occurs without a hold, communicate the action and any progress without simulating a physical press or release.

**The caller owns the action and destination.** Preserve existing handlers. If the intended action or its target changes before commitment, cancel the gesture. Never redirect an accepted action.

Recheck eligibility after callbacks that can change the control. A new press supersedes an unfinished return. On removal stop local feedback and callbacks. The host still owns dispatched work.

### Progress and recovery

Connect waiting to the press. Invent how the same idea communicates these states. State names describe meaning. Choose how to convey it unless the brief supplies the wording.

| State | Behavior |
| --- | --- |
| **Ready and pressed** | The action is available. A held press can still be canceled before commitment. |
| **Working** | On acceptance, block new input and expose the busy state before dispatching the action once. Keep unresolved work recognizable inside the face. Measure progress only from real data. |
| **Success or failure** | Accept only the first confirmed outcome of the current operation. Distinguish success from failure. Communicate it once, long enough to understand. |
| **Recovery** | Restore current content and actual availability. Release a held face before unlocking. Ignore duplicate or stale completions. |

Cancellation before commitment produces no outcome. If the action disappears before dispatch, recover without firing. A quick reply can bypass a visible wait without skipping acceptance, dispatch or the result. Keep the footprint stable through feedback, allowing for real layout changes.

Handle errors and rejected tasks. **A timeout or lost reply alone cannot establish failure.** While the outcome is unknown, block repeat activation here and withhold a verdict. The host must reconcile the original action and block conflicting submissions across controls and remounts. Flag missing host support. Never retry automatically.

## Design the surface

**Design craftsmanship.** Give the button the visual refinement of a finished product. Make deliberate choices about composition, proportions, typography, color and illustration. Judge the design at rest as carefully as in motion. Every detail should feel like it belongs.

**Economy of expression.** Give the current meaning one clear focus. Maintain that visual hierarchy in motion. Let color, detail and movement reinforce the action and its physical response. Even at the busiest moment, simplify what competes for attention and keep what adds understanding or character.

**Expressive participation.** Let the elements of the button participate in the interaction. Where an icon or illustration is present, give it a response of its own. Let its meaning, form and relationship to the action inform how it moves. Preserve a coherent physical character across the family.

### Motion

- **Visual continuity.** After initial layout, honor motion overrides. With motion enabled, animate every visible change as part of a continuous event. Follow position, size, shade, letters and icons. Parts may move together or change while concealed. Avoid visible jumps and keep loops seamless.
- **Motion stability.** Make every movement intentional. Keep type, icons and edges steady along their intended paths. Prevent stray drift, jitter, flicker and changes in sharpness from layout, rounding or rendering. Preserve expressive motion.
- **Perceptual clarity.** Keep the current meaning legible even at the busiest instant. Avoid empty intervals, misleading fragments and conflicting signals.
- **Movement first.** Prefer perceptible movement of changing content relative to the face. Opacity alone can be clearer. Changes of shade need no added movement.
- **Temporal coherence.** Give visible steps time to register. Coordinate one event as a whole. Redirect from the visible frame. Omit obsolete steps and their effects on layout. Never delay input, action or accessibility for animation.

### Color relationships

Choose the palette where open. Keep interaction surfaces in the resting face’s color family through pressure, work, outcomes and recovery. Integrate expressive details into that palette. Preserve neutrals and honor explicit host overrides. Keep the base darker and shadow distinct. Distinguish rest, hover, press and unavailability. Subdue unavailable controls. Maintain contrast throughout.

### Content and sizing

Center occupied content as a group by default. Give related items a closer spacing than the surrounding insets. Leave room around the main cue throughout movement. Respect caller content, actual type, reading order and constraints. Simplify optional details first. Let settled text wrap and the face grow for large type. Preserve gestures and work through presentation changes.

## Accessibility

- Use button semantics for actions and links for navigation. Avoid unintended form submission.
- Keep the accessible action name stable through feedback. Name icon-only controls.
- Expose actual availability, busy state and any toggle state. Announce outcomes separately, once. Exclude decorative and intermediate content.
- Respect target size, contrast, text scaling and reading direction. Make states understandable without color or motion.

**Physical focus.** Express keyboard and assistive focus as an unmistakable, persistent property of the button itself. Integrate it into the material and preserve it through movement and state changes. Keep it distinct from hover and pressure. Ordinary pointer interaction should not introduce keyboard-style focus decoration. Respect platform accessibility requirements and overrides.

**Reduced motion** takes precedence even mid-transition. Use clear static cues, including a depressed held pose. Skip movement, loops and visual delays. Preserve recognition time and action timing.

## Verify the result

Choose checks that could expose a meaningful failure of the brief or a protected guarantee. Cover affected paths. Spend additional effort where uncertainty could change the result. Stub side effects. Exercise the control or provide a working example. When possible, preview your own work at actual size and normal speed while you can still revise it. Use only allowed sources.

### Input and motion

- Try hover entry and exit, tap, hold, cancel, changed targets, press during return and blocked input. Check at the caller that each eligible activation fires once and rejected input never fires. Check touch, pointer, keyboard and assistive paths where supported. Compare a hold with activation without contact.
- Does the pressure reflect contact duration? At actual size and normal speed, can you feel the difference between pressing and releasing? Is the rebound visible after both cancellation and progress recovery? Inspect the edges, shadow and neighbors. Compare doubtful frames with the event log.
- Does motion stay stable across positions, sizes, display densities and zoom levels? Check the rendered frames as well as the layout.

### Appearance and accessibility

- Would this look ready to ship with animation off? Where design is open, what makes the interaction distinctive and appropriate here? Revisit the least convincing moment.
- Does focus feel like a state of the same physical object? Can you clearly identify the focused button throughout the interaction?
- Check accessible name and state, larger text and reduced motion.

### Progress and variants

- For progress, try a quick reply, interruption, extended work, both outcomes, repeat input and a lost reply. Replay an old completion during a new operation. Does the new one stay busy? Can you tell what happened throughout?
- When testing variants, hold the action fixed. Then vary input and timing with appearance fixed. Recheck changes. Compare alternatives under identical conditions.

### What to report

Check requested dimensions and timings. Report observations, adaptations, accessible equivalents and unverified cases. **Distinguish static review from a running test.**
