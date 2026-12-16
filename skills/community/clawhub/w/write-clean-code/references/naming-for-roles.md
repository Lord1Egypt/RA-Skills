# Naming for roles: more pairs and how to find offenders

## More pairs

| Kind | Named for one setup | Named for its role |
|---|---|---|
| Config key | `ubuntu_laptop_proxy` | `proxy_url` |
| Command | `deploy-to-eu-server` | `deploy --target <name>`; the host is in the target's config |
| Module | `gpt4_summariser.py` | `summariser.py`, with the model name a setting |
| Data field | `johns_phone` | `contact_phone` |
| Event or message | `slack_message_received` in shared code | `chat_message_received`, with `source: slack` |
| File | `fix-ticket-4812.md`, `notes-for-maria.md` | `retry-policy.md`, `onboarding-notes.md` |
| Test | `test_works_on_dev_box` | `test_reads_config_from_environment` |
| Class | `OfficeRouterMonitor` | `NetworkMonitor`, router address in configuration |
| Constant | `MAIN_BRANCH = "main"` hard-coded in release code | `release_branch` read from the project's settings |

## Where the specific part goes

- A setting or configuration file, with the current setup as the single shipped value or as an example file.
- Data (a table, a list of providers, a fixture).
- The project's own instructions file, if it is a fact about the project rather than about the code.
- An adapter named for the vendor, behind a role-named interface, when it is genuinely vendor-specific. Callers use
  the role's name.

## When the specific name is right

- The code only exists for that vendor or format (`parse_stripe_event`, `OpenAiTranscriber`): the name says what it is.
- A test, sample or migration that documents one real case.
- A historical record (a changelog line, a dated report) that names what happened.

## Finding offenders

Before finishing, list the names of this setup (your own user and host names, vendors, project and folder names, ticket
prefixes, the current branch name) and search for them in the files you changed, then in the neighbouring code:

```sh
git diff --name-only | xargs grep -n -i -E 'alice|garage|acme|ticket-[0-9]+|/home/'
```

Also read the names you added in `git diff`: each function, module, setting, command, file, message and data field.
Hard-coded paths, hostnames, channel or account ids and branch names are the common hits. A scan finds candidates;
read each one, since a match in sample data or a test is fine.

## Renaming safely

A rename of anything others use (a command, a setting, a saved field) is a compatibility decision: see
[compatibility-policy](../../plan-architecture/references/compatibility-policy.md). Rename private names freely, in
one change, with every caller. Before changing a command or its
arguments, search for what runs it: schedules, scripts, other repositories and people.
