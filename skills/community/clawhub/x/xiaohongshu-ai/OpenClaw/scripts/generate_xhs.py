#!/usr/bin/env python3
"""
从文字描述自动生成小红书内容，并用 AI 图片模型直接生成宣传图。

使用方法:
    python3 scripts/generate_xhs.py "你的产品/活动/知识点描述" -o ./output
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from ai_services import GenerationError, chatgpt_service, create_client, require_image_library, volcengine_service

MAX_BRIEF_CHARS = 32_000
DEFAULT_PROVIDER = os.getenv("XHS_PROVIDER") or os.getenv("XHS_IMAGE_PROVIDER")


CONTENT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "emoji",
        "title",
        "subtitle",
        "theme",
        "visual_prompt",
        "publish_desc",
        "cards",
        "tags",
    ],
    "properties": {
        "emoji": {"type": "string"},
        "title": {"type": "string"},
        "subtitle": {"type": "string"},
        "theme": {
            "type": "string",
            "enum": [
                "default",
                "playful-geometric",
                "neo-brutalism",
                "botanical",
                "professional",
                "retro",
                "terminal",
                "sketch",
            ],
        },
        "visual_prompt": {"type": "string"},
        "publish_desc": {"type": "string"},
        "cards": {
            "type": "array",
            "minItems": 0,
            "maxItems": 8,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["heading", "body"],
                "properties": {
                    "heading": {"type": "string"},
                    "body": {"type": "array", "minItems": 2, "maxItems": 6, "items": {"type": "string"}},
                },
            },
        },
        "tags": {"type": "array", "minItems": 4, "maxItems": 10, "items": {"type": "string"}},
    },
}


def content_prompts(description: str, image_count: int | None = None) -> tuple[str, str]:
    count_instruction = ""
    if image_count == 1:
        count_instruction = "用户要单张宣传图，只生成封面所需内容，cards 返回空数组。"
    elif image_count:
        body_count = max(0, image_count - 1)
        count_instruction = f"用户要 {image_count} 张宣传图，总数包含封面；cards 生成 {body_count} 页正文卡片。"

    system_prompt = (
        "你是资深小红书内容策划和视觉总监。根据用户输入生成适合小红书图文笔记的结构化内容。"
        "标题、正文、话题和所有图片文字都使用用户指定的语言与文字系统；未指定时沿用需求描述的语言。"
        "保留专有名称和用户明确要求的双语内容。标题不超过 20 个字符，副标题不超过 24 个字符。正文要口语化、信息密度高、"
        "适合生成竖版小红书宣传图，每页不要过长。visual_prompt 必须描述最终宣传图的"
        "视觉风格、主体、构图、配色和质感，不要要求生成 logo 或水印。不得虚构亲身体验、数据或承诺。"
        f"{count_instruction}"
    )
    user_prompt = f"用户输入描述：\n{description.strip()}"
    return system_prompt, user_prompt


def validate_content(content: dict, image_count: int | None) -> None:
    """Check both providers before spending credits on any image."""

    def text(value):
        return isinstance(value, str) and bool(value.strip())

    if not isinstance(content, dict) or set(content) != set(CONTENT_SCHEMA["required"]):
        raise GenerationError("文案字段异常，未生成图片")
    if (
        not all(text(content[key]) for key in ("title", "visual_prompt", "publish_desc"))
        or not all(isinstance(content[key], str) for key in ("emoji", "subtitle"))
        or len(content["title"]) > 20
        or len(content["publish_desc"]) > 1000
        or content["theme"] not in CONTENT_SCHEMA["properties"]["theme"]["enum"]
    ):
        raise GenerationError("标题、正文、主题或图片提示词不符合要求，未生成图片")
    tags, cards = content["tags"], content["cards"]
    if not isinstance(tags, list) or not 4 <= len(tags) <= 10 or not all(map(text, tags)):
        raise GenerationError("话题格式异常，未生成图片")
    if not isinstance(cards, list) or len(cards) > 8 or (image_count and len(cards) != image_count - 1):
        raise GenerationError("模型返回的卡片数量不符合要求，未生成图片")
    for card in cards:
        if (
            not isinstance(card, dict)
            or set(card) != {"heading", "body"}
            or not text(card["heading"])
            or not isinstance(card["body"], list)
            or not 2 <= len(card["body"]) <= 6
            or not all(map(text, card["body"]))
        ):
            raise GenerationError("卡片格式异常，未生成图片")


def image_jobs(content: dict[str, Any]) -> list[tuple[Path, str]]:
    jobs: list[tuple[Path, str]] = []

    typography = (
        "Render the supplied copy exactly, in its original language and writing system. "
        "Keep multilingual text and proper names intact. Use legible typography suited to each script. "
        "Do not translate or transliterate the text. "
    )
    cover_prompt = (
        f"{content['visual_prompt']}\n\n"
        "Create one polished vertical Xiaohongshu/RedNote promotional poster. "
        f"Main headline text: {content['title']}. "
        f"Subtitle text: {content['subtitle']}. "
        f"{typography}Use a clear social-media poster layout, no watermark, no fake UI, no QR code. "
        "The final image should be ready to publish as a promotional cover."
    )
    jobs.append((Path("cover.png"), cover_prompt))

    for index, card in enumerate(content["cards"], 1):
        body = "\n".join(card["body"])
        prompt = (
            f"{content['visual_prompt']}\n\n"
            "Create one polished vertical Xiaohongshu/RedNote carousel promotional image. "
            f"Page heading text: {card['heading']}. "
            f"Body copy to include: {body}. "
            f"{typography}Use clear hierarchy, no watermark, no fake UI, no QR code."
        )
        jobs.append((Path(f"card_{index}.png"), prompt))

    return jobs


def normalize_provider(provider: str) -> str:
    normalized = provider.strip().lower()
    if normalized in {"volcengine", "ark", "doubao", "seedream"}:
        return "volcengine"
    if normalized in {"openai", "chatgpt", "gpt"}:
        return "openai"
    raise GenerationError("不支持的服务提供方。可选值：openai、volcengine")


def resolve_provider(provider: str | None) -> str:
    if provider:
        return normalize_provider(provider)
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    if os.getenv("ARK_API_KEY"):
        return "volcengine"
    raise GenerationError("缺少 API Key。请配置 OPENAI_API_KEY 或 ARK_API_KEY 其中一个")


def provider_service(provider: str) -> Any:
    if provider == "volcengine":
        return volcengine_service
    return chatgpt_service


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(allow_abbrev=False, description="自动生成小红书主题、内容和 AI 宣传图")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("description", nargs="?", help="用户输入的文字描述")
    source.add_argument("--input-file", help="从文件读取描述")
    parser.add_argument("-o", "--output-dir", default="./output", help="输出目录")
    parser.add_argument(
        "--provider",
        default=DEFAULT_PROVIDER,
        help="服务提供方：openai/chatgpt 或 volcengine/ark；默认根据可用 Key 自动选择",
    )
    parser.add_argument("--image-provider", default=None, help=argparse.SUPPRESS)
    parser.add_argument(
        "--text-model", help="内容生成模型；OpenAI 默认 gpt-5-mini，火山默认 doubao-seed-2-0-pro-260215"
    )
    parser.add_argument("--image-size", help="宣传图尺寸；OpenAI 默认 1024x1536，火山默认 2K")
    parser.add_argument("--image-quality", choices=["low", "medium", "high", "auto"], help="OpenAI 图片质量")
    parser.add_argument(
        "--volcengine-watermark",
        action="store_true",
        default=volcengine_service.DEFAULT_WATERMARK,
        help="火山引擎图片生成时添加水印",
    )
    parser.add_argument("--skip-image", action="store_true", help="不调用图片模型，只生成 manifest.json")
    parser.add_argument(
        "--image-count",
        type=int,
        choices=range(1, 10),
        metavar="1-9",
        help="目标输出图片总数，包含封面；单张宣传图使用 1",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.input_file is not None:
        path = Path(args.input_file)
        if path.is_symlink() or not path.is_file():
            raise GenerationError("需求描述必须是用户指定的本地普通文件，不能是符号链接")
        with path.open(encoding="utf-8") as source:
            description = source.read(MAX_BRIEF_CHARS + 1)
    else:
        description = args.description or ""
    if len(description) > MAX_BRIEF_CHARS:
        raise GenerationError("需求描述最多 32000 字符，请先精简，未调用生成服务")
    description = description.strip()
    if not description:
        raise GenerationError("请提供文字描述，或使用 --input-file 指定输入文件")

    provider = resolve_provider(args.provider or args.image_provider)
    service = provider_service(provider)
    text_model = args.text_model or service.DEFAULT_TEXT_MODEL
    system_prompt, user_prompt = content_prompts(description, args.image_count)

    output_dir = Path(args.output_dir)
    if output_dir.is_symlink() or (output_dir.exists() and (not output_dir.is_dir() or any(output_dir.iterdir()))):
        raise GenerationError("请指定新的或空的输出目录，避免混入旧素材")
    if not args.skip_image:
        require_image_library()
    output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    manifest_path = output_dir / "manifest.json"
    with create_client(provider) as client:
        print(f"使用 {provider} 生成文案")
        content = service.generate_content(client, system_prompt, user_prompt, CONTENT_SCHEMA, text_model)
        validate_content(content, args.image_count)
        content.update(images=[], provider=provider, text_model=text_model, image_model=None)
        if not args.skip_image:
            jobs = image_jobs(content)
            content["image_model"] = service.IMAGE_MODEL
            for index, (relative_path, prompt) in enumerate(jobs, 1):
                output_path = output_dir / relative_path
                print(f"生成 {index}/{len(jobs)} 张图片")
                option = args.volcengine_watermark if provider == "volcengine" else args.image_quality
                service.generate_image(client, prompt, output_path, args.image_size, option)
                content["images"].append(str(output_path))

    with manifest_path.open("x", encoding="utf-8") as out:
        json.dump(content, out, ensure_ascii=False, indent=2)
    print(f"已保存文案和 {len(content['images'])} 张图片，清单 {manifest_path}。未发布。")


if __name__ == "__main__":
    try:
        main()
    except GenerationError as error:
        sys.exit(str(error))
    except (OSError, UnicodeError):
        sys.exit("文件读写失败，请检查路径、权限及 UTF-8 编码")
    except json.JSONDecodeError:
        sys.exit("模型未返回有效 JSON，已停止，请检查调用记录")
    except KeyboardInterrupt:
        sys.exit("已取消，请勿发布不完整的素材")
    except Exception:  # noqa: BLE001 - provider errors may contain credentials or private content
        sys.exit("生成失败，请检查账号权限、模型、额度及网络。已有调用可能计费，请先核对，勿自动重试")
