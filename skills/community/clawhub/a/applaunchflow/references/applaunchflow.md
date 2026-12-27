# AppLaunchFlow production workflow

## Connect and resolve the target

Use the connected AppLaunchFlow tools for production in its workspace. The [official ChatGPT plugin](https://chatgpt.com/plugins/plugin_asdk_app_6a7ba484063481919e57818427551c55)
uses the hosted service. For other clients, connect to the Streamable HTTP URL
and sign in through the browser's OAuth flow. [Setup guide](https://dashboard.applaunchflow.com/docs/mcp).

```text
https://mcp.applaunchflow.com/mcp
```

When the user asks to configure a client, the supported helpers are
`npx -y applaunchflow connect codex` and `npx -y applaunchflow connect claude`.
Use a client-native connection when appropriate. If the connector is
unavailable, continue with any local preparation, copy, or storyboard work
the user requested and give the appropriate connection or editor link.

1. Use `list_projects` and `get_project` to resolve the user's project. Reuse the
   matching project. Use the [project guide](project-workflows.md) for cross-feature work. Create one only when a new project fits the request.
2. For edits, use `list_variants` with the requested content type and retain
   the returned variant ID throughout. Keep the target locale, store,
   device family, and format explicit wherever the schema supports them.
3. Use `get_capabilities` and the tools and input schemas exposed by the
   current host. The local and hosted integrations can expose different
   functions. If a tool is missing, give the relevant returned dashboard link
   and identify that step. For field-level detail, see the
   [AppLaunchFlow connector skill](https://github.com/ynnickw/applaunchflow-mcp/tree/main/plugins/claude/skills/applaunchflow).

## Bring in real source assets

- Reuse captures and clips from `list_assets`, `list_source_screenshots`, and
  `list_video_recordings`. If the asset list is truncated, pass `nextOffset` as
  `offset` before concluding a file is missing. Keep project-relative asset paths in the order you
  want the product to be shown. Use the paths returned by tools for bindings.
- Transfer local files through the AppLaunchFlow asset uploader or an
  authorized transfer supported by the host. The hosted `upload_screenshots`
  and `upload_asset` tools take HTTPS sources or base64 data when exposed.
  A local file path works only with a local transport that advertises it.
  Use the uploader when the agent cannot transfer the file. Keep upload
  grants and credentials out of the conversation.
- Use `upload_asset` with `recording-library` for device-demo screen
  recordings or `promo-media` for video/audio footage used in promo scenes.
  Upload fresh files at fresh paths when existing designs must stay intact.
  Overwriting a shared asset path changes every design that refers to it.
- For requested locale uploads, reuse folders by explicit locale, device,
  and platform metadata from `list_asset_folders`. If needed,
  `create_asset_folder` accepts a stable caller-supplied folder UUID. Pass the
  matching `folderId` when the upload accepts it. Otherwise move the successful
  upload paths into the matching folder. Use the ordered primary-locale assets
  for the shared design. Then assign the other languages' captures to the
  matching layouts using the screenshot guide.
- On partial upload, inspect the per-file paths and folder assignment status.
  Move successful uploads whose folder assignment failed, and upload only
  the missing files. Inspect project state after an uncertain write before
  retrying. Asset upload and layout assignment are separate operations.

## Review designs and return results

- For original screenshot compositions, follow the [custom design guide](custom-screenshots.md).
  Use `preview_layout` to inspect drafts without creating a variant.
- Start a new catalog generation only when the user wants template choices. In clients
  that separate preparation from displaying a gallery, present the prepared
  picker or browser link before waiting for the user's choice. For a browsing
  request, stop at the gallery before selection.
  Confirming a screenshot style saves and activates the new variant.
  Retain the old variant and keep its active status when the user requests it.
  Once a picker has saved the choice, verify it through the returned variant.
- Use the live editor reference and read the current design before changing it.
  Pass the fresh receipt for the same target when required. On conflict,
  reread and apply the smallest requested change to the current version.
- Inspect the rendered preview. A saved design or widget display by itself
  provides evidence of saved state. For visual claims, use the rendered result
  or tell the user which preview they can inspect in the editor.
- Check `get_plan_usage` before exports. If plan access or allowance is
  insufficient, send the saved variant link and ask the user to choose
  **Export** in the dashboard. Use `error.recovery.dashboardUrl` after a
  rejected export. Dashboard credits are separate from API usage. Request
  final files only when needed. Use a stable idempotency key where supported
  and poll the existing job after an uncertain response. Return the succeeded
  artifact or editor link, along with any blocked formats or locales. For
  store submission, the user can continue in the publishing surface after
  reviewing the exported assets.
