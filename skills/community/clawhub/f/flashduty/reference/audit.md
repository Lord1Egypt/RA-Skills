# flashduty audit — command card

Prereq: `SKILL.md` read. Two read verbs: `search` (the audit log rows) and `operation-list` (the operation names `search --operation` matches).

## Route here when

"审计 / 审计日志 / 操作记录 / 谁改了 / 谁删了 / 谁禁用了 / 登录记录 / audit log / who changed / who deleted / who disabled / login history" → **audit**. The audit log records who did what through the console or the API; for a resource's own change history (incident timeline, change events) use that domain's card.

## Retention — read before searching

An account keeps audit logs only for its plan's audit retention: **none on Free, 10 days on Standard, 30 days on Professional, the license's setting on-premises**. The server moves the window start up to 00:00 (server time) of the oldest retained day; a window that ends before that floor returns 0 rows.

- **0 rows for a window inside retention is the answer.** Older rows are never returned, so do not re-query shifted or older windows to look for more.
- On SaaS one `--since 31d` query covers everything the account still has. `--since`/`--until` may span at most 90 days.
- Rows come newest first. The result reports the total match count — read it instead of paging to count. `--page N` follows the server cursor from page 1, one request per page.

## Intent → verb

| want | verb |
|---|---|
| exact operation names to filter on (e.g. `channel:write:disable`) | `operation-list` |
| who did an operation, in a window | `search --operation <name,...>` |
| everything one person did | `search --person <person-id>` |
| only writes / only reads / only high-risk | `search --is-write` / `search --is-write=false` / `search --is-dangerous` |
| one request by its request ID | `search --request-id <id>` |

## Hot flow — who disabled this channel

```bash
# 1. Exact operation names; prefixes do not match ("channel" returns nothing)
flashduty audit operation-list --output-format toon | grep -i 'channel:write'

# 2. One query over the whole retained span; the channel id is in each row's body
flashduty audit search --operation channel:write:disable,channel:write:enable --since 31d --limit 99 --json |
  jq '.[] | select(.body | contains("<channel-id>")) | {created_at, member_name, operation, body}'
```

<!-- GENERATED:audit START · 由 flashduty __dump-commands 同步 · 勿手改 fence 内 -->

### operation-list
List auditable operation types
- response: `{items: [...]}` page wrapper — pipe `--json | jq '.items[]'` (NOT top-level `.[]`) — items fields: name (string); name_cn (string)

### search
Search audit logs
- `--is-dangerous` bool
- `--is-write` bool
- `--limit` int
- `--operation` string
- `--page` int
- `--person` int64
- `--request-id` string
- `--since` string
- `--until` string
- response: TOP-LEVEL array — pipe `--json | jq '.[]'` (NOT `.items[]`) — fields: account_id (integer); body (string); created_at (string); credential_id (integer); credential_type (string); ip (string); is_dangerous (boolean); is_write (boolean); member_id (integer); member_name (string); operation (string); operation_name (string); params (array<object>); principal_kind (string); request_id (string)

<!-- GENERATED:audit END -->
