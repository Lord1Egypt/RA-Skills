---
name: tally-workout
description: Tell OpenClaw when you want to lift. It puts your strength workouts on the days you pick in Tally Workout.
homepage: https://tallyworkout.app/connect/mcp
---

# Tally Workout

Pick the day you want to squat. With your Tally Workout account connected, tell OpenClaw, "Look at last week's squat sets and plan a workout for next Tuesday." You'll find the workout on Tuesday in Tally Workout, where you can log each set at the gym. If your week changes, ask OpenClaw to move the workout to another day.

## Setup (once)

1. Add the server:

   ```
   openclaw mcp add tally-workout --url https://mcp.tallyworkout.app/api/mcp --transport streamable-http --auth oauth --oauth-scope workouts
   ```

2. Start the sign-in:

   ```
   openclaw mcp login tally-workout
   ```

3. Open the link it prints and sign in to your Tally Workout account. If the last page does not load, copy the `code` value from its address and run:

   ```
   openclaw mcp login tally-workout --code <code>
   ```

4. Check it: `openclaw mcp probe tally-workout`

## How to use the tools

- Call `get_training_context` first.
- Read with `get_workout_history`, `get_workout`, `get_planned_workout`, `get_exercise_progress` and `get_programs`.
- Match exercise names with `search_exercises` before planning.
- Plan on the dates the user names with `plan_workout_day` or `plan_workout_range`.
- Change a planned day with `update_planned_workout` or `move_planned_workout`. When the user will miss a day, use `skip_planned_workout`.
- Use `log_workout` only when the user asks to log a finished workout.
- Ask before `delete_planned_workout` or `delete_workout`.
- Days the user built or edited in the app are protected. Override them only when the user asks.

The user logs each set in the Tally Workout app on iPhone and Android.

Tool list: https://tallyworkout.app/connect/mcp
