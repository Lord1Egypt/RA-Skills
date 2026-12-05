# Retest loop

Guide: `https://docs.wellnizz.com/use-cases/retest-loop`.

1. `POST /users/{id}/goals` to set a target (metric, target value, direction, due date).
2. Upload each retest over time with [Connect data](flow_connect.md) and run `POST /analyses`. Every analysis is stored and timestamped, which is what makes trends work.
3. `POST /users/{id}/trends` for direction and magnitude per marker across uploads.
4. `GET /users/{id}/retest-reminders` for `due`, `upcoming`, `ok`, or `never_tested` status per modality with a plain-language reason.

Read [Safety](shared_safety.md) before you deliver goals or trend language. Pair a new panel with [Action plan](flow_action_plan.md) when the user wants to know what to do next.
