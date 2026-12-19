# Absence and empty results

An empty result is the most dangerous reading an agent can get. It trips no alarm, it looks like data, and it usually means the instrument missed. Treat every "none", "zero", "null" and "not found" as a claim that needs its own evidence.

## The causes of an empty result

Rank these before concluding the thing is absent.

1. The query was too narrow. Wrong folder, wrong label, wrong spelling, a default filter, a date range that excludes it, a search by the name you expected when the file is named for its type.
2. You can't see it. A scoped token, a hidden-field permission, row-level security or a folder you can't read returns empty success instead of a permission error.
3. It hasn't loaded. Async screens render "No data" while the request is still in flight.
4. The call failed and your code turned the failure into an empty list.
5. The output was truncated before the part you were looking for.
6. You are on the wrong account, tenant or environment.
7. It is genuinely absent.

Only the last one is the finding. The others are faults in the method.

## Zero search results

Zero results usually means the query is wrong.

- Widen the scope. Search every folder, archive and trash, and search by the other party's domain or account as well as by keywords.
- Search by content as well as by name. A document named "Style guide" never matches a query built from the brand name.
- List the containing folder and look.
- Read what was attached to earlier messages before saying no earlier exchange exists.
- When the user asks "are you sure?" or "have you checked?", treat it as an instruction to search wider. Re-asserting the first answer is the wrong move.

## Hidden by permissions

A field that reads as empty can be unset, or set and masked by your access. One read cannot tell them apart. The distribution across scopes can.

Count presence of the field across the population, grouped by the scope boundary (folder, collection, project, account, permission group, API key).

```
scope        records   with field
folder A          10            0    <- 0 of N, a permission boundary
folder B         300          300
folder C         200          200
```

One scope at 0 of N while the others sit at N of N is a permission boundary. Ten separately broken records, all in one folder, is not a plausible competing story. If the field is missing at a similar rate everywhere, the data really is sparse.

Once you find a masking boundary, report its full reach. Every record in that scope is affected, not only the one you were asked about.

Don't invent a story to explain the null ("setup was never finished", "the invite is still pending"). Report the null and its distribution.

## Absent from this channel

The thing may exist and be reachable from a different channel. A web console can show what the API hides. An admin account sees what a service account can't. A logged-in browser session reaches what a headless one is blocked from. Before reporting absence, say which channel you checked and which channels you did not.

## Async empty states

Never accept an empty list from a dynamic page unless a positive marker shows the page has finished loading. Good markers are a count header ("4 items"), controls that only render after load (an "Add" button, a tab strip) or a pagination footer.

```python
import time

def read_loaded_list(read_page_text, container="Items", ready_markers=("Add item",), tries=24, wait=5):
    for _ in range(tries):
        time.sleep(wait)
        text = read_page_text()
        if container not in text:
            continue                      # container not painted yet
        tail = text.split(container, 1)[-1]
        if any(m in tail for m in ready_markers):
            return tail                   # only now is an empty list meaningful
    return None                           # report as unknown, never as empty
```

A poll that runs out is a prompt to dump the page and read it. Some pages settle on a different state (not set up, no access) with its own markers. When no known state matches, the answer is unknown.

If a negative contradicts data you already hold (a list view showed a value the detail view lacks), the negative is wrong.

## Error shapes that become zero

```python
items = resp.json().get("items") or []    # an error object becomes "0 records"
```

Check the response before counting.

```python
body = resp.json()
if resp.status_code != 200 or "items" not in body:
    raise RuntimeError(f"unexpected response {resp.status_code}: {list(body)[:5]}")
items = body["items"]
```

Also check pagination parameters actually work. An unsupported parameter can return an error object, and a first page with no next-page token can look complete.

Diff any extracted count against an independent figure, such as a total in the UI, a count endpoint or a second source.

## Narrowed endpoints

A 200 response with a valid empty list from an endpoint that carries a qualifier (a type filter, a sub-product path, a scoped token, a default status filter) answered a narrower question than the one you asked. Validate the probe on one subject you know has the thing before reporting a fleet-wide zero. A perfectly uniform result across many accounts is a smell, because real estates are ragged.

## The control routine

Run these before reporting any negative.

1. Run the same lookup against a record you know is populated.
2. If the control also comes back empty, the instrument is broken. Fix it before going further.
3. Assert that sweeps over directories or lists are non-empty where you expected items. A glob over an unreadable folder returns an empty list with no error.
4. Confirm the account, tenant and environment from the response itself.
5. State the checked scope in the report. An untested route is not an absence.
