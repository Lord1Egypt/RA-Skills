# Troubleshooting

Never echo a provider key while debugging. Every failure prints one sentence that says what to do; this covers what the sentence leaves out.

## Connecting

Before sharing any link, including a replacement, say "Disconnecting me later leaves existing listings live."

| What you see | What to do |
|---|---|
| Waiting for approval (exit code 3) | Approval is still pending. Repeat the warning and show the same link, then run the same command. |
| The code on the page does not match | Don't approve it. Run `disconnect`, then `connect --no-browser`. |
| The approval expired | Run `connect --no-browser` for a new link. |
| The user sees "already used" and did not press Connect | Someone else approved it, and sales would be paid to them. Run `disconnect`, then `connect --no-browser`. Send the new link privately. |
| The account or wallet in the plan is not the user's | Don't approve the plan. Run `disconnect`, then `connect --no-browser`. |
| This agent was disconnected | The owner ended it, or 30 days passed. Ask before running `connect --no-browser` again. |
| 12 connected agents | The user removes one at https://tokensto.cash/agent. |
| Could not reach tokensto.cash | Usually a sandbox without network access. Ask for access for this command. |
| That signature does not match | Sign the message in `~/.config/tokenstocash/wallet-message.txt` exactly, with no line break added at the end. |

## Checking keys

| What you see | What to do |
|---|---|
| The provider rejected the key | It is inactive, cut short or from another account. The user makes a new one. Don't guess. |
| No credit, or a spend limit | The user adds credit or raises the limit with the provider. Then run `plan` again. |
| Could not tell which provider issued it | Ask the user, then add `--provider`. Never try a key at several providers to find out. |
| Buyers aren't paying enough for its models | Tell the user. They can lower `--minimum` or name other `--models`, but it may not sell. |
| It took too long | Run `plan` once more. If it repeats, stop and say so. |

## Listing

| What you see | What to do |
|---|---|
| Some models listed, some not | Keep what worked. Report each reason. Run `approve` again only for a temporary one. |
| Too many changes are waiting | Wait five minutes, then run `approve` again. It sends only what is missing. |
| A plan is out of date | Run `plan` again and show the user the new one. Don't approve a plan they haven't seen. |

## Status

| State | Meaning |
|---|---|
| on sale | Buyers can use it. No sales yet is normal. |
| starting | It has just been listed or moved. Check again in a few minutes. |
| paused | The user, you, or the saved selling hours paused it. |
| key trouble | The provider is refusing the key. The reason is beside it. It is checked again automatically. |
| stopped | It was taken down. List it again with a working key. |
| needs its key | The user pastes the key again at https://tokensto.cash/sell. |

Support: gm@galleonlabs.io. Do not invent providers, models, addresses or options.
