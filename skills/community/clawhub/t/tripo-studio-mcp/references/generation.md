# Image and model generation

| Starting input and goal | Tool and prerequisites |
| --- | --- |
| Text description for a new model | `tripo_text_to_model` with `prompt_text`. Preserve the subject, style, and explicit constraints. |
| One existing image asset | Use its supplied `image_id` for the first call unless it is known to be generated. If the adapter says it needs an uploaded input, use the handoff below. |
| One local reference image | Follow [image upload](delivery.md), then pass the grant's `object_key` as `image_key` to `tripo_image_to_model`. |
| Multiple views of the same subject | `tripo_multiview_to_model`. Supply `front` plus at least one of `left`, `right`, or `back`. Each field takes an image asset ID or an uploaded object key when supported. |
| Local model file | Follow [model upload and import](delivery.md). |

For single-image tools use exactly one of the supported image ID and upload-key fields. A view label, task ID, local path, or URL cannot substitute for either.

Product aliases use Smart Mesh P1 for Nexus v1 and P2 for Nexus v2.
When the connected schema advertises them, map P1 to
`Nexus-v1.0-20260214` and P2 to `Nexus-v2.0-20260801`, with
`family: smart_mesh`. Keep the user's explicit topology and face count.
Consult the schema if an advertised version differs.

The three modeling tools require explicit `family`, `model_version`, and `texture`. Choose a family and version that meet the request. The current contract pairs HD with releases such as `v3.5-20261108`, `v3.1-20260211`, `v3.0-20250812`, and `v2.5-20250123`, and Smart Mesh with `Nexus-v2.0-20260801` (P2) and `Nexus-v1.0-20260214` (P1). Confirm the connected schema and version-specific constraints. In particular:

- Use the `face_limit`, topology (`quad`), and `geometry_quality` defaults and ranges below. A requested `face_limit` is a target budget, not a guaranteed output face count. When `face_limit` is omitted on a known version, MCP fills the documented default below. For a low-poly asset or a specific downstream topology budget, set an explicit supported `face_limit` and `quad`. Ask which constraint can change if the requested count is outside the allowed range.

| Model (`model_version`) | Family | Topology (`quad`) | `geometry_quality` | Default `face_limit` | Allowed `face_limit` range |
| --- | --- | --- | --- | --- | --- |
| HD v3.5 (`v3.5-20261108`) | `hd` | Triangles only (`false`/omit) | `standard` (default) | 2,000,000 | 20,000–2,000,000 |
| HD v3.5 (`v3.5-20261108`) | `hd` | Triangles only (`false`/omit) | `detailed` | 5,000,000 | 20,000–5,000,000 |
| HD v3.1 (`v3.1-20260211`) | `hd` | Triangles (`false`/omit) | `standard` (default) | 1,000,000 | 20,000–1,000,000 |
| HD v3.1 (`v3.1-20260211`) | `hd` | Triangles (`false`/omit) | `detailed` | 2,000,000 | 20,000–2,000,000 |
| HD v3.1 (`v3.1-20260211`) | `hd` | Quads (`true`) | `standard` (default) or `detailed` | 10,000 | 500–50,000 |
| HD v3.0 (`v3.0-20250812`) / HD v2.5 (`v2.5-20250123`) | `hd` | Triangles (`false`/omit) | Omit (unsupported) | 1,000,000 | 20,000–1,000,000 |
| HD v3.0 (`v3.0-20250812`) / HD v2.5 (`v2.5-20250123`) | `hd` | Quads (`true`) | Omit (unsupported) | 10,000 | 500–50,000 |
| Smart Mesh P2 (`Nexus-v2.0-20260801`) | `smart_mesh` | Quads (`true`/omit — default) | Omit (unsupported) | 5,000 | 500–20,000 |
| Smart Mesh P2 (`Nexus-v2.0-20260801`) | `smart_mesh` | Triangles (`false`) | Omit (unsupported) | 5,000 | 500–25,000 |
| Smart Mesh P1 (`Nexus-v1.0-20260214`) | `smart_mesh` | Triangles only (`false`/omit) | Omit (unsupported) | 5,000 | 500–20,000 |

