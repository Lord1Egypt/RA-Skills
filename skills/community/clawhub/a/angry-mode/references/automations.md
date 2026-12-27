# Automation authoring and review

Use the host's native feature first. Run mechanical work directly in code. Prefer an existing event over polling when the event exists and covers recovery too. Otherwise use a cheap, read-only condition before waking a model. Keep timed judgment when the obligation itself is due.

First check that the source is authorized, reachable and complete and the checkpoint is valid. If that check fails, report the failure and keep the checkpoint.

With a valid observation, resume unfinished work even when inputs are unchanged. A pending batch makes the run eligible. Check new input, retries, missed events and deadlines independently. If two obligations are due, handle both. Keep the prior checkpoint until work and required delivery succeed. Make retries safe after an interrupted write.

Trace commands, plugins and background reviews to any model they invoke. Route only the judgment that remains. Check the actual outcome against the intended result. Prove idle uses no model, new work runs, failure stays retryable and restart preserves the result. A quiet reply or a green scheduler entry alone proves neither idle nor completion.
