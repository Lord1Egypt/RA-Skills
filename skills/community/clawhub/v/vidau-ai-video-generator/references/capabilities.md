# Model List and Parameter Checks

Before creating a task, call `scripts/query_models.py`. It requests `GET /v1/models?categories=video/generations`, caches the raw response for 10 minutes, and prints a short list for `POST /v1/video/generations`.

Native request schemas are not in the script output. Do not search the output for `content`, `ratio`, `parameters.resolution`, `inputs`, or `images`.

## Response

```json
{
  "object": "list",
  "data": [
    {
      "id": "YOUR_MODEL_ID",
      "showname": "YOUR_MODEL_ID",
      "task": "general",
      "accepts": ["text", "first_frame"],
      "input_parameters": []
    }
  ]
}
```

- **id**: The only model value to pass as `--model`.
- **task**: `text`, `image`, `start_end`, `reference`, `edit`, or `general`.
- **accepts**: Inputs the compatible create call can carry.
- **input_parameters**: Compatible fields only. An item may include `options`, `default`, `minimum`, `maximum`, and `max_items`.

## Checks before create_task

These checks prepare the plan. Show the plan and wait for a yes. Do not submit until the user confirms.

1. Find the `data` item whose `id` matches. If the user named a model and it is missing, do not invent an id. Show ids from the list.
2. Check resolution, aspect ratio, and duration against that item’s `options` when `options` is present. Copy the value exactly, including letter case. `create_task.py` enforces this when the current API key’s model cache is present.
3. If the user’s value is not allowed, stop and list the allowed values. Ask which one they want. Do not change the user’s choice.
4. If the user omitted the field and `default` is present, send that default unchanged. Do not do this for `generate_audio`. For an image task, do not send `aspect_ratio` unless the user chose a ratio. Omit that field unless the user asked for audio or for no audio. `true` or `false` in a response is not whether the video file has an audio track. Say the clip is silent only when the request sends `false`.
5. If `input_parameters` is empty, or a field other than resolution is not listed, omit that field. Do not invent a value for it.
6. `create_task.py` always requires `--resolution`. If the user did not choose a resolution and that field has no default, ask the user. Do not submit without one.

Allowed values differ by model. Do not reuse `720p`, `1080p`, or `16:9` from another model.

Model choice rules: [models.md](models.md).
