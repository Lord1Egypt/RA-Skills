---
name: kling
description: "Generate images and video with Kling through RunAPI. Use when the user asks an agent for Kling standard images, image series, ecommerce or webpage long images, video generation, or video editing. Default to the RunAPI CLI for one-off generation; use SDKs only when the user is integrating RunAPI into an app or backend."
documentation: https://runapi.ai/models/kling.md
provider_page: https://runapi.ai/providers/kuaishou.md
catalog: https://runapi.ai/models.md
metadata:
  openclaw:
    homepage: https://runapi.ai/models/kling
    requires:
      bins:
      - runapi
    install:
    - kind: brew
      formula: runapi-ai/tap/runapi
      bins:
      - runapi
    envVars:
    - name: RUNAPI_API_KEY
      required: false
      description: Optional RunAPI API key; agents should prefer environment auth or saved CLI config. Browser login is interactive fallback only.
---

# Kling on RunAPI

Retired versions below are historical references only. Do not select them for a new request.

## Choose route

- For a one-off artifact or result, use the registered `kling` service in the `runapi` CLI. If the installed command catalog does not list it, stop and report the missing service instead of inventing a command.
- For an app, backend, worker, library, webhook pipeline, or production codebase, go directly to **Integrate with SDK**. Never shell out to the CLI as the production runtime.

## Discover contract

Authenticate, then inspect the installed command catalog and the selected operation's current contract:

```shell
runapi auth status > auth.json
jq -e '.authenticated == true' auth.json
runapi kling --help
runapi kling <operation> --help
curl --fail --location https://runapi.ai/docs/api/kling/<operation>.md --output contract.md
```

If authentication is false, stop before submitting. Ask the user to provide a valid `RUNAPI_API_KEY`, or import a user-provided key from stdin with `runapi auth import-token --token -`; use interactive browser login only when the user explicitly requests it. Choose `<operation>` only from service help. Treat command help as authoritative for the installed operation, model, and top-level field roster. Treat its API Reference as authoritative for the complete request schema, nested fields, conditional rules, task behavior, and response variants. If the two surfaces disagree, stop and report the contract mismatch instead of guessing.

## Build request

Create `request.json` as valid JSON using only fields accepted by the discovered operation contract. For the chosen model and values, evaluate every applicable conditional rule as a set: satisfy every required field, omit every forbidden field, and stop on unresolved contradictions.

Traverse nested objects and arrays before execution. Close every relationship stated by the discovered contract, including uniqueness constraints and cross-references between nested values.

For a discovered local media input, including file-typed fields and top-level media URL fields, put an agent-readable local file path directly in `request.json`. The CLI consumes file fields as declared and uploads local paths in top-level media URL fields. Use `runapi files create` only when the user needs a reusable URL, provides Base64, or the discovered contract explicitly requires a separate upload.

Semantic invariants:
- Kling 4.0 image tasks return ordered `images`, including a complete series in one task. 8k output is JPEG. Use `text-to-image` for both `kling-v4-image` and `kling-v4-long-image`.
- Standard image references use ordered `source_image_urls` as `@image_N` and named `elements` as `@name`. Names are case-insensitively unique, reserve `image_N` and `object_N`, and match the longest supplied name. Letters, digits, or underscores immediately after an English name do not terminate its reference.
- Long image prompts treat `@` followed by letters, digits, underscores, or Chinese characters as a reference, including emails and handles. Use a full-width `＠` or a space after `@` for literal text. Supply the referenced image before using `@style`, `@subject`, or `@image_N`.
- For Kling 3.0 multi-shot, use `multi_shots: true`. `shot_type` accepts `custom` or `automatic` and defaults to `custom` only in multi-shot mode. Omit `shot_type` for single-shot requests.
- Custom storyboards require 1-6 `multi_prompt` shots with integer durations from 1-12 seconds. Their sum must equal the total `duration_seconds` from 3-15, default 5. Each shot prompt allows 500 effective characters, with each named `@element` reference counting as 37.
- Automatic storyboarding requires `prompt` and omits `multi_prompt`. `enable_sound` is optional for multi-shot requests.

Validate the file before sending it:

```shell
jq empty request.json
```

## Execute

Submit exactly once and persist the task response before waiting:

```shell
runapi kling <operation> --async --input-file request.json > task.json
task_id="$(jq -er '.id' task.json)"
```

For a one-off result, immediately wait for that same task and save the complete JSON response. This blocking wait is the default:

```shell
runapi wait "$task_id" --service kling --action <operation> > result.json
```

Only when the user explicitly asks for background execution, polling, or webhook integration may you stop after validating `task.json`. Report the task id and do not claim that the deliverable is complete.

## Verify

A success status is not the deliverable. Read and validate the complete response according to the discovered result contract. Preserve the complete non-media result in the exact requested format, including JSON, text, SRT, or VTT.

