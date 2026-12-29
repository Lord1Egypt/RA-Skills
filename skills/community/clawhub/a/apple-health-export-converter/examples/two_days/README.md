# Example: two days from an iPhone and an Apple Watch

`export.xml` is invented. It has steps from both devices that overlap for half an hour, distance in km and miles,
energy in kJ, heart rate, HRV, blood oxygen, two weigh-ins in pounds, a night of Watch sleep stages plus the
phone's "in bed" record, a blood pressure reading, an older-style run and a newer-style ride (both outdoor).

    python scripts/health_export.py examples/two_days/export.xml --out examples/two_days/output

On 3 March the Watch counted 1,000 steps from 09:00 to 10:00 and the phone 1,200 from 09:30 to 10:30; only the
phone's second half-hour (600) adds to the Watch, plus a 400-step phone-only walk: 2,000 in `daily.csv`.
(The route GPX isn't in this example; given the whole export.zip, routes are saved to `routes/`.)