- HD v3.5 and Smart Mesh P1 support triangles only (`quad: true` is rejected). `geometry_quality` (`standard` or `detailed`, defaulting to `standard`) is supported only on HD v3.1 and HD v3.5; omit it for HD v3.0, HD v2.5, and Smart Mesh.
- Send an explicitly requested `symmetry: true` or `false` only for Smart Mesh Nexus v2. Omit it for HD and Nexus v1. If symmetry is required for an unsupported version, ask whether switching to Nexus v2 is acceptable.
- With `texture: false`, omit `pbr`, `texture_quality`, and `delight`. Passing `false` for a boolean field still counts as supplying it. HD generation with `generate_parts: true` requires `texture: false` and an explicit `segmentation_granularity`. Ask whether to prioritize parts or texture if the user requests both in one generation.
- Do not infer that every field in a shared schema works for every family. HD-only options include negative text prompts and geometry quality. If the connected tool cannot represent a user requirement, explain it or ask about an acceptable alternative.

For example, an untextured HD model from a prompt on a connection advertising this version:

```json
{
  "prompt_text": "A chunky toy-style lighthouse with a wide circular base",
  "family": "hd",
  "model_version": "v3.1-20260211",
  "texture": false,
  "idempotency_key": "<stable key for this operation>"
}
```

Call `tripo_text_to_model` with those arguments after substituting the actual key. For other modeling inputs, use the appropriate tool and input field instead. Poll `tripo_get_model_task` by `task_id`. Once it succeeds, use each needed `model_id` from `model_ids` with `tripo_get_model_asset`.

## Image preprocessing and four-view handoff

- `tripo_generate_multiview_images` produces views from one source image. Use `image_id` or the upload's `image_key`, as supported.
- `tripo_upscale_image` and `tripo_split_image` use `image_id` or the upload's `resource_key`, as supported.
- Follow each image task with `tripo_get_image_task`. After success, read its `image_ids` with `tripo_get_image_asset`.
- Match each view by `result_key`. Slot numbers, file order and filenames do not establish direction. If the images visibly contradict their labels, ask the user to verify the mapping before submitting. Keep the image task ID and affected labels for troubleshooting.

### Use generated images as model inputs

An existing or delivered image ID alone does not establish its origin. If
the source is unknown, use the supplied ID and let the adapter validate it
before submitting work. If the source is known to be generated or the
adapter requests re-upload, follow the upload handoff.

Check the destination tool's description. If it requires images backed by
uploads, use `tripo_get_image_asset` to obtain each generated image's
`download_url`. Download the bytes, follow [image upload](delivery.md), and
pass the grant's `object_key` as `image_key` or the corresponding view
field. An `image_id` field may accept only uploaded inputs. If the connected
tool accepts generated IDs, pass the verified IDs directly. Image
preprocessing has its own input contract.

If the host cannot download and PUT the bytes, ask for uploaded keys or
files and pause the dependent step. If a model tool already returned a
definite `invalid_asset` with re-upload guidance, re-upload the input before
submitting the corrected request. If acceptance is unclear, recover the
original request first.

Use [Recovery](recovery.md) for pending or uncertain tasks.

For an advice-only request about already contradictory view labels, explain the
mismatch using the supplied labels and task ID and ask for corrected inputs or
a verified mapping without calling tools.

If the user says the front view or every additional view is unavailable,
multiview modeling is blocked. Ask for the missing required view and stop;
do not search for unrelated assets or substitute another input workflow unless
requested. A missing prerequisite is not permission to discover replacements.

Check whether required view inputs exist before any asset discovery. A declared
missing front or additional view ends that branch; listing assets does not cure
a missing input or authorize substitutes. Advice about a reported label mismatch
uses the supplied evidence without querying tasks or assets. Request a corrected
mapping only when needed to continue a separately authorized modeling step.

Task and asset metadata describe labels, not image pixels. A user-reported
contradiction already blocks modeling; do not re-read metadata to reconfirm it.
Ask for corrected inputs or mapping. Perform visual inspection only when
explicitly requested and supported by the host's viewer.

Before a generated-image upload handoff, establish that the host can download
bytes and PUT them to an upload grant. If these capabilities are absent, briefly
ask for an uploaded key or file and pause before asset fetches or grants. Do not
speculate about unavailable transfer tools. An explicit self-upload request may
instead use the private grant handoff described in Delivery.
