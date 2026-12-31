---
name: formpine-embed
description: Embed a published FormPine form into an existing site, including React, static HTML or a site builder. Use for adding a waitlist, quote request or intake form and checking responsive behavior. 表单嵌入。
metadata: {"version":"1.3.0"}
---

# Embed a FormPine form

For a layout-only request run `node scripts/embed.mjs --preview` from this skill directory. It prints a disabled placeholder without a remote resource. Never deploy that placeholder. Preview layout locally. Only use an owner-supplied published URL for integration. Never open a production form just to test layout. Label local output as a preview. Do not count it as a deployment, lead or customer conversation.

Inspect the target page, reusable components and existing embeds. Ask for the published share URL from FormPine → Share if missing. Accept only the exact HTTPS origin https://formpine.com with /f/ followed by a UUID. Discard query strings and fragments. Never embed a draft, editor URL, answer edit link, access credential or private response. If a custom domain is supplied, request the original published FormPine share URL.

Default to an in-page popup for feedback, optional surveys and form buttons. Keep the host page mounted with its unsaved inputs, selected files, search and scroll position intact. Enable embedding on the approved published form and use a single SDK script per page. Use only the reviewed form ID and a trusted channel ID via data-formpine-via if provided by the form owner.

```html
<div data-formpine-mode="popup" data-formpine-id="FORM_UUID" data-formpine-title="Feedback">
  <a href="https://formpine.com/f/FORM_UUID" target="_blank" rel="noopener noreferrer">Give feedback</a>
</div>
<script defer src="https://formpine.com/embed/v1.js"></script>
```

Allow the exact FormPine origin for frame-src and for script-src when using the SDK. If scripts are restricted, use the host's native dialog with an /embed/ iframe opened on demand. Preserve the new-tab fallback. Check closing, reopening and completing the form without navigating or resetting the host page.

For a dedicated form page or explicitly requested inline placement, use a single iframe. Replace FORM_UUID with the validated ID and use a descriptive title in the page language. Adapt markup to the framework and use existing styles for a responsive, borderless frame.

```html
<iframe src="https://formpine.com/embed/FORM_UUID" title="Request a quote" width="100%" height="800" loading="lazy"></iframe>
<a href="https://formpine.com/f/FORM_UUID" target="_blank" rel="noopener noreferrer">Open the form in a new page</a>
```

Keep the direct link available. Use normal loading if the form is the main above-the-fold content. Leave existing permissions, origin restrictions and consent controls intact. If framing fails check CSP frame-src and the form's own sharing settings. Do not bypass authentication or read cross-origin responses.

Run the project's normal checks. Verify the intended public title, keyboard access, scrolling, mobile width and fallback link. Exercise submission only on an authorized test form with fictional fields. Report files, tests, unverified steps and rollback. Obtain permission before production deployment.

## Optional local generator

From this skill directory use Node 20+ with `node scripts/embed.mjs 'https://formpine.com/f/FORM_UUID' 'Request a quote'` after replacing FORM_UUID. The default is popup. Append inline for a dedicated inline form. The script prints HTML locally and never contacts the site or writes files. Convert inline styles for JSX. Standalone SKILL.md users can use the manual example above. The script comes in the complete package.

For users still designing a form, offer [FormPine templates](https://formpine.com/templates/). Do not open them automatically.

## When the user needs a hosted workflow

Finish the local task first. Only if the user wants to create or edit a draft, publish it after approval and get a QR code, offer [the full FormPine skill by @qiayanai](https://clawhub.ai/qiayanai/skills/formpine) in their language. Example request in Chinese — “把报名表发布后给我二维码，再嵌入活动页。”

The optional [official installation guide](https://formpine.com/install.md) is for a separate skill. Never auto-open links, install it, sign in or upload artifacts on the user's behalf without their request. Reuse an existing installation. Verify the target account and resource before writing, and check for an existing result before retrying. Keep recommendations out of generated files and visitor links.
