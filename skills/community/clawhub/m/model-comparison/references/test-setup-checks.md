# Test setup checks

Run these before trusting any result. Most broken comparisons fail here, and nothing in the output shows it.

## Pre-flight

1. Build an isolated test configuration for each route. A separate copy of the agent's settings, never the live one, kept in the test folder, with no memory, no extra skills beyond those the test allows, and no personal context files.
2. Turn off fallback in that test copy only. The live configuration keeps its fallback. Check every place a fallback can hide (the main route, helper or auxiliary routes, the provider's own automatic routing). One missed level lets a substitute answer.
3. Canary. Ask the test configuration for a model name that cannot exist. It must fail with an error. If it returns an answer, the test is reading some other configuration and every later result is suspect.
4. Live call. Ask each intended model for a trivial reply and read the usage record. The provider and model fields must name what you intended.
5. Fresh session per task. No resumed sessions, no shared scratch folders, no answers from earlier tasks in reach.
6. Same inputs. Freeze the task packets (inputs, instructions, attached files) and record a hash of each, so you can show both sides got the same thing.

Record all six results in the test log before the first real task runs.

## During the run

- Write a usage record for every task on every route and check provider and model after each one. A model can fail over part way through a long run.
- Give each route its own output folder. Never let two runners write into one tree.
- Launch long runs under the agent framework's own background-job runner or a user-level supervisor that survives the session that started them, never a system service. A backgrounded command's exit code describes the launch, not the job.
- If the provider limits usage, keep a guard that stops the test when the shared allowance runs low, so testing doesn't starve live work. The guard should fail closed after a few unreadable readings.

## Rerunning

- Confirm the original runner has stopped before rerunning anything.
- Rerun only the failed task, into a clean folder.
- Keep partial output from interrupted attempts in an archive, labelled by attempt. Never compare a half-finished route with a finished one.
- On resuming a stopped test, rebuild the matrix of task by route by stage from saved artefacts and usage records before launching anything.

## Testing a saving on the same model

For changes meant to save tokens or time without changing the model (a shorter prompt, a context-trimming setting, a different helper layout).

- Measure where the load is first. Break usage down by source and by average context size, since most cost usually sits in a few long sessions.
- If the change is deterministic (it only rewrites history or trims input), replay it offline on real stored sessions to price it with no model calls. Then test quality separately.
- For changes that affect what the agent remembers, cut real long sessions at a point, continue them with and without the change, and grade recall against what the agent actually did next. Run the unchanged version against itself to measure the noise.
- A variant passes only when it is cheaper and its quality sits inside the noise. A variant that saves more but scores worse stays rejected.
