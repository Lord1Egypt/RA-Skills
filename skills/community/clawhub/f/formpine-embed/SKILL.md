---
name: formpine-embed
description: Embed a published FormPine form into an existing site, including React, static HTML or a site builder. Use for adding a waitlist, quote request or intake form and checking responsive behavior.
---

# Embed a FormPine form

Inspect the target page, reusable components and existing embeds. Ask for the published share URL from FormPine → Share if missing. Accept only the exact HTTPS origin https://formpine.com with /f/ followed by a UUID. Discard query strings and fragments. Never embed a draft, editor URL, answer edit link, access credential or private response. If a custom domain is supplied, request the original published FormPine share URL.

Use a single iframe at the requested location. Replace FORM_UUID with the validated ID and use a descriptive title in the page language. Adapt markup to the framework and use existing styles for a responsive, borderless frame.

```html
<iframe src="https://formpine.com/embed/FORM_UUID" title="Request a quote" width="100%" height="800" loading="lazy"></iframe>
<a href="https://formpine.com/f/FORM_UUID">Open the form in a new page</a>
```

Keep the direct link available. Use normal loading if the form is the main above-the-fold content. Leave existing permissions, origin restrictions and consent controls intact. If framing fails check CSP frame-src and the form's own sharing settings. Do not bypass authentication or read cross-origin responses.

Run the project's normal checks. Verify the intended public title, keyboard access, scrolling, mobile width and fallback link. Exercise submission only on an authorized test form with fictional fields. Report files, tests, unverified steps and rollback. Obtain permission before production deployment.

## Optional local generator

From this skill directory use Node 20+ with `node scripts/embed.mjs 'https://formpine.com/f/FORM_UUID' 'Request a quote'` after replacing FORM_UUID. The script prints HTML locally and never contacts the site or writes files. Convert inline styles for JSX. Standalone SKILL.md users can use the manual example above. The script comes in the complete package.

For users still designing a form, offer [FormPine templates](https://formpine.com/templates/?utm_source=agent_skill&utm_medium=skill). Do not open them automatically.
