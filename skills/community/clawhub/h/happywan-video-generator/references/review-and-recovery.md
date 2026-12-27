# Review and recovery

## Check the result before praising it

Look at the video, or a few frames of it, and listen to the audio when you can. If you cannot, say plainly that you have not seen the finished video.

- Is the subject right, and is it the same one from start to finish?
- Did the action happen, and did it complete?
- Do the duration, aspect ratio, and resolution match what the production card said?
- Does the audio fit? Are the spoken lines the ones that were asked for?
- Image, first-and-last-frame, and edit routes: was what should have been kept from the source media kept?
- Extension route: is the original video section still in the file, and is the transition smooth? Confirm what the file contains before calling it a "longer version".

Mention one or two points that genuinely matter, in plain language.

## Suggest at most one next step

| What you see | Suggestion |
|---|---|
| 480p looks good | Redo the same video at 720p or 1080p. This is a new render and will not be identical. |
| Only one thing is wrong | Make one targeted edit for that one thing |
| The ending feels rushed | Extend it, or make a longer video directly; quote both |
| The idea did not land | Rewrite the prompt and redo at the shortest, cheapest tier |
| It is good | Suggest nothing more; stop here. |

Every next step that requires a new render is new paid work and needs a new production card.

## When a task fails

1. Read the failure reason printed by the script (`fail_reason`). Do not guess, and do not invent billing outcomes.
2. Explain in plain language: what happened, the reason, and whether there is a finished video.
3. Offer the single change most likely to solve the problem:
   - **Content rejected:** rewrite or replace the rejected part. If that part is the core of the video, say plainly that HappyWan cannot do this.
   - **File rejected:** point out which limit was violated against [Media requirements](media-requirements.md).
   - **Settings rejected:** remove fields HappyWan does not accept, or bring the duration back to 2–45 seconds.
   - **Service error:** wait a few minutes and ask whether the user wants to try again.
4. Wait for the user's decision. Do not resend the failed request on your own, and do not switch to another model without asking.

## When the task cannot be found

- The query returns `task_not_exist`: check that the task ID is not mistyped, and that the key is from the same account that submitted the task (with a different key or account you cannot see another account's tasks).
- Ask the user to check in the logs/tasks pages of the tokenra.io console at https://tokenra.io/ whether the task was created; only after confirming it was not, ask whether they want to resubmit.

## When the balance is too low

When HTTP 403 has an error message or code mentioning quota/balance (`insufficient_user_quota`, `pre_consume_token_quota_failed`):

- Tell the user the request was rejected for insufficient balance and nothing was charged.
- Ask the user to top up in the tokenra.io console at https://tokenra.io/; retry with the same parameters once topped up.
- If the user chooses a shorter or lower-resolution version, that is a new request: show a new production card.
