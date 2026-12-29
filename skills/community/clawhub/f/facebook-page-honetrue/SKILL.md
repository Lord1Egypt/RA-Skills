---
name: facebook-page-honetrue
description: Facebook Page publishing and engagement skill for Honetrue's Page operations. Use when the user needs to: (1) publish text posts to a Facebook company Page via Graph API, (2) publish photo posts to a Facebook company Page, (3) test whether Page commenting/reply permissions are working, (4) diagnose Facebook Page token, permission, or app-live-mode issues, or (5) fall back to browser automation when Page comment/reply APIs are blocked.
metadata:
  requires:
    env: ["FACEBOOK_PAGE_ACCESS_TOKEN", "FACEBOOK_PAGE_ID"]
  emoji: "📘"
---

# Facebook Page Honetrue

Use this skill for Honetrue's Facebook Page operations, especially:
- direct Page posting via Graph API
- permission testing after Meta app changes
- diagnosing why posting works but commenting/replying fails
- switching to browser automation when engagement APIs are blocked

## Configuration
Required environment keys:
- `FACEBOOK_PAGE_ID`
- `FACEBOOK_PAGE_ACCESS_TOKEN`
- `FACEBOOK_GRAPH_VERSION` (optional, default `v22.0`)

## Security & Credential Handling (Required)

- Treat `FACEBOOK_PAGE_ACCESS_TOKEN*`, `FACEBOOK_USER_ACCESS_TOKEN`, and `FACEBOOK_APP_SECRET` as live secrets. Never paste them into chat replies, logs, screenshots, issue trackers, or committed files.
- Keep tokens only in environment variables or a local secret store / `.env` file with restrictive permissions (`chmod 600`). Never hard-code them in scripts or docs.
- Pass the token via the `Authorization: Bearer <token>` header instead of `?access_token=` query strings, so it does not land in URLs, proxies, or logs.
- Never echo raw Graph API responses that may contain `access_token`. Print only the fields you need (for example `id`, `name`, or `error.message`) and redact tokens to the first 4 characters in any diagnostic output.
- Use least-privilege Page tokens. Rotate a token immediately if it may have leaked (Meta for Developers → app → token settings).

### Live-action confirmation (Required)

Before any action that changes public state — publishing a post, posting or replying to a comment, deleting content, or any browser-driven engagement — you must:

1. Confirm the target Page (name + ID) and the action type.
2. Show the exact content that will be published and get explicit confirmation from the user in the current conversation.
3. Treat a "comment permission test" as a LIVE public comment: never run it automatically. Ask first, and default to read-only diagnostics (`GET` on the Page/post) unless the user explicitly approves posting a test comment.

Diagnostic/dry-run mode must stay clearly separated from live-publish mode; never silently fall through from a test to a real write.

## Multi-Page Support

支持配置多个 Facebook 主页，通过后缀 `_2` ~ `_8` 区分（按需设置，最多 8 个）：

| 变量 | 主页名称 | Page ID |
|------|---------|--------|
| `FACEBOOK_PAGE_ID` / `FACEBOOK_PAGE_ACCESS_TOKEN` | Your Page Name | 123456789012345 |
| `FACEBOOK_PAGE_ID_2` / `FACEBOOK_PAGE_ACCESS_TOKEN_2` | Your Page Name 2 | 123456789012346 |
| `FACEBOOK_PAGE_ID_3` / `FACEBOOK_PAGE_ACCESS_TOKEN_3` | Your Page Name 3 | 123456789012347 |
| `FACEBOOK_PAGE_ID_4` / `FACEBOOK_PAGE_ACCESS_TOKEN_4` | Your Page Name 4 | 123456789012348 |
| `FACEBOOK_PAGE_ID_5` / `FACEBOOK_PAGE_ACCESS_TOKEN_5` | Your Page Name 5 | 123456789012349 |
| `FACEBOOK_PAGE_ID_6` / `FACEBOOK_PAGE_ACCESS_TOKEN_6` | Your Page Name 6 | 123456789012350 |
| `FACEBOOK_PAGE_ID_7` / `FACEBOOK_PAGE_ACCESS_TOKEN_7` | Your Page Name 7 | 123456789012351 |
| `FACEBOOK_PAGE_ID_8` / `FACEBOOK_PAGE_ACCESS_TOKEN_8` | Your Page Name 8 | 123456789012352 |

