---
license: MIT-0
name: iron-bird-bridge-incident
description: Reconstruct uncertain bridge incident order using a standalone worksheet.
---

# Reconstruct uncertain bridge incident order

Witness accounts contradict one another. Work on paper or in conversation without plugins.
Copy the JSON below, replacing the synthetic inputs and source references.
Keep unknowns explicit. Return the revised record and next decision;
this worksheet grants no execution or approval authority.

## Reconstruct only the supported order

1. Preserve each source, its original clock and uncertainty. Convert to
   closed time windows relative to the same trigger, including clock offset
   bounds. Leave records without a clock mapping unordered.
2. Place X before Y only when the latest possible X precedes the earliest
   possible Y. Touching windows do not establish strict order.
3. Keep witness sequences alongside the windows, not as extra clock data.
   Preserve incompatible accounts. Distinguish a proposed cause from an
   observation; even a proven sequence would not establish causation.
4. Request the smallest additional synchronized record that could resolve
   the disputed pair. Publish a revised timeline only with its provenance.

## Synthetic example

```json
{
  "schemaVersion": 1,
  "id": "bridge-incident-01",
  "projectId": "synthetic-stick-bridge",
  "revision": 1,
  "synthetic": true,
  "source": "B@2 rig trigger T0; windows in ms after T0 including clock error",
  "observations": [
    [
      "load",
      "rig",
      0,
      1
    ],
    [
      "sound",
      "mic",
      40,
      60
    ],
    [
      "motion",
      "camera",
      50,
      70
    ]
  ],
  "before": [
    [
      "load",
      "sound"
    ],
    [
      "load",
      "motion"
    ]
  ],
  "accounts": [
    [
      "witness A",
      "sound",
      "motion"
    ],
    [
      "witness B",
      "motion",
      "sound"
    ]
  ],
  "unresolved": [
    "sound",
    "motion"
  ],
  "inference": "Bond failure caused motion (hypothesis only; fixture slip remains possible)",
  "next": "Reviewer: request synchronized audio/video and inspect fixture fiducials."
}
```
