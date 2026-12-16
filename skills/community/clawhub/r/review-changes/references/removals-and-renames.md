# Reviewing removals and renames

A removed or renamed name is a change to every place that still says the old one.

## Search for the old name everywhere it can live

- Source, tests and fixtures.
- Documentation, examples and comments that tell people to type it.
- Scripts, launchers, shortcuts, CI files and packaging.
- Saved data, settings and configuration keys.
- Stored identifiers: menu or action ids, routes, event names, column names, template names.

## Check the diff against the recorded policy

The project either keeps reading the old name for a while or refuses it clearly (policy and default:
[compatibility-policy](../../plan-architecture/references/compatibility-policy.md)). Drifting between the two is the
defect. If no policy is recorded, say so in the review.

- **Refuse:** the read path has no fallback to the old name, and input that uses it is rejected intact with a clear
  message. A fixture opens such a file or sends such a request through the real entry point and shows the refusal and
  that nothing was changed.
- **Keep reading:** the fallback has a test, a log line or a note that says when it will go.
- A one-time migration that discards a retired key goes once nothing can still write it.

## A scan can fail both ways

A keyword scan among a project's required checks was tried and dropped: it flagged correct refusal code and missed a
fallback that read two keys through a default-value chain. Use a scan to find candidates, then read them.

## Report

For each old name: where it was found, what the diff does with it, and whether a test shows the chosen behaviour.