页面索引规则：`page=1`（默认主页）到 `page=8`（第八个主页）。
执行发帖等操作时指定 `page=N` 即可。

Meaning of each config item:
- `FACEBOOK_PAGE_ID` / `FACEBOOK_PAGE_ID_N`: the numeric Facebook Page ID used in Graph API endpoints
- `FACEBOOK_PAGE_ACCESS_TOKEN` / `FACEBOOK_PAGE_ACCESS_TOKEN_N`: the Page access token used to publish posts and test engagement actions
- `FACEBOOK_GRAPH_VERSION`: optional Graph API version pin, e.g. `v22.0`

Quick check:

```bash
bash "<base_dir>/scripts/check_env.sh"
```

## How to get these two required parameters

### A. Get `FACEBOOK_PAGE_ID`
Choose one of these methods:

1. **From the Facebook Page URL / About area**
   - Open the Page in browser.
   - In some Page views, the Page ID is shown in About / transparency / professional dashboard related areas.
   - Copy the numeric Page ID.

2. **Via Graph API using your Page token**
   Run:

   ```bash
   python3 - <<'PY'
   import os, json, urllib.request, ssl
   token = os.environ['FACEBOOK_PAGE_ACCESS_TOKEN']
   req = urllib.request.Request(
       'https://graph.facebook.com/v22.0/me?fields=id,name',
       headers={'Authorization': f'Bearer {token}'},
   )
   ctx = ssl.create_default_context()
   with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
       data = json.loads(r.read().decode())
   print(json.dumps({'id': data.get('id'), 'name': data.get('name')}, ensure_ascii=False))
   PY
   ```

   Expected result example:

   ```json
   {"id":"123456789012345","name":"Your Page Name"}
   ```

   The `id` value is your `FACEBOOK_PAGE_ID`.

### B. Get `FACEBOOK_PAGE_ACCESS_TOKEN`
Recommended path:

1. Log in to **Meta for Developers** and open your app.
2. Ensure the app has the permissions needed for your workflow, typically:
   - `pages_show_list`
   - `pages_read_engagement`
   - `pages_manage_posts`
   - `pages_manage_engagement`
   - `pages_read_user_content` (recommended for comment-related workflows)
3. Generate a **short-lived User Access Token** for the Facebook account that manages the Page.
4. Exchange it for a **long-lived User Access Token**.
5. Use the long-lived user token to query Page accounts and retrieve the Page access token.

Why this matters:
- if you see a token lifetime like only **1 day**, you are usually looking at a **short-lived User Access Token**, not the final long-usable Page token
- do **not** directly treat a short-lived user token as `FACEBOOK_PAGE_ACCESS_TOKEN`
- the stable workflow is: **short-lived user token → long-lived user token → Page access token**

#### Step B1. Get a short-lived User Access Token
Use Meta Graph API Explorer or your app login flow to obtain a user token for the Facebook account that manages the target Page.

#### Step B2. Exchange short-lived User Token for long-lived User Token
Call:

```bash
python3 - <<'PY'
import os, json, urllib.request, ssl, urllib.parse
app_id = os.environ['FACEBOOK_APP_ID']
app_secret = os.environ['FACEBOOK_APP_SECRET']
short_token = os.environ['FACEBOOK_USER_ACCESS_TOKEN']
params = urllib.parse.urlencode({
    'grant_type': 'fb_exchange_token',
    'client_id': app_id,
    'client_secret': app_secret,
    'fb_exchange_token': short_token,
})
# Send credentials in the POST body so they stay out of URLs, proxies, and request logs.
req = urllib.request.Request(
    'https://graph.facebook.com/v22.0/oauth/access_token',
    data=params.encode('utf-8'),
    method='POST',
)
ctx = ssl.create_default_context()
with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
    data = json.loads(r.read().decode())
token = data.get('access_token', '')
print(json.dumps({
    'access_token': (token[:4] + '...') if token else None,
    'token_type': data.get('token_type'),
    'expires_in': data.get('expires_in'),
}))
# Save the real token to a local secret store / env file (chmod 600). Do not echo it to chat or logs.
PY
```

