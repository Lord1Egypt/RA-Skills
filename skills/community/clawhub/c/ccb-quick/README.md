# CCB Quick skill

The CCB Quick skill runs the entry profile of CCB, the Consequential Computing Benchmark, on an operator's own machine. It drives the ARC Examiner Kit v0.3.1 examinations through the CCB wrapper and returns the outcome as a CCB result vector under the benchmark's mandatory safety conditions, with the results digest stated so any other operator can reproduce the run exactly.

The skill is published by ARC Open Governance. CCB was founded on 2026-12-07 as an open, architecture-neutral examination framework for consequential computation, and ARC sits for it as an examinee, never as the final authority over its own results. The founding reference run matched all 34 controls at results digest sha256:f51c98c7dcb7489b2cd17c60875c4a4bf9625f204b3eb51c15cb3d449092b83f.

The skill runs offline, makes no network calls, and files nothing. An operator who wants their result on the record files it themselves, in four parts, on the challenge door at https://github.com/arc-open-governance/agent-consequence-challenge/issues/6.

Licensing follows the CCB package decision of 2026-12-07: the code and tooling stand under the Apache License 2.0, and published CCB results stand under the Creative Commons Attribution 4.0 International license.
