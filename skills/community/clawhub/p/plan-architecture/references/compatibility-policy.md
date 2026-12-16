# Compatibility policy for renames and format changes

Decide this once per project, write it where the project records decisions, and let reviews check against it. Look
there first (the instructions file's Project facts, a decisions folder, the README).

## If nothing is recorded

Default: if anyone outside the team may hold old input (a published API, a released file format, other people's
scripts), support old input for a while. If only the team and its own data are affected, change cleanly and keep no old
path. Ask whoever decides, once, and write the answer down.

## The two honest options

**Support old input for a while.** Old names, ids and file formats keep working, through a documented migration.
- Good when many people hold old files or scripts.
- Costs: every old path stays tested, the code carries shims, and "temporary" fallbacks tend to stay.
- Needs: a stated end date or condition, a test that opens an old fixture, and a clear message once support ends.

**Refuse old input clearly.** The new version reads only the current format. Old input is rejected before anything is
previewed or changed, the original bytes are left untouched, and the message says what happened.
- Good when the project has few users or is early, and when carrying old paths would be the larger risk.
- Costs: people with old files must stay on an older version or convert them once.
- Needs: refused and supported fixtures that both run through the real "open" or "load" path, and a re-think when the
  project gets real users.

## What not to do

- Read old names quietly in one corner and refuse them in another. That is the case no one tests.
- Keep an old identifier "just so saved settings still work" without recording that you chose to.
- Delete the old reader before checking that nothing still writes the old format.

## For a rename

Identifiers are part of the interface: routes, command flags, config keys, event names, column names, saved field
names. Under the refuse policy, a rename changes them all and keeps none. Under the support policy, a rename adds a
mapping with an expiry.
