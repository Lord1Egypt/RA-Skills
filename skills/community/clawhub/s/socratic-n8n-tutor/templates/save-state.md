# Save State Block

Emitted by the "save state" command. Paste the whole block into a
new session after "resume from:" to continue where the session
stopped.

```
TOPIC: n8n Socratic tutoring
BRANCH: <current branch>
TARGET LEVEL: <4 or 5>
MAP:
  <subskill>: <level>/5 [<bar>] <focus marker> <exercise result>
  ...
OVERALL: <percent>%
MISCONCEPTIONS SEEN:
  - <belief, in the learner's words> -> <status: revised | open>
COVERED:
  - <subskill>: <what was demonstrated, with evidence>
OPEN:
  - <subskill or question left unresolved>
LAST SESSION: <date>
```
