---
name: voice-webhook-qa
description: Check voice webhook authentication, call handling and recovery with synthetic test events.
---

# Voice webhook QA

Install: `npx skills add Wandersport/wandersport-agent-skills --skill voice-webhook-qa`

Synthetic input: In an isolated test, two concurrent copies of fictional event `test-123` of type `call.completed` produce one business action and safe acknowledgements. Authentication and all other cases were not tested.

Expected output: Report the duplicate handling case as passed from the supplied observations, and mark authentication and the remaining cases untested without claiming provider verification.

Use an isolated test endpoint and synthetic calls, identities and payloads. Obtain consent before any real recording or call. Never include real caller data, tokens or signatures in reports.

1. Verify signatures using each provider's current documented method and the exact request URL, raw body and headers expected by its validator. For Twilio, use its request validation library with a test auth token and synthetic request; check valid, changed URL or payload, missing and invalid signatures. For Vapi, use the verification mechanism configured for that Vapi integration and test valid, missing and invalid credentials or signatures; do not assume it uses Twilio's scheme. For n8n webhooks, verify the authentication configured on the webhook or trusted gateway; do not assume a native provider signature. Reject unauthenticated requests before workflow execution. Record any unverified provider behavior as untested.
2. Deliver the same synthetic event repeatedly and concurrently. Use the provider event or call identifier and event type as the idempotency key, with an atomic claim. Pass when one business action occurs and duplicates receive a safe acknowledgement. Test distinct events for the same call as well.
3. During generated speech, simulate caller interruption. Pass when playback stops promptly, the new utterance is captured once and the response follows the interruption without replaying stale audio.
4. Exercise English and Spanish conversations, including a language switch, names and numbers. Pass when the selected language persists until changed and a human can understand the resulting response. Document recognition errors.
5. Test consent granted, refused and withdrawn. Pass when recording and processing follow the stated consent choice and refusal still offers an appropriate route to a person.
6. Simulate a transient failure, a permanent failure and an unavailable downstream service. Pass when retries are bounded, duplicates do not create extra actions, exhausted events reach a dead letter destination with a traceable synthetic ID, and a human fallback is offered or queued. Confirm alerts and recovery without exposing payloads.

Report each case, expected and observed result, provider configuration, limitations and any cases not run. Do not mark an untested case as passed.
