# Words and state

Read when naming controls, writing labels or tooltips, or showing state.

- Short action names that describe the outcome; one word per thing in menus, tooltips and docs. After a rename,
  search every visible string.
- A visible label wherever an unfamiliar icon would need guessing; every icon control has an accessible name.
- A tooltip names the control or its outcome ("Save (Ctrl+S)"), never what the control fails to do. Essential
  instructions and recovery never depend on hover; tooltips open on keyboard focus too.
- State sits next to what it describes (selection, saved or unsaved, real progress), never by colour alone. A selected item shows it with its state, not an added bright box. Routine
  success is brief; an unresolved save or export failure stays visible until handled.
- Match the control to the job: on/off is a checkbox with its label, a choice between named values a segmented control,
  a button runs an action, and only the main action is filled. Group controls by what they do, not how often they are
  used; "More" and "Advanced" are a last resort.
