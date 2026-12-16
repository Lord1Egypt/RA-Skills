import json
import os
from pathlib import Path
from typing import Any

from . import GenerationError, extract_response_text, save_png

DEFAULT_TEXT_MODEL = "doubao-seed-2-0-pro-260215"
IMAGE_MODEL = "doubao-seedream-4-5-251128"
DEFAULT_IMAGE_SIZE = "2K"
DEFAULT_WATERMARK = os.getenv("XHS_VOLCENGINE_WATERMARK", "false").lower() in {"1", "true", "yes", "on"}


def generate_content(
    client: Any,
    system_prompt: str,
    user_prompt: str,
    content_schema: dict[str, Any],
    text_model: str | None = None,
) -> dict[str, Any]:
    prompt = (
        f"{system_prompt}\n\n"
        f"{user_prompt}\n\n"
        "只返回一个 JSON 对象，不要输出 Markdown 或解释。JSON 必须符合这个 schema：\n"
        f"{json.dumps(content_schema, ensure_ascii=False)}"
    )
    response = client.responses.create(
        model=text_model or DEFAULT_TEXT_MODEL,
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": prompt,
                    },
                ],
            }
        ],
    )
    return json.loads(extract_response_text(response))


def generate_image(
    client: Any,
    prompt: str,
    output_path: Path,
    size: str | None = None,
    watermark: bool | None = None,
) -> None:
    events = client.images.generate(
        model=IMAGE_MODEL,
        prompt=prompt,
        size=size or DEFAULT_IMAGE_SIZE,
        response_format="b64_json",
        stream=True,
        extra_body={
            "watermark": DEFAULT_WATERMARK if watermark is None else watermark,
            "sequential_image_generation": "auto",
            "sequential_image_generation_options": {
                "max_images": 1,
            },
        },
    )

    image_b64 = None
    for event in events:
        if event is None:
            continue
        if isinstance(event, dict):
            event_type, event_b64 = event.get("type"), event.get("b64_json")
        else:
            event_type = getattr(event, "type", None)
            event_b64 = getattr(event, "b64_json", None)
        if event_b64 and event_type in {"image_generation.partial_succeeded", "image_generation.completed", None}:
            image_b64 = event_b64

    if not image_b64:
        raise GenerationError("火山引擎图片模型没有返回 b64_json")
    save_png(image_b64, output_path)
