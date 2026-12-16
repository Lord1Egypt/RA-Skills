# Defaults to edit

Read when choosing a limit. Strict starting points: change any for your project, write the change in the project's
decision record, and make the privacy page match.

| Area | Default | Edit it if... |
|---|---|---|
| Analytics and telemetry | none | you have a stated need; then opt-in with a clear preview |
| Update checks | off until the person turns them on; no personal data in the request | you ship security updates that cannot wait |
| IP addresses | never stored in plain form; keyed hash or masked prefix if a counter needs one | a legal or security need says otherwise |
| Retention of data about people | at most six months, copies and backups included | a law or contract sets another period |
| Reports and "copy details" | preview first; diagnostic fields only; free text, paths and names opt-in | the person sends the report themselves |
| Crash notes kept locally | newest few only | support needs longer history |
| Cookies | only for a feature that needs it, ended when done | - |
| Fonts, scripts and images | served from the site itself | a third party is genuinely needed |
| Mail from people | read by a person, kept no longer than needed to handle it, then deleted | - |
| Secrets | never in logs, crash notes, commits, builds, packages or chats | - |

## Exceptions that need their own reason

- **Security blocklists** may keep the full address of observed malicious activity (a break-in attempt, a port scan)
  for as long as the block is needed. Describe this on the page of the service that runs the blocklist, not on every
  page whose traffic passes through it.
- **Your own data** (your files, your notes) is not "people" for the retention rule; it follows your backup rules.
- **A chat sent to a model provider you already use** goes as it is, if you accept that; keep passwords and keys out.

## Scope sentence to copy

"This policy covers data about people who use or contact what we make: app users, site visitors and anyone who writes
to us. It does not cover our own internal data."