For every requested media deliverable listed anywhere in the response, download all of them rather than returning only the first URL. Before downloading, derive its expected MIME type or family from response metadata when present, then the selected output format, then an unambiguous result field such as `videos`, `images`, or `audios` in the API Reference. The Catalog-declared fallback families for this skill are `image/*` or `video/*`. Stop only when no single expected type or family can be established from those sources.

For every downloaded file, require both a non-empty file and the expected MIME type or family:

```shell
curl --fail --location <deliverable-url> --output <downloaded-file>
for file in <downloaded-files>; do
  expected_mime=<expected-MIME-or-family-pattern-for-this-file>
  test -s "$file"
  [[ "$(file --brief --mime-type "$file")" == $expected_mime ]]
done
```

Do not report completion when any requested deliverable is missing, empty, or has an unexpected MIME type. Record `Skill Conformance` separately from `Task Outcome` so a service failure does not hide whether this recipe was followed.

## Recover or stop

- Correct a request shape at most once, and only when the discovered contract or returned validation error identifies the correction.
- Retry a transient transport failure at most once, and only when evidence confirms that no task was created, no billing occurred, and retrying is safe.
- If waiting times out or loses transport after `task.json` exists, preserve the error and rerun `runapi wait` for that same task at most once. Never submit a replacement task.
- On a terminal RunAPI or service failure, preserve the task/error evidence and stop. Keep the selected model and capability, and do not submit another paid request without user authorization.
- If the contract is missing a fact required to build or verify the request, stop and report the contract gap. Do not turn a product defect into a permanent skill workaround.

## Integrate with SDK

Use this route only for application or production-code integration. Open the current RunAPI SDK reference below, select the package for the target language and `Kling`, and confirm its install command, client methods, request types, response types, and error classes before coding. Build the request from the same discovered product contract and apply the same deliverable verification and stop rules. Do not invoke `runapi` as a subprocess from production code.

## References

- Model overview, pricing, and rate limits: https://runapi.ai/models/kling.md
- Provider overview: https://runapi.ai/providers/kuaishou.md
- Full model catalog: https://runapi.ai/models.md
- SDK integration: https://github.com/runapi-ai/kling-sdk

## Variants
- `kling-3.0`: https://runapi.ai/models/kling/3.0.md
- `kling-ai-avatar-pro`: https://runapi.ai/models/kling/ai-avatar-pro.md
- `kling-ai-avatar-standard`: https://runapi.ai/models/kling/ai-avatar-standard.md
- `kling-o1`: https://runapi.ai/models/kling/o1.md
- `kling-v2.1-master-image-to-video`: https://runapi.ai/models/kling/v2.1-master-image-to-video.md
- `kling-v2.1-master-text-to-video`: https://runapi.ai/models/kling/v2.1-master-text-to-video.md
- `kling-v2.1-pro`: https://runapi.ai/models/kling/v2.1-pro.md
- `kling-v2.1-standard`: https://runapi.ai/models/kling/v2.1-standard.md
- `kling-v2.5-turbo-image-to-video-pro`: https://runapi.ai/models/kling/v2.5-turbo-image-to-video-pro.md
- `kling-v2.5-turbo-text-to-video-pro`: https://runapi.ai/models/kling/v2.5-turbo-text-to-video-pro.md
- `kling-v2.6`: https://runapi.ai/models/kling/v2.6.md
- `kling-v3-omni`: https://runapi.ai/models/kling/v3-omni.md
- `kling-v3-omni-edit`: https://runapi.ai/models/kling/v3-omni-edit.md
- `kling-v3-omni-reference`: https://runapi.ai/models/kling/v3-omni-reference.md
- `kling-v3-turbo-image-to-video`: https://runapi.ai/models/kling/v3-turbo-image-to-video.md
- `kling-v3-turbo-text-to-video`: https://runapi.ai/models/kling/v3-turbo-text-to-video.md
- `kling-v4-flash-keyframe-to-video`: https://runapi.ai/models/kling/v4-flash-keyframe-to-video.md
- `kling-v4-flash-reference-to-video`: https://runapi.ai/models/kling/v4-flash-reference-to-video.md
- `kling-v4-image`: https://runapi.ai/models/kling/v4-image.md
- `kling-v4-keyframe-to-video`: https://runapi.ai/models/kling/v4-keyframe-to-video.md
- `kling-v4-long-image`: https://runapi.ai/models/kling/v4-long-image.md
- `kling-v4-reference-to-video`: https://runapi.ai/models/kling/v4-reference-to-video.md

## Retired references
- `kling-ai-avatar-v1-pro` (retired 2026-10-14): https://runapi.ai/models/kling/ai-avatar-v1-pro.md
  This model ID is not mapped to another model.
- `kling-v1-avatar-standard` (retired 2026-10-14): https://runapi.ai/models/kling/v1-avatar-standard.md
  This model ID is not mapped to another model.

New requests for these versions return HTTP 410 before task creation or balance deduction. Existing task IDs remain queryable through the task-status API. Do not retry task creation with a retired model ID.
