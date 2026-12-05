# Create Task Parameters

Parameters for `create_task.py`. The script posts them to `POST /v1/video/generations`.

Read allowed values from `query_models.py`. When `options` is present, a listed value is allowed even if it falls outside `minimum` or `maximum`. Use `minimum` and `maximum` only when `options` is absent or empty. Copy an option exactly, including letter case. Do not copy `720p`, `8`, or `16:9` from a different model. When the user omits a field and that field has `default`, send the default as printed. Do not do this for `generate_audio`. For an image task, do not send `aspect_ratio` unless the user chose a ratio. Pass an integer default, including `-1`, with `--duration`. Pass `adaptive` with `--resolution` or `--ratio`. `--resolution` is always required. If `input_parameters` is empty, or a field other than resolution is missing, omit that field.

## Required

| Parameter | Sent as | Notes |
|-----------|---------|-------|
| `--prompt` | `prompt` | Text description |
| `--model` | `model` | Public `id` from `query_models.py` |
| `--resolution` | `resolution` | Always required. A value from that model’s compatible `options`, or its `default`. If there is no default, ask before running the script |

## Optional

| Parameter | Sent as | Notes |
|-----------|---------|-------|
| `--ratio` | `aspect_ratio` | User value, or that field’s `default` except on an image task. An image task sends this only when the user chose a ratio, including `adaptive` |
| `--duration` | `duration` | Integer seconds, user value or that field’s integer `default`, including `-1`. Do not pass `adaptive` here |
| `--image-url` | `first_frame.url` | Public image URL. Omit for text-only. Required for an image task |
| `--last-image-url` | `last_frame.url` | Public image URL. Omit unless the task is a first and last frame |
| `--ref-image-urls` | `reference_images[].url` | Public image URLs. Omit unless the task is reference images. Do not exceed `max_items` |
| `--generate-audio` | `generate_audio` | Omit when the user did not mention audio. Send `false` when they asked for no audio, and `true` when they asked for audio. Do not copy a model `default` into this field. `true` or `false` in a response is not whether the file has an audio track. Say the clip is silent only when this request sends `false` |
| `--negative-prompt` | `negative_prompt` | Pass only when this model lists the field. Seedance does not advertise it on the compatible endpoint |
| `--seed` | `seed` | Pass only when this model lists the field. Seedance does not advertise it on the compatible endpoint |
| `--generation-mode` | `generation_mode` | Omit. The script sends it only when the cached model has a mode that matches the images. If the script stops and lists modes, ask the user which one, then pass that value |

Image fields must already be public URLs. This skill does not upload local files. If the user only has a local file, ask for a public URL.

Full reference: [Vidau Router API](https://www.vidau.ai/router/docs/api-reference).
