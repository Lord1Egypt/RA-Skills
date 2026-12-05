# Browser gameplay checks

Use the project's browser runner and start both trusted builds on separate local origins. Load the same level with equivalent settings, and check that its scene is ready before replaying input.

For a canvas game, pick an observable game-state value. If the scene already exposes an instrumented test interface, advance known simulation ticks there and send the actual input through the normal input layer. A narrow test-only counter or snapshot can provide evidence when the project has no stable assertion surface. Keep the debug interface unavailable in production builds unless the project already exposes it intentionally.

For example, press Space on the ground, advance eight ticks, confirm the player is still airborne, and press Space again. Assert that the second press did not add another accepted jump. Measure the result before any landing can reset the rule. Capture the canvas and the visible result only after establishing the observation.

A portable report includes the assertion, input sequence, expected and observed values, build IDs, the test command, and paths to any screenshots. State which observer failed if the outcome could not be measured. The public [Phaser example](https://github.com/AnkitPandit120/game-regression-testing) contains a working test and the report format.
