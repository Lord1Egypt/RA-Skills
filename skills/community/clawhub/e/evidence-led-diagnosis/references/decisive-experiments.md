# Decisive experiments

When two explanations compete, argument rarely settles it. Quoting the vendor's docs describes intended behaviour, and this account's behaviour may differ. Restating your reasoning adds nothing new. Conceding to keep the peace leaves a wrong belief in place. One well-chosen test usually ends the dispute in a single call.

## Build the test

1. Write each explanation as a numeric or observable prediction.
2. Make sure the predictions cannot both be true.
3. Find the cheapest query or action whose result differs between them.
4. Check the test can prove you wrong. If every outcome confirms your view, it is a demonstration.
5. Run it on live data, with the exact failing subject where there is one.
6. Report the predictions, the result and which explanation it rules out.

## Worked examples (invented)

An ad platform report. Alex thinks the platform counts each customer once across several conversion actions. The agent thinks it sums them. If it deduplicates, the campaign total is lower than the sum of the per-action totals. If it sums, they are exactly equal. One segmented query and one unsegmented query over the same dates settle it. If they come out equal, the platform sums. Then look for where Alex's instinct holds. Deduplication may exist inside a single action ("one per click") even though it doesn't apply across actions. Reporting that narrower truth teaches more than "you were wrong".

A slow page. One theory is the database query. The other is the image payload. Time the query on its own against the same data, then load the page with images blocked. If the query takes 40 ms and the page loads in one second without images, the database is cleared.

A setting that "does nothing". One theory is that the value is wrong. The other is that nothing reads it. Grep for the code that consumes the key. If no consumer exists, the setting is decoration and its value is irrelevant.

A lost form submission. One theory is that the form never sent. The other is that the receiving system dropped it. Check the receiving system's log for the request at that minute. Presence there clears the form.

A cake that sinks. One theory is old baking powder. The other is a cool oven. Bake again with fresh powder and change nothing else. If it rises, the powder was the cause. If it sinks as before, the powder is cleared and the oven gets a thermometer.

A café that's quieter this month. One theory is the roadworks outside. The other is the new opening hours. A second branch has the same new hours and no roadworks. If its takings fell by about as much, the roadworks can't be the main cause.

## The agreeing-result trap

Apply more scrutiny to a result that agrees with you or with the person you are talking to. A disagreeing result invites checking from both sides. An agreeing one ends the conversation and goes straight into the report.

A common shape is a broken query that returns no rows, and verdict logic that treats "no difference found" as support for one side. Before computing any verdict, do three things.

- assert both sides of the comparison are non-empty
- treat a difference exactly equal to one side's total as the signature of an empty side
- print the row counts next to the verdict

## When the user says you're wrong

A user who knows the domain and pushes back is often right, and when they are wrong there is still usually a real observation behind the challenge.

1. Pull a fresh copy of the exact record or reading in dispute. A cached copy is the likeliest source of the disagreement.
2. Build the test above. Tell them what result would prove each side.
3. Run it and report the raw result before your interpretation.
4. If you were wrong, give the original claim, the corrected claim and the step you skipped.
5. If you were right, find the scope where their view holds and say it.
6. Name every withdrawn point. A critique that loses items without comment reads as evasive.

## When you can't run the test

Some tests are destructive, costly or need access you don't have. Then say so, rank the explanations by evidence, and state the test that would settle it and what it needs. Don't promote the leading theory to a finding.
