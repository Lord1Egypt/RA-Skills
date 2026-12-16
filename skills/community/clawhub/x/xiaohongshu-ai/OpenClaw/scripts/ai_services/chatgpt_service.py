import json
from pathlib import Path
from typing import Any

from . import GenerationError, extract_response_text, save_png

DEFAULT_TEXT_MODEL = "gpt-5-mini"
IMAGE_MODEL = "gpt-image-2"
DEFAULT_IMAGE_SIZE = "1024x1536"
DEFAULT_IMAGE_QUALITY = "high"


def generate_content(
    client: Any,
    system_prompt: str,
    user_prompt: str,
    content_schema: dict[str, Any],
    text_model: str | None = None,
) -> dict[str, Any]:
    response = client.responses.create(
        model=text_model or DEFAULT_TEXT_MODEL,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "xhs_note",
                "schema": content_schema,
                "strict": True,
            }
        },
    )
    return json.loads(extract_response_text(response))


def generate_image(
    client: Any,
    prompt: str,
    output_path: Path,
    size: str | None = None,
    quality: str | None = None,
) -> None:
    response = client.images.generate(
        model=IMAGE_MODEL,
        prompt=prompt,
        size=size or DEFAULT_IMAGE_SIZE,
        quality=quality or DEFAULT_IMAGE_QUALITY,
        output_format="png",
        background="opaque",
        n=1,
    )
    response_data = response.model_dump() if hasattr(response, "model_dump") else response
    data = response_data.get("data") or []
    if not data or not data[0].get("b64_json"):
        raise GenerationError("图片模型没有返回 b64_json")
    save_png(data[0]["b64_json"], output_path)
