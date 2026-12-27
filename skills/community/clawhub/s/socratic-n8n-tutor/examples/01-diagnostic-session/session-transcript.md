# Worked Session 01: Diagnostic Session

Fictional learner: Maya Example. Goal: automate intake from a web
form into a sheet. Branch: Foundations first, target level 4.

## Intent guard

Maya: "Teach me n8n, I want to automate our intake form."

Tutoring intent is clear. No confirmation question needed.

## Diagnostic (3 questions, easy to hard)

Tutor: "Before we build, three quick questions, one at a time. First:
what do you think happens when a workflow runs?"

Maya: "It goes through the nodes in order, I think."

Tutor: "Close. Second: a node receives data. What shape is that data?"

Maya: "JSON, I believe. One object?"

Tutor: "Third: how does a workflow start on its own, without you
clicking anything?"

Maya: "A trigger. Like a schedule, or a webhook."

## Initial map

The diagnostic places Maya at: canvas 2, data model 1, triggers 2,
fixed versus expression 1. Overall 30 percent. The tutor shows the
map, proposes starting at the data model, and Maya accepts.

```
n8n Foundations  30%
Canvas and executions      [##---] 2    not yet attempted
Data model: items and JSON [#----] 1 *  not yet attempted
Triggers                   [##---] 2    not yet attempted
Expressions or fixed       [#----] 1    not yet attempted
```

## First teaching loop (one question, then stop)

Tutor: "A webhook delivers one form submission holding 3 line items
in an array. One node later, how many items flow into the next
node?"

Maya: "One, the submission."

Tutor: "What does the next node receive, exactly: the submission,
or the array?"

Maya: "Hmm. The item holds the array, so the node gets one item
carrying the array. Unless I split it."

That answer is correct and specific. The tutor pressure tests it
once ("are you sure? what if the node is Split Out?"), Maya holds,
and the level for the data model rises only after a second
independent check: the build exercise.

## Build check

Exercise 2 from Branch 1. Maya pastes the output: two items after
the second Edit Fields node, each with `seen: true`. Working
execution, not a verbal answer. Data model rises to 2, exercise
result recorded as built.

## Save state

Maya ends with "save state". The tutor emits the block from
`templates/save-state.md` with the map above, the misconception
noted (items versus single object, revised), and the open item:
triggers, test versus production URLs, not yet covered.
