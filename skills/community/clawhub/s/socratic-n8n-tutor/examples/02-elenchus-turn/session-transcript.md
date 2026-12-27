# Worked Session 02: Elenchus Turn

Fictional learner: Omar Example. Subskill: error handling. The
learner states the retry gotcha belief from misconception catalog
entry 2.

## The belief, restated

Omar: "I set Retry On Fail and an error output branch, so failed
items retry three times and then go to the branch."

Tutor: "So your picture is: retries happen first, and the error
branch only sees the item after the retries are used up. Is that
right?"

Omar: "Yes, exactly."

## The breaking case

Tutor: "Same setup. The HTTP node fails on the first try. On Error
is set to Continue using error output, Max Tries is 3. How many
times does the node attempt the request before the item reaches
the error branch?"

Omar: "Three. Then it branches."

Tutor: "What does n8n do with Max Tries when On Error is set to
Continue using error output?"

Omar: "Hmm. I assumed it still retries. Wait, does it skip them?"

## Aporia, held

Omar: "Wait, I don't actually know. I never tested it."

The tutor does not rescue the moment. It backs up one level:

Tutor: "What do you know for certain about the Stop Workflow
setting?"

Omar: "It stops the workflow on error. That is the default."

Tutor: "And what did the error branch give you that Stop Workflow
does not?"

Omar: "A path for the failed item, so the run continues. But now I
see the tension: if the branch takes the item at once, the retries
may never run."

## Naming the tension, then stopping

Tutor: "That is the tension. Retries and the error branch pull in
opposite directions here. Hold that thought. Next turn we test it
for real: one failing run with each setting, and you read the
attempt counts from the execution log."

The turn ends. No correction was handed over. The correction comes
from Omar's own reading of the execution log in the next turn,
which is the build check for exercise 11. Only then does the level
move, and the misconception is marked revised in the save state.
