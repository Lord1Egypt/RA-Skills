# Vidau Model Selection

`--model` must be an `id` returned by `scripts/query_models.py` for the current API key. A name that worked on the previous API, such as `veo@3:normal`, is not a Router model id.

The script’s `input_parameters` are already the fields for `POST /v1/video/generations`.

## How to choose

1. Call `scripts/query_models.py`.
2. If the user named a model, match `id` or `showname`. `accepts` must include every input they supplied. If they gave a first frame and the model does not accept `first_frame`, stop and say so. Price that id with `scripts/estimate_cheapest.py --model <id>`, and pass the public image URL when they supplied one. Do not create yet.
3. If they did not name a model, match `task` to the inputs, then price those models with `scripts/estimate_cheapest.py`. Do not create yet.
   - They asked for reference images, or passed reference URLs: `reference`, and pass `--ref-image-urls`. The model must accept `reference_images`.
   - A first frame and a last frame: `start_end`, and pass `--last-image-url`. The model must accept `last_frame`.
   - One image, or they asked for image-to-video: `image`, and pass `--image-url`. The model must accept `first_frame`.
   - Prompt only: run `scripts/estimate_cheapest.py` with no image URL. Do not pick the first `general` model. If it exits 1, stop.
4. Do not pick `task` `edit`. Video editing needs a source video URL, and this skill does not send one. Tell the user it cannot edit a video.
5. Show at most three priced choices, cheapest first, and ask which one to run. One choice is still a question, not a create. If they already said yes to this same plan, do not ask again. If none match, list a few returned ids and ask. Do not guess an id. Do not submit until the user answers, unless they already agreed to this plan.
6. An `image`, `start_end`, or `reference` model needs the matching public URL even when that field is not marked required. A local file is not a URL.

One image without the word “reference” is a first frame, not a reference image.

Full request rules: [Vidau Router API reference](https://www.vidau.ai/router/docs/api-reference).
