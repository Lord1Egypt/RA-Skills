---
license: MIT-0
name: iron-bird-calibration
description: Check whether calibration evidence covers a particular reading and identify what still needs verification.
---

# The sticker is current. Is this reading covered?

Use on paper or in conversation without plugins. Start with the intended
measurement, not the certificate. Ask what decision the reading informs
and how much uncertainty the method allocates to calibration alone.

## One row per reading

Copy this row. Keep the original evidence alongside it.

- Project, revision, specimen, reading ID, observer, date and source:
- Instrument serial, function, selected range, conditions, value and units:
- Maximum calibration contribution, units and coverage factor k:
- Certificate ID, revision, serial, function, range and conditions:
- Calibration date, applicable interval policy, end date, corrections:
- Applicable uncertainty U, units, k and source page:
- Checks, missing evidence, disposition, next decision and owner:

1. Match the exact serial and setup. A model number is not a serial.
   Check conditions and corrections. Do not infer continuous coverage
   between isolated calibration points.
2. Compare the reading date with the documented validity policy, not
   today's date. Do not invent an expiration date from a sticker.
3. Compare the reading to the documented scope in common units. Check
   uncertainty against the allocated limit on the same basis. If factors
   or units differ, get a justified conversion before comparing.
4. Record every mismatch and unknown. A demonstrated mismatch means
   **not covered**; absent evidence without a mismatch means **unknown**.
   In either case hold reliance and request the missing record or a
   suitable alternative. Only complete matches are **covered**. Then
   evaluate the full uncertainty budget and decision rule separately.

## Synthetic bench exercise

Can a reviewer use the calibration contribution for a supply check?
On 2026-12-17 meter M7 uses its 20 V DC setting at 20 °C. Certificate
C1 rev A explicitly covers 0 through 10 V continuously on this setting
at that temperature, with no correction required. The lab policy includes
both dates below. Both uncertainties are expanded at k = 2. All rows use
the same setup. Predict the outcome before reading the last field.

```json
{
  "schemaVersion": 1, "projectId": "bench", "id": "supply", "revision": 1,
  "serial": "M7", "date": "2026-12-17", "limitV": 0.005,
  "certificate": {"id":"C1","serial":"M7","from":"2026-06-01","through":"2027-05-31","lowV":0,"highV":10,"expandedUncertaintyV":0.003},
  "rows": [
    {"readingV":5,"source":"C1","expected":"covered"},
    {"readingV":12,"source":"C1","expected":"not covered"},
    {"readingV":5,"source":null,"expected":"unknown"}
  ]
}
```

At 5 V, 0.003 V is within the 0.005 V allocation. At 12 V the display
can show the reading, but C1 cannot support it. Ask the bench owner for
coverage at 12 V. For the last row, retrieve the missing record rather
than borrowing C1 from another observation. None of these results certifies
the instrument, verifies a physical reading or accepts the supply.
