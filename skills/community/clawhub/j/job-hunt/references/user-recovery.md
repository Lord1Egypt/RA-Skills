# Pause for the user, then resume discovery

A website refusal stops automated reads from that source, not the user's whole
job search. Do not silently replace a recoverable interruption with directions.
This applies to both OpenCLI and browser retrieval, before search and mid-search.

## 1. Explain the actual obstacle and ask for the matching action

Preserve the raw response and journal it before another read. State the site,
what was actually observed, and what the user can do. Use the user's language.

Notify the user immediately when human verification is detected, with the
original page link when captured and a concrete request to complete it in the
connected browser and tell you when they are done (in Chinese, “已完成，继续”). Merely announcing that the source
was stopped and continuing elsewhere is not this hand-off. Keep the request
pending until the user responds; never simulate their confirmation in a test.

Keep the exact page open in the background. Give its title so the user can find
it without switching their active window. Use the daily browser, reusing
the selected profile and its login state. Do not close it when the read fails,
the tool exits or the browser session stops. The bundled readers release such
tabs from their automatic cleanup. Never close the browser or any original user
tab. If a tool already closed the page, reopen the captured original URL for the
user's manual action without performing another automated read.

| Observed state | Hand-off |
|---|---|
| A confirmed missing login | Name the site and the daily browser window. Ask the user to click Login/登录, finish login, then reply “已登录”. See the message in [daily-browser.md](daily-browser.md). |
| A guest-group message such as `抱歉，您所在的用户组(游客)无法进行此操作` | Tell the user this site requires login. Do not call it an empty result or retry a working connection; the page's explicit guest state overrides a stale cached login flag. |
| CAPTCHA, Cloudflare challenge or slider | Ask the user to open that site in the same connected browser and complete the displayed human verification. This does not establish that a login is missing. |
| Human verification stays loading, including `验证成功。正在等待 … 响应` | Tell the user the page is still held at human verification and ask them to inspect/finish it. A tool timeout does not turn this into an ordinary loading retry. |
| Rate limit / HTTP 429 | Explain the displayed wait period, if any. Logging in is not a fix. Wait for the user to return and request continuation; no timed or background retry. |
| Permission/account denial or unexplained refusal | Quote the error and ask the user to inspect the page. Do not promise that login will fix it or label an unseen page as a CAPTCHA. |

For example, with a confirmed Nowcoder login requirement:

> 牛客需要登录。请在你平时用的 Chrome 窗口切到牛客页面，点「登录」。登录后回复「已登录」，我就继续在这里找。

With an observed Indeed challenge, in English:

> Indeed is asking for a human check. Please complete it on the open Indeed page and tell me when you're done; I'll continue the search and keep the results found so far.

In Chinese:

> Indeed 需要人机验证。请在已打开的 Indeed 页面完成验证；完成后回复“已完成，继续”，我会接着检索，已找到的结果会保留。

If the browser tool is disconnected, explain and resolve that separately. A
working bridge is not proof of a logged-in or verified website session.

For a Sogou WeChat challenge, identify the actual tab (搜狗搜索 or 元宝搜索)
and the query. For example:

> 搜狗微信查“北京 数据产品经理 招聘”时需要验证。我把「搜狗搜索」页留在了后台。请在这个页面完成验证，回复“好了”后我会接着查原文。

After a clear completion reply such as “好了”, continue without requesting
the search brief again. Register the linked round below. Check the verified
result page first if available. If the tab is gone or a fresh search receipt
is needed, use the same registered query for the single access check. For an
interrupted article download, resume from the original link. Read the matching
article body and verify the account and date. Keep earlier successful reads.

## 2. Wait, while keeping completed work

Keep the original `raw/`, `journal.jsonl`, brief and collected rows unchanged.
Record the pending hand-off in `recovery.md` within that workspace: site, actual
error, requested action and `awaiting_user`. Do not store cookies or credentials.
For login, wait for the user's reply before continuing the search. If they
explicitly opt out, preserve the reply, continue with sources that need no
login and name the omitted sites in the report. For other interruptions,
independent already-authorized sources can continue where possible. Keep the
handoff pending in chat.

The previous user request plus the user's explicit reply that the action is done
and they want to continue is enough; do not make them repeat their region, role
or full search brief. Elapsed time, silence, an agent's own assumption, an
unrelated “OK”, or a second tool becoming available is not that confirmation.

## 3. Resume in one new linked round

After the explicit reply, record the reply and its time in `recovery.md` and mark
it `user_confirmed`. Make a new workspace with a unique slug (e.g. suffix
`-resume-1`), retaining the original search scope and normal per-round caps.
Record `resume_from`, site, reason and the user confirmation in the new
`recovery.md`; point back to the old raw evidence and stopped journal. Run
`enter_mode.py --mode discover` for the new workspace as usual.

Register the new round with search coverage before its first read, including
the access check below (`references/search-coverage.md`). The coverage owner is
the collection owner, or the original workspace for a single-round search. In
the owner, list every round this consultation delivers in `collection.yaml` and
in `plan.rounds` of `search-coverage.yaml`: the new round, plus the original
round only if it already has its own shortlist that passed its gates. A round
stopped before shortlisting is not listed; the owner's own captures are checked
regardless. Registered rounds can never be removed, so decide first, then run
`python3 scripts/check_search_coverage.py --workspace <owner> --record-plan`.
A round read before its registration can never pass complete delivery. Close
the remaining source/direction checks at the owner with evidence from the new
round (`evidence.workspace: ../<slug>-resume-1`).

This is a new round in the same conversation, not permission to retry inside the
stopped journal. Never delete/reforge receipts, relabel the site, raise caps or
switch backend/profile/account/proxy to get around its stop. Use the same source
and backend that was interrupted. The confirmation documents a human action;
it is not proof that the website accepted that action.

Make one bounded read to check access, then classify and journal its real result.
Use the original search with a small result limit, or the same requested detail
read. If successful, continue the unfinished search within the new round's
remaining caps, deduplicate against prior results, and retain original source
URLs/timestamps. Do not count old rows as freshly retrieved in this round. A
combined user-facing view must identify each row's actual capture round; each
round's shortlist is validated against its own journal.

If access is refused again, record the new refusal, pause and report it. Do not
loop automatically or treat the earlier confirmation as permission for unlimited
new rounds. Ask for the next user action. Use a pasted job description if the
user chooses that option. Only use direction-level degraded output when the user chooses it or
recovery is unavailable, explaining which sources remain inaccessible.

## What the scripts can prove

The existing gates still reject any read after a refusal within the same round,
including source aliases and backend changes. Recovery guidance is advisory;
there is no script flag that can verify a real user reply or a completed CAPTCHA.
The agent must follow the hand-off above. A new workspace alone is not evidence
of user confirmation; retain the actual reply in the recovery notes.
