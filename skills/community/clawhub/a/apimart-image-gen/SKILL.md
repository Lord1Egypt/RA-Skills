---
name: apimart-image-gen
description: Generate images from a text prompt with APIMart's image models (default z-image-turbo) and save them locally. Handles the async task flow - submit, poll, download before the result URL expires.
version: 1.0.2
metadata:
  openclaw:
    requires:
      env:
        - APIMART_API_KEY
      bins:
        - python3
    primaryEnv: APIMART_API_KEY
    envVars:
      - name: APIMART_API_KEY
        required: true
        description: APIMart API key, sent as a Bearer token to api.apimart.ai. Usage is billed to your APIMart balance.
    emoji: "🖼️"
    homepage: https://apimart.ai
---

# APIMart Image Generation

Turn a prompt into an image file on disk using an image model hosted on [APIMart](https://apimart.ai), an OpenAI-compatible API platform for text, image, video and audio models.

## When to use

- The user asks for an image (illustration, product shot, poster, icon draft) and wants the file saved locally.
- The user already has an APIMart account and API key.

## Requirements

- `APIMART_API_KEY` must be set. Create a key in the APIMart dashboard (Keys page). Every generation is a paid request billed to that account; failed tasks are not charged.
- `python3` (standard library only, nothing to install).

## How it works

APIMart image generation is asynchronous:

1. `POST https://api.apimart.ai/v1/images/generations` returns a `task_id`.
2. `GET https://api.apimart.ai/v1/tasks/{task_id}` is polled until the status is `completed`, `failed` or `cancelled`.
3. The result URLs expire, so the script downloads every image immediately.

## Usage

```bash
python3 scripts/generate.py "a red fox reading a newspaper in a cafe, watercolor"
```

Options:

| Flag | Default | Meaning |
|---|---|---|
| `--model` | `z-image-turbo` | Image model id |
| `--size` | `1:1` | Aspect ratio: `1:1`, `4:3`, `3:4`, `16:9`, `9:16`, `3:2`, `2:3` |
| `--resolution` | not sent | Resolution tier, `1K` or `2K` for z-image-turbo |
| `--param KEY=VALUE` | none | Extra model-specific field; VALUE is parsed as JSON when possible. Repeatable |
| `--out` | `apimart-images` | Output folder |
| `--timeout` | `300` | Seconds to wait for the task |

Example with options:

```bash
python3 scripts/generate.py "minimal line-art logo of a paper plane" \
  --size 16:9 --resolution 2K --out ./images
```

The script prints JSON with the task id, saved file paths, the charged cost in USD and the elapsed seconds. Show the user the file path(s) and the cost.

## Default model

`z-image-turbo` is a fast, low-cost text-to-image model that understands English and Chinese prompts and returns one image per request at 1K or 2K. Model details and pricing: [Z-Image-Turbo on APIMart](https://apimart.ai/model/z-image-turbo).

Other APIMart image models use the same submit-and-poll flow but have their own fields. Check the model's API reference before passing `--model` and `--param` for a different model.

## Errors

- `HTTP 401`: the key is missing or wrong.
- `HTTP 402`: the APIMart balance is too low.
- `Task ... failed`: the error message from the task is printed; nothing is charged.
- Timeout: the task id is printed so it can be checked later.

## Notes

- Prompts and generated images are sent to and returned by APIMart's API. Don't include confidential data in prompts.
- The API key is only sent to `api.apimart.ai` (the host is fixed in the script, and redirects on authenticated calls are refused) and is never printed.
- Images are written only inside the `--out` folder; file names come from the validated task id.
