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
Documentation example only; the skill never executes this snippet.
Before:
```python
# This function formats a price for the receipt
def format_price(cents):
    # Divide by 100 to get the currency units
    total = f"{cents // 100}.{cents % 100:02d}"
    # Return the result
    return total
```
After:
```python
def format_price(cents):
    # Cents stay integers so the printed amount never drifts from the stored price
    return f"{cents // 100}.{cents % 100:02d}"
```

The only comment left gives a reason; why it sleeps is still a question for the user.
