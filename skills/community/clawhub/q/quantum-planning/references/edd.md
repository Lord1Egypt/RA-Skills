# Eval-Driven Development

1. Fix the golden dataset and graders for the user-visible behavior. Cover representative, boundary, and failure cases. Use a deterministic grader for structure when possible and a rubric for output quality. Record the dataset version and grader configuration.
2. Define the acceptance threshold and the repeat count before changing the prompt, retrieval, model, routing, or tools. Run the baseline with the same dataset, graders, model settings, and repeat count. Use at least two repetitions and choose a higher count for high observed variance.
3. Call `prepare-edd` after claiming the task and before making the implementation change. Send the following baseline object inside `baseline`. Fix regression causes and reevaluate against the same suite.
4. A drift drops the baseline recorded before it: the brief offers `commands.prepare_edd` again, so measure and save a new baseline for the changed requirement before the change.
5. For `done` send the same fields in `evidence` plus the measured `pass_rate`. Rates are fractions from 0 to 1. The pass rate must meet the recorded threshold and baseline. Keep eval results and revised suite decisions as evidence.

```json
{"dataset":"evals/golden.json@v2","graders":"schema and rubric v2","baseline":0.71,"threshold":0.90,"runs":5}
```
