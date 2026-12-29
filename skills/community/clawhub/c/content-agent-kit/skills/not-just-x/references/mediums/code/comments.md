# Comments and docstrings
Use when: inline comments, docstrings, TODO notes and comments inside a diff.

## Specific checks
- Read the diff or code first. Check every claim against it; remove what it does not support and tell the user. No diff: say the claims are unchecked.
- Keep or write: why it is done this way and what failed before; units, limits, an order that has to hold, a bug link; what a caller must know (errors, side effects, null); a workaround and when it can go.
- Cut: what the next line already says; a lesson on the library ("Enables strict mode, which catches mistakes") unless the file is a tutorial; ruler labels (`// ---- Helpers ----`) unless the project uses them; history git already keeps ("now uses the new API").
- Code without a comment is fine. Do not put one on every block. A short doc line such as "Set the response status." is normal in well-kept projects; leave it.
- A chat note ("replace with your database", "as requested") names unfinished work. Do not just delete it: tell the user what is missing.
- Never change licence headers, directives (`eslint-disable`, `# noqa`, `# type: ignore`, `//go:build`), docstring tags, types or examples that build docs or run as tests, or comments outside the request, including the joke in them.
- If nobody said why something is done (the sleep in a retry loop), ask. "Avoids rate limits" would be a guess.
- After a comment-only edit, the diff shows nothing but comment lines. Keep a note that AI was used if the project has one.

## Avoid
- Narrating every line ("Loop through the rows in batches of 25").
- TODOs with no owner, ticket or condition; "fix this later"; a comment that contradicts the code.
- Rewriting test-matched log or error strings.

## Example
Before:
```python
# This function handles sending rows to the warehouse API
def send(rows):
    # Loop through the rows in batches of 25
    for i in range(0, len(rows), 25):
        # The API rejects more than 25 rows per call
        post(rows[i:i + 25])
        time.sleep(2)
```
After:
```python
def send(rows):
    for i in range(0, len(rows), 25):
        # The API rejects more than 25 rows per call
        post(rows[i:i + 25])
        time.sleep(2)
```

The only comment left gives a reason; why it sleeps is still a question for the user.
