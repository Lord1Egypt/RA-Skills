# Choosing scope and following code

What `SKILL.md` leaves out about scope and tracing. How to write and save is in [workflow](workflow.md), what counts as proof in [evidence](evidence.md).

## Scope

- **Open-ended request.** Map the whole repository first: build and package declarations by directory, then representative entry points of every sibling project. Show the component map, the business candidates and what is unexplored, offer the choices in `SKILL.md`, ask once and end the turn. No detailed reads and no files before the answer, even when the destination is known.
- **A choice already made.** An architecture overview, a named domain, a named screen or flow, “모두 중분류까지”, or an explicit whole-project request settles the scope. An architecture overview needs only the index.
- **Depth.** 1 names each business responsibility. 2 (the default) adds features with representative evidence. 3 adds triggers, conditions and data changes.
- **Whole project.** Cover every confirmed application and job and what each exposes, including access restrictions and actions in the shared shell. Give each business candidate that has its own entry point (a screen, a scheduled job, an admin action) and changes or publishes data its own flow note; merge two only when they share the entry point and the tables. A service with an API, a batch and two web apps usually needs ten or more. A folder without a manifest can still own a user-facing workflow. Keep the reason for anything excluded.
- **Values an operator changes.** For each field an admin screen saves (a batch retry count, a time window, an on/off flag), run `probe.py reach <field>` over the whole project. `never_checked` means no code decides anything with it: write that changing it has no effect. Otherwise name what the `checks` rows change, and when.

For unused code follow the [usage guide](unused.md). For a readiness audit use the audit skill when available.

## Where to look by kind of project

| Project | Start from | Watch for |
|---|---|---|
| Java, Spring, JSP, MyBatis | [Java guide](java.md) | The same key, profile or bean defined twice |
| Static or legacy site | Page entries, form actions, event handlers (`web-trace`) | Browser storage that stands in for a server |
| React or other frontend | Screens and their requests (`web-links`) | Build tooling is not a running server |
| Node.js API or BFF | Start script, then route registration and handler | The browser and the server can be deployed separately |
| Nuxt and other SSR | `web-links --trace-routes` with the caller, client, app config and server files | Browser and server requests can take different routes |
| Jobs and events | Schedule or subscription registrations, and the table or setting that switches them on | A job that exists in code and never runs |

Distinguish three things that are easy to mix: a declared dependency and one this path uses, a build default and the deployed value, a test that was read and a result that was observed.

## Following a flow

1. From the entry point to the handler and its calls, follow the identifier or payload through the branches: what is read, which condition changes the result, what is written and in what order.
2. For an event, connect the publisher, its identity and payload to the subscriber. For external code, end at the observed call and name the missing evidence.
3. For “this job makes that data”, search for every caller of the code that writes it, and check that the job is switched on.
4. If a read limit, a skipped file or an unfamiliar stack leaves a material claim open, read that place instead of guessing. Expand into another domain only far enough to explain the handoff.

Ignore dependency caches, build output and this handover's own notes. Report counts or tokens only when measured.