Expected result example:

```json
{"access_token":"LONG_LIVED_USER_TOKEN","token_type":"bearer","expires_in":5183944}
```

Important:
- `expires_in` around 5 million seconds is roughly **60 days**
- save this returned token as your long-lived user token
- for this exchange step you need:
  - `FACEBOOK_APP_ID`
  - `FACEBOOK_APP_SECRET`
  - `FACEBOOK_USER_ACCESS_TOKEN` (short-lived user token)

#### Step B3. Use long-lived User Token to fetch the Page token
Run:

```bash
python3 - <<'PY'
import os, json, urllib.request, ssl
user_token = os.environ['FACEBOOK_USER_ACCESS_TOKEN']
req = urllib.request.Request(
    'https://graph.facebook.com/v22.0/me/accounts',
    headers={'Authorization': f'Bearer {user_token}'},
)
ctx = ssl.create_default_context()
with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
    pages = json.loads(r.read().decode()).get('data', [])
for p in pages:
    tok = p.get('access_token', '')
    print(json.dumps({
        'id': p.get('id'),
        'name': p.get('name'),
        'access_token': (tok[:4] + '...') if tok else None,
    }, ensure_ascii=False))
# Real tokens are masked on purpose. Do not print or paste them into chat/logs.
PY
```

Important:
- for this step, `FACEBOOK_USER_ACCESS_TOKEN` should contain the **long-lived user token**, not the short-lived one

In the returned JSON, find the target Page entry:
- copy its `id` as `FACEBOOK_PAGE_ID`
- copy its `access_token` as `FACEBOOK_PAGE_ACCESS_TOKEN`

#### Step B4. Verify the Page token
Test whether the token can directly read the target Page:

```bash
python3 - <<'PY'
import os, json, urllib.request, ssl
page_id = os.environ['FACEBOOK_PAGE_ID']
token = os.environ['FACEBOOK_PAGE_ACCESS_TOKEN']
req = urllib.request.Request(
    f'https://graph.facebook.com/v22.0/{page_id}?fields=id,name',
    headers={'Authorization': f'Bearer {token}'},
)
ctx = ssl.create_default_context()
with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
    data = json.loads(r.read().decode())
print(json.dumps({'id': data.get('id'), 'name': data.get('name')}, ensure_ascii=False))
PY
```

Expected result example:

```json
{"id":"123456789012345","name":"Your Page Name"}
```

Important reminders:
- after adding new permissions, you often need to **re-generate the token**
- if the app is still in **Development mode**, some production behaviors may stay blocked
- the acting Facebook account must actually have the necessary Page role/permissions
- long-lived user tokens are typically around **60 days**, while Page access tokens obtained through them are usually the practical token used for Page posting workflows
- even a long-usable Page token can still stop working if the user changes password, removes app authorization, loses Page role access, or the app mode/permissions change

## Default execution policy

### 1. For Page post publishing
Prefer **Graph API** first.

Use Python request execution if `curl` to `graph.facebook.com` is unstable in the current environment.

Confirm the target Page, post content, and live-publish intent with the user before sending the POST. Screening steps below are diagnostics only until that confirmation is given.

### 2. For Page comments / replies
Try **Graph API** first only when the user explicitly wants permission verification or the token is believed to include comment/reply scopes.

Permission verification should default to read-only checks (`GET /{page-id}`, `GET /me/permissions`). Posting a test comment is a LIVE action: ask the user first and state which post will receive the comment.

