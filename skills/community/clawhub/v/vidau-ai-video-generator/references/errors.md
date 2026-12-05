# Vidau API Errors

Relay `error.message` first. Use the Say sentence only when the case matches. Reply in English unless the user’s own message is in Chinese. Say that sentence in the reply language. Say what happened in plain words. The Quiet column is for you. Do not read it aloud, and do not paste script instructions such as “Run query_models.py” to the user.

| Case | Say this | Quiet |
|------|----------|-------|
| HTTP 402 | Insufficient credits. Please top up in the Vidau console and try again. | The create was refused. Do not create another task in this turn. |
| HTTP 401 | Relay `error.message`. Name the address that was called. The key may belong to another address, so `VIDAU_API_BASE` has to match that key. | Do not say the key is invalid unless `error.message` says so. |
| HTTP 429 | Too many requests. Please try again later. | Do not create another task in this turn. |
| HTTP 503 `credit_balance_unavailable` | The balance could not be read right now. This does not mean the balance is zero. | Continue to the price. This is not a zero balance. |
| `VIDAU_API_KEY` not set | Create an API key at the one key page for this reply, then set `VIDAU_API_KEY` in the environment that runs these scripts. On OpenClaw, configure skills.entries "vidau-video-generator" instead. | Send one key page. Do not start a video. |
| Succeeded but no video URL | The task finished without a video link. Include `task_uuid`. | Do not say the task could not be found. Do not schedule another check. |
| Timeout (exit code 2) | Still the same status. Include `task_uuid`. When `since_submit=` is present, say how long since submission. Otherwise include the elapsed time. Ask if they want to keep waiting. | Do not create another task. |
| Status changed (exit code 3) | Say the new status once. Include `task_uuid` and ask if they want to keep waiting. | Do not create another task. |
| `outcome=recovered` | The submit response was lost. This task id is the only recent match. | Continue the hand-off with that id. Do not create another task. |
| `outcome=unknown` | Submission could not be confirmed, and no single recent task matched. Retrying could spend credits again. | Do not create another task, and do not pick an id yourself. |
| `outcome=rejected` | Relay `error.message`. | The create was refused. Do not submit again in this turn. |
| `outcome=retry_exhausted` | This check could not be completed. Include `task_uuid` and ask only whether to check this task again. | Do not create another task. |
| `outcome=no_video` | The task finished without a video link. Include `task_uuid`. | Do not say the task could not be found. Do not schedule another check. Do not create another task. |
| HTTP 404 right after a create that returned `id` | Say it is submitted and this check did not find it yet. | Schedule the check anyway. Do not remove a check because stderr contains `DELETE_SCHEDULED_TASK`. Do not create another task. |
| HTTP 404 on a later check | Say nothing new from this check. | Do not remove an existing scheduled check. Do not create a new one. The scheduled check says the task is missing only after another 404 or at its deadline. |
| `Task ended with status` | The video did not finish. Include `task_uuid` and ask whether to check this task again or start a new one. | Do not start a new one until they choose that. |
| `outcome=check_failed` | The status could not be read. Include the task id. During a wait, ask only whether to check this task again. After a create on Claude Code, Codex, Cursor, or any other host, say they can ask you to check this task id. | On OpenClaw, after a create that returned `id`, schedule the check anyway. Do not create another task. |
| DNS failure, connection error, or timed out on a read | The read failed. Try that check again later. | Do not create another task. |
| Value not in `options` | List the allowed values and ask which one. | Do not change the user’s text and submit it. |
| Model does not accept the image | Say what that model cannot take. Ask for another model, or to drop that image. | Do not create with that image. |
| Cache missing or expired | Say you are refreshing the model list. | Refresh it and retry that create once. Do not paste the script line. |
| Other 4xx/5xx | Relay `error.message`. If there is no message, say the request failed and to try again later. | Do not paste script names. |

A credit balance of `"0"` is a successful balance response. It is not the same as HTTP 503, and it does not by itself stop video creation. Creation returns HTTP 402 when the reserved amount is not available.

Old business codes such as `CreditInsufficient` are not the response shape of this API.
