---
name: vesuna
description: Preview whether the next paid AI call fits a task budget, including funds reserved for in-flight calls. Use for budget checks, retries and multi-provider task planning.
license: MIT
---

# Check the next call against a task budget

Use the local calculation below. No account, credentials, network or provider calls are required. Never ask for keys, prompts or billing exports.

Ask for the task limit, settled spend, active holds and the maximum cost of the next call. Use one currency and one task. Include all providers. Count each charge once. A settled charge replaces its hold. If a value is missing, ask for it. If only an average is available, report that the maximum is unknown.

Convert decimal USD to integer millionths (one cent is 10000). Reject negative amounts, mixed currencies and precision beyond six decimal places. Use exact arithmetic.

1. Subtract settled spend and active holds from the task limit.
2. If the remaining amount covers the maximum, report **fits**. Otherwise report **blocked** and the difference between the maximum and the remaining amount.
3. Show the arithmetic, any existing deficit and the shortfall in USD. If blocked, suggest waiting for pending calls to settle or choosing a cheaper call. Recheck against fresh figures before a retry.

Example with a $0.53 limit, $0.43 settled and $0.01 held for another provider

> Preview only. $0.53 minus $0.43 minus $0.01 leaves $0.09. A $0.10 call is blocked by $0.01.

If the $0.01 hold is released without a charge, the same $0.10 retry fits under the original $0.53 limit. If it settles for $0.01, only $0.09 remains.

At a $0.54 limit the same call fits exactly. A preview does not reserve funds or authorize execution. For live enforcement, the application must reserve the maximum through Vesuna before sending a paid request.