If API returns permission errors such as `(#200) You do not have sufficient permissions to perform this action`, explain clearly that:
- Page posting permission is working
- engagement/comment permission is still insufficient or token has not been refreshed
- browser automation is the fallback path

### 3. For browser fallback
Use browser automation when:
- user wants direct operational completion rather than permission diagnosis
- Facebook API comment/reply remains blocked
- the user is willing to log in to Facebook in browser session

## Recommended Python pattern for text Page post (LIVE action — confirm first)

Only run after the user has confirmed the target Page and exact post text.

```bash
python3 - <<'PY'
import os, json, urllib.request, urllib.parse, ssl
page_id = os.environ['FACEBOOK_PAGE_ID']
token = os.environ['FACEBOOK_PAGE_ACCESS_TOKEN']
version = os.environ.get('FACEBOOK_GRAPH_VERSION', 'v22.0')
message = os.environ['FB_POST_MESSAGE']  # pass post content via env; never put tokens here
url = f'https://graph.facebook.com/{version}/{page_id}/feed'
data = urllib.parse.urlencode({'message': message}).encode('utf-8')
req = urllib.request.Request(
    url, data=data, method='POST',
    headers={'Authorization': f'Bearer {token}'},
)
ctx = ssl.create_default_context()
with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
    result = json.loads(r.read().decode())
print(json.dumps({'id': result.get('id')}))
PY
```

Expected success result:

```json
{"id":"PAGEID_POSTID"}
```

## Page comment test (LIVE action — confirm first)

A comment test creates a real public comment on the target post. Only run the POST after the user confirms the target post ID and comment text. For pure permission checking, prefer read-only requests such as `GET /{page-id}?fields=id,name`.

```bash
python3 - <<'PY'
import os, json, urllib.request, urllib.parse, ssl
version = os.environ.get('FACEBOOK_GRAPH_VERSION', 'v22.0')
token = os.environ['FACEBOOK_PAGE_ACCESS_TOKEN']
post_id = 'TARGET_POST_ID'
message = os.environ.get('FB_TEST_COMMENT', 'Test comment from API')
url = f'https://graph.facebook.com/{version}/{post_id}/comments'
data = urllib.parse.urlencode({'message': message}).encode('utf-8')
req = urllib.request.Request(
    url, data=data, method='POST',
    headers={'Authorization': f'Bearer {token}'},
)
ctx = ssl.create_default_context()
try:
    with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
        result = json.loads(r.read().decode())
    print(json.dumps({'id': result.get('id')}))
except urllib.error.HTTPError as e:
    body = json.loads(e.read().decode())
    print(json.dumps({'error': body.get('error', {}).get('message')}))
PY
```

Typical failure observed in Honetrue's setup:

```json
{"error":{"message":"(#200) You do not have sufficient permissions to perform this action"}}
```

## Permission checklist for comment / reply workflows

If the user's goal includes posting, reading comments, leaving comments, and replying to comments, recommend this permission set:

- `pages_show_list`
- `pages_read_engagement`
- `pages_manage_posts`
- `pages_manage_engagement`
- `pages_read_user_content` (recommended)

Also remind the user:
1. App should be in **Live** mode for production behavior.
2. The acting Facebook account should have strong Page role access.
3. After adding permissions, the token often must be **re-generated**.

## Troubleshooting logic

### Case A — reading Page info works, posting works, commenting fails
Conclusion:
- posting path is healthy
- engagement permission layer is still missing or token not refreshed

### Case B — `curl` fails but Python urllib works
Conclusion:
- network/SSL path for curl is unstable
- use Python request pattern as primary execution method

### Case C — user insists on direct comment/reply execution
If API still fails, switch to browser automation and ask user to log in if needed.

## Response style

Be concrete and short:
- say whether you are using API or browser path
- if comment fails, show the exact permission finding
- never echo tokens or raw token-bearing API responses; mask them before showing anything
- avoid telling the user to do Graph API Explorer manually unless explicitly needed for debugging
