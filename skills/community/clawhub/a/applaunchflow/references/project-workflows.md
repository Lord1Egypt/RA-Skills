# Project workflows

## Inspect existing work

Use `get_capabilities` with the project ID for workflows and dashboard links.
Check the tools exposed by this host before promising a result. Use
`get_project` for the app brief, linked stores, fonts, platform and device
counts, access role, missing items and active variants. Verify claims against
the product. The ready flags and completion percentage are legacy values. Check
the project hub for publication status by store.

Use `list_variants` for the relevant content type. Each type has its own IDs.

| Content type | Inspect before editing |
| --- | --- |
| screenshots | `list_translations`, then `get_layout` with the exact saved language |
| socialGraphics | `get_graphics`, then `get_graphics_format` for the intended language and size |
| promoVideo | `get_promo_video` for the selected language, including device demos |
| asoCopy | `get_store_listing` for source text and translations |
| website | `get_website` for the saved document and revision |
| appIcon | Check the variant and open Icon Composer for artwork edits |

Use `rename_variant` for labels. For an explicitly requested alternative,
duplicate the populated variant and edit the copy. Check capacity first.
Creating an empty variant can activate it if it is the first of its type.
Only switch the shared active selection or delete content on explicit request.

## Listing copy and keywords

Use `update_store_listing` for the requested fields and existing translations.
Read back the listing, check length and language, and preserve untouched fields.
Use `translate_store_listing` for new languages. Re-translation may overwrite
manual copy. Use `generate_store_listing` only when a new draft is wanted.
Publishing requires the store workflow in the dashboard.

Resolve the linked store app with `get_project`. Check `list_keywords` and
`list_keyword_competitors` by market. Use `get_keyword_history` for rank
history. Suggestions do not start tracking. Add or remove only requested
entries, then verify the resulting lists. Editing listing metadata and
changing tracking are separate operations.

## Website drafts

Read the website variant. Use `save_website_pages` for specified legal,
support, link and SEO fields. Empty strings clear fields. Use
`save_website_custom_page` for one Markdown page by slug. Pass the inspected
`updatedAt` as `expectedUpdatedAt` where supported. On conflict re-read
and reconcile. Verify with `get_website`. Check both `isPublished` and
`hasUnpublishedChanges`. Share Website Studio for site creation, design, domains or publishing.

## Resume and verify

For lost screenshot API job IDs use `list_release_renders`, match project,
variant and creation time, then use `get_release_render` for validation and
fresh download links. Cancel only the exact queued job requested with
`cancel_release_render`. For video preparation use `get_promo_video_generation`.
For video exports use `get_promo_video_export`. Preserve the original job IDs.
Check `get_plan_usage` before requesting any new export. If the remaining
allowance is insufficient, direct the user to Export on the saved design.
