# Practicalities

Read when extracting frames, timing renders, or when the effect is stored in saved work.

- Decode video and extract frames on a machine that can afford it, not the interactive one; extraction can exhaust
  memory. Check any pre-selected key frames first.
- Measure an interactive-speed render on the slowest device you support (drags must feel instant) and the full render
  ([measure-performance](../../measure-performance/SKILL.md)); work at lower resolution where the look allows.
- If the effect is stored in saved work (documents, stored settings), a changed look is a new version of the effect:
  decide how old saved work is handled ([plan-architecture](../../plan-architecture/references/compatibility-policy.md)).
- When the work is split, agree who reads interactions, who matches pixels and which effects each takes.
