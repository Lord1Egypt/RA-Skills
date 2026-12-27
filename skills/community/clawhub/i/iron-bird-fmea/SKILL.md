---
license: MIT-0
name: iron-bird-fmea
description: Conduct failure mode and effects analysis (FMEA) for a design or process and turn proposed controls into open verification checks.
---

# What could fail, and how would we know?

Use this file alone in conversation or on paper, without plugins, Git or
a course account. Ask for the item, intended function, operating conditions,
revision, as-built configuration, requirements and available observations.
Record unknowns rather than filling them from the example.

## Build one worksheet row per failure mode

1. Name the lost function. Describe how it fails separately from why it
   might fail. Trace the local effect to the system and anyone exposed.
2. List competing causes. For each, ask which record or observation would
   weaken it. Keep disagreements visible. A consequence is not a diagnosis.
3. Separate existing prevention and detection from proposals. Prioritize
   severe effects with weak detection even when frequency is unknown.
   Explain severity, likelihood and detectability; do not invent a score.
4. Assign each proposed control an owner and a linked check. Agree on a
   failure criterion, scope and required evidence before seeing results.
   Record implementation and effectiveness separately. Neither a proposal
   nor a completed checklist demonstrates effectiveness.
5. Copy the row below with fresh IDs and provenance. Decide what evidence
   to request next. Keep residual risk unresolved until reviewed against
   that evidence. This analysis grants no test or release authority.

## Worked row: synthetic stick bridge (CR-003)

Suppose a joint opens early. Did poor bonding initiate the failure, or
did a twisting load peel an otherwise sound joint? The opening alone
cannot tell us. The following is a planning record, not a physical result.

```json
{
  "schemaVersion": 1,
  "projectId": "stick-bridge",
  "id": "F1",
  "revision": 1,
  "author": "synthetic analyst",
  "source": "CR-003 hypothetical joint review",
  "recordedAt": "2026-12-16T12:00:00Z",
  "scope": {
    "design": "truss-1", "specimen": "A", "joint": "J3",
    "asBuilt": "adhesive X; cure history unknown",
    "function": "transfer load between chord and diagonal under a 20 kg mass"
  },
  "mode": "joint separation",
  "localEffect": "J3 stops transferring force to the diagonal",
  "systemEffect": "span may collapse and drop the mass onto a bystander",
  "causes": [
    {
      "hypothesis": "incomplete adhesive cure",
      "challenge": "A traceable time and temperature record meeting the adhesive specification would weaken this explanation."
    },
    {
      "hypothesis": "off-centre loading twists the truss",
      "challenge": "A placement record and synchronized views showing no twist before opening would weaken this explanation."
    }
  ],
  "existingControls": "Visual alignment check in the scenario; cannot establish internal bond strength. No documented cure control.",
  "risk": {
    "priority": "high: potential injury and a hidden weak bond",
    "occurrence": "unknown: no comparable run history",
    "detection": "poor: an aligned joint can still be undercured",
    "residual": "unresolved"
  },
  "control": {
    "id": "C1", "modeId": "F1", "checkId": "V1",
    "action": "Require a documented cure hold against the adhesive specification before use. This does not address twisting.",
    "owner": "build lead", "status": "proposed"
  },
  "check": {
    "id": "V1", "controlId": "C1", "specimen": "A",
    "owner": "independent verifier", "status": "open", "evidence": [],
    "criterion": "Confirm cure compliance and no J3 separation throughout the agreed 20 kg hold. Any observed opening contradicts the joint claim.",
    "next": "Agree span, supports, placement, duration, opening threshold and uncertainty rule. Request the as-built cure log and a supervised time-linked load and joint record for A."
  }
}
```

**Desk check.** A signed cure log alone leaves V1 open. A single photo
cannot establish duration. If J3 opens during the agreed hold despite a
compliant log, record the failed joint criterion and revisit both causes.
Even a complete favorable observation concerns that specimen and those
conditions only; it cannot establish causation or certify the design.
Physical work requires separate authorization, qualified human supervision
and agreed stop conditions. Never automate a physical observation.

**Change check.** For specimen B with a different adhesive, retain A's
history. Mark reliance on A stale for B. Issue a new row and reopen the
linked obligation with fresh IDs, the new scope and no inherited evidence.
Request B's own cure and observation records. B is neither passed nor
proven defective. Revisit affected mass and cost claims, not unrelated
calibration evidence that remains valid.

## Optional handoff

Keep the JSON as a worksheet or share a copy with its IDs and provenance.
For example, reference F1 in a Review Board challenge about twist, record
the decision and dissent in Black Box, or map C1 and V1 to a Proof
verification contract. Preserve links back to this revision and record
new evidence separately. These are manual mappings, not automatic imports,
an enforced independent review or a change to V1's status.
