# Trigger specifics

The trigger is what Converly's loader watches for on the user's website. Get the live catalogue with `converly triggers`; use a slug from `providers[]` as the flow's trigger.

## How detection works

The Converly snippet loads a per site config and watches the page for the configured form tool's submission signals (native events, embedded iframe messages, DOM signals, depending on the tool). No code changes to the form itself, no webhooks to set up for the browser detected tools. That means:

- The snippet MUST be on the page where the form lives.
- The flow must be PUBLISHED before anything is captured.
- Detection is per tool. Picking the right provider slug matters. `generic-form` covers hand coded `<form>` elements.

## Picking the right slug

Match what actually renders the form, not the brand of the website builder:

- A Typeform embedded on a Webflow site is `typeform`, not `webflow-forms`.
- A HubSpot form embedded anywhere is `hubspot-forms`.
- Webflow's own native form blocks are `webflow-forms`.
- A React app's hand rolled form is `generic-form`.

If you have repo or page access, inspect the form markup and decide yourself. Embed scripts (`js.hsforms.net`, `embed.typeform.com`) are the giveaway.

## Trigger types

- `form_submission` - about 80 providers: Gravity Forms, Contact Form 7, WPForms, Elementor, Typeform, Jotform, Webflow, Wix, Squarespace, Framer, Unbounce, HubSpot, Mailchimp, Marketo, Tally, Fillout, ClickFunnels, and more. No filter is required. A flow with no filters fires for every form of that type anywhere on the site, so offer narrowing when the site has more than one form.
- `chat_started` - LiveChat, Intercom, Drift, Tawk.to, HubSpot Chat and similar. Fires when a visitor starts a conversation.
- `meeting_booked` - Calendly, Acuity, Cal.com, OnceHub, SavvyCal style booking tools.
- Connection-required providers. Read each provider's `setup` block in the catalogue. `requires_connection: true` (Typeform, Jotform, Calendly, Acuity today) means the tool must be connected with `converly triggers connect <slug> --site <id>` BEFORE its flow properly works. `capture_without_connection` tells you honestly what happens if the user declines (for example count-only capture with no visitor details). `post_connect_user_steps` lists steps the USER must still do outside Converly (Acuity's pasted snippet); Converly cannot verify those, so setup is only proven when the first event arrives.
- `custom_event` - cannot be set up through this surface. Never offer it, and never improvise a custom-event workaround for an unsupported tool. If no listed provider fits, say so plainly.

## Filters

A flow with no filter fires for every form of that type anywhere on the site. That is valid and publishable, but most sites have more than one form, so ask which one counts and narrow to it.

Converly keeps each tool's filters on its side, so this skill doesn't list them. Ask the CLI:

```
converly triggers <tool>
```

The reply lists that tool's filters in plain words (page, form, event type and so on), where each value comes from (typed in, or listed by `converly triggers options`), and a ready-to-run example. Apply filters with `--filters` on `flows create` or `flows update`:

```
converly flows update <flow_id> --filters '{"match":"all","list":[{"field":"page","op":"only","values":["/contact"]}]}'
```

- `match` is `all` or `any`. Each rule has a `field` from `converly triggers <tool>`, an `op` of `only` or `except`, and its `values`.
- `--pages /contact,/demo` is the shortcut when only the page matters. Use one or the other, not both.
- For a tool that lists its values (connected tools such as Typeform and Calendly), run `converly triggers options <tool> --site <site_id>`, show the user the real forms or event types, and ask which one is theirs. The reply ends with the command to apply it. Never invent values that are not in the list, and respect its `notes`.
- For a value the user types in (a page path, or a form id where the tool takes one), use exactly what they give you.
- A value in angle brackets, like `<form id ...>`, is an example. Converly refuses it, so replace it with a real value.
- Write filters only this way. Older trigger fields such as `conditions` or `pageFilter` are not the way to narrow a flow.

## When nothing fires

Work through, in order:

1. `converly install status <site>`. The loader phones home on page load, so have any page of the site opened once, then re-run. Read `detection` precisely: `"confirmed"` with source `"heartbeat"` means the loader was seen running recently, so look further down this list (`"confirmed"` from an older conversion alone doesn't prove the script is still there) (and if `origin_authorized` is false, the domain is wrong, fix it with `sites update`). `"never_seen"` after a fresh page load means the snippet is probably not live (site builders need a republish), except for two heartbeat blind spots: Converly Webflow app installs and privacy-signal visitors, where only a real submission in `events list` proves the install. `"pending"` means the check itself couldn't run right now, try again shortly.
2. Site domain set and matching the real origin? `converly sites list` → `domain`. A staging URL or a different subdomain will be rejected.
3. Flow published? `converly flows get <id>` → `status` must be `published`, `publication_state` should be `in_sync`.
4. Right provider slug for what actually renders the form? (See "Picking the right slug".)
5. Still nothing: `converly events list --status failed` and `converly events get` on anything that appears. The event detail carries each destination's result and an `error_code` when one failed (older events may lack a usable one). For the common codes it adds a plain `reason` with the fix, and guidance to pass on.
