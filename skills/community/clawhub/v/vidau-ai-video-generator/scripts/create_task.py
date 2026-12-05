#!/usr/bin/env python3
"""
Create a Vidau Router video generation task.
Reads API key from env VIDAU_API_KEY. If unset, also reads OpenClaw config.
Prints API JSON to stdout; the agent reads the returned id.
A lost response is not sent again. One recent-task read may recover a single match.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
import query_models
from urllib.error import URLError


def _stop(outcome: str, detail: str) -> None:
    print(f"outcome={outcome} {detail}", file=sys.stderr)
    sys.exit(1)


_SKEW_SECONDS = 15


def _number(value):
    if isinstance(value, bool) or value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if text.lstrip("-").isdigit():
            return int(text)
    return None


def _text(value) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _recent_match(item, started: float, finished: float, model: str, resolution: str, duration, ratio: str) -> bool:
    if not isinstance(item, dict):
        return False
    task_id = item.get("id")
    if not isinstance(task_id, str) or not task_id.strip():
        return False
    if item.get("model") != model:
        return False

    created = _number(item.get("created_at"))
    if created is None:
        return False
    if created < int(started) - _SKEW_SECONDS or created > int(finished) + _SKEW_SECONDS:
        return False

    listed_resolution = _text(item.get("resolution"))
    if resolution and listed_resolution and listed_resolution != resolution:
        return False

    listed_duration = _number(item.get("duration"))
    if duration is not None and listed_duration is not None and listed_duration != duration:
        return False

    listed_ratio = _text(item.get("ratio") or item.get("aspect_ratio"))
    if ratio and listed_ratio and listed_ratio != ratio:
        return False
    return True


def _list_items(api_key: str):
    url = f"{api_client.get_api_base()}/v1/video/generations?page_num=1&page_size=20"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    try:
        raw, _status = api_client.read_request("GET", url, headers=headers, timeout=30)
        payload = json.loads(raw.decode("utf-8"))
    except (api_client.APIError, URLError, UnicodeError, json.JSONDecodeError, RecursionError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
        return None
    return payload["items"]


def _one_match(items, started: float, finished: float, model: str, resolution: str, duration, ratio: str):
    found = [
        item for item in items
        if _recent_match(item, started, finished, model, resolution, duration, ratio)
    ]
    if len(found) != 1:
        return None
    return found[0]


def _recover_task(api_key: str, started: float, model: str, resolution: str, duration, ratio: str):
    """Return the only recent task that matches this request, or None."""
    finished = time.time()
    items = _list_items(api_key)
    if items is None:
        return None

    item = _one_match(items, started, finished, model, resolution, duration, ratio)
    if item is None and not any(
        _recent_match(entry, started, finished, model, resolution, duration, ratio) for entry in items
    ):
        time.sleep(2)
        finished = time.time()
        items = _list_items(api_key)
        if items is None:
            return None
        item = _one_match(items, started, finished, model, resolution, duration, ratio)
    if item is None:
        return None
    recovered = {
        "id": item["id"].strip(),
        "status": item.get("status") or "",
        "model": item.get("model") or model,
    }
    created = _number(item.get("created_at"))
    if created is not None:
        recovered["created_at"] = created
    return recovered


def _unconfirmed(api_key: str, started: float, model: str, resolution: str, duration, ratio: str, detail: str) -> None:
    found = _recover_task(api_key, started, model, resolution, duration, ratio)
    if found:
        print(json.dumps(found, ensure_ascii=False))
        print(
            "outcome=recovered The create response was lost. "
            f"This id is the only recent matching task. task_uuid={found['id']}",
            file=sys.stderr,
        )
        return

    _stop("unknown", detail)


def _audio_arg(value: str) -> bool:
    lowered = value.lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError("--generate-audio must be true or false")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a Vidau video task. Reads VIDAU_API_KEY from the environment. If unset, also reads ~/.openclaw/openclaw.json."
    )
    parser.add_argument("--prompt", required=True, help="Text description")
    parser.add_argument(
        "--model",
        required=True,
        help="Public model id from query_models.py",
    )
    parser.add_argument("--negative-prompt", default="", help="Negative prompt")
    parser.add_argument("--image-url", default="", help="Public first-frame image URL")
    parser.add_argument("--last-image-url", default="", help="Public last-frame image URL")
    parser.add_argument(
        "--ref-image-urls",
        nargs="*",
        default=None,
        help="Public reference image URLs, space-separated",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Integer seconds, including -1. Do not pass adaptive here.",
    )
    parser.add_argument(
        "--generate-audio",
        type=_audio_arg,
        default=None,
        help="true or false. Omit when the user did not mention audio.",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    parser.add_argument("--resolution", required=True, help="Resolution from that model's compatible options")
    parser.add_argument("--ratio", default="", help="Aspect ratio, sent as aspect_ratio")
    parser.add_argument(
        "--generation-mode",
        default="",
        help="Override generation_mode. Omit to use a cached mode that matches the images.",
    )
    args = parser.parse_args()
    images = [url for url in (args.image_url, args.last_image_url) if url]
    images.extend(args.ref_image_urls or [])
    if any(not api_client.is_https_url(url) for url in images):
        parser.error("Image URLs must use HTTPS without embedded credentials")
    if args.last_image_url and not args.image_url:
        parser.error("--last-image-url requires --image-url")
    if args.ref_image_urls and (args.image_url or args.last_image_url):
        parser.error("Choose frame images or reference images")

    api_key = api_client.get_api_key()
    if not api_key:
        print(api_client.missing_key_message(), file=sys.stderr)
        sys.exit(1)

    has_images = bool(args.image_url or args.last_image_url or args.ref_image_urls)
    loaded = query_models.cache_loaded()
    slim = query_models.cached_slim(args.model) if loaded else None
    if loaded and slim is None:
        print(
            "This model id is not in the cached list. Run query_models.py and use a returned id.",
            file=sys.stderr,
        )
        sys.exit(1)
    if not loaded and has_images:
        print(
            "Model list cache is missing or expired. Run query_models.py again before creating a task with images.",
            file=sys.stderr,
        )
        sys.exit(1)
    if slim is not None:
        rejection = query_models.reject_inputs(
            slim,
            args.image_url,
            args.last_image_url,
            args.ref_image_urls,
        )
        if rejection:
            print(rejection, file=sys.stderr)
            sys.exit(1)
        value_error = query_models.reject_parameter_values(
            slim,
            args.resolution,
            args.duration,
            args.ratio,
            args.generate_audio,
            args.seed,
            args.negative_prompt,
        )
        if value_error:
            print(value_error, file=sys.stderr)
            sys.exit(1)

    body = {
        "model": args.model,
        "prompt": args.prompt,
        "resolution": args.resolution,
    }
    if args.negative_prompt:
        body["negative_prompt"] = args.negative_prompt
    if args.image_url:
        body["first_frame"] = {"url": args.image_url}
    if args.last_image_url:
        body["last_frame"] = {"url": args.last_image_url}
    if args.ref_image_urls:
        body["reference_images"] = [{"url": url} for url in args.ref_image_urls]
    if args.duration is not None:
        body["duration"] = args.duration
    if args.generate_audio is not None:
        body["generate_audio"] = args.generate_audio
    if args.seed is not None:
        body["seed"] = args.seed
    if args.ratio:
        body["aspect_ratio"] = args.ratio

    mode_param = query_models._parameter(slim, "generation_mode") if slim else None
    explicit_mode = args.generation_mode or None
    conflict = query_models.generation_mode_conflict(
        mode_param,
        explicit_mode,
        args.image_url,
        args.last_image_url,
        args.ref_image_urls,
    )
    if conflict:
        print(conflict, file=sys.stderr)
        sys.exit(1)

    generation_mode = query_models.resolve_generation_mode(
        mode_param,
        explicit_mode,
        args.image_url,
        args.last_image_url,
        args.ref_image_urls,
    )
    if generation_mode:
        body["generation_mode"] = generation_mode
    else:
        wanted = query_models._wanted_generation_mode(
            args.image_url,
            args.last_image_url,
            args.ref_image_urls,
        )
        if mode_param and mode_param.get("required") and not wanted and not explicit_mode:
            allowed = ", ".join(str(item) for item in query_models._mode_options(mode_param)) or "(see query_models.py)"
            print(
                f"This model requires generation_mode. Pass --generation-mode with one of: {allowed}",
                file=sys.stderr,
            )
            sys.exit(1)

    data = json.dumps(body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    url = f"{api_client.get_api_base()}/v1/video/generations"
    started = time.time()
    try:
        raw, _status = api_client.api_request("POST", url, headers=headers, data=data, timeout=60)
        raw_str = raw.decode("utf-8")
        out = json.loads(raw_str)
        if not isinstance(out, dict) or not isinstance(out.get("id"), str) or not out["id"].strip():
            _unconfirmed(
                api_key, started, args.model, args.resolution, args.duration, args.ratio,
                f"API returned no task id: {api_client.error_text(raw_str)}",
            )
            return
        print(raw_str)
    except api_client.APIError as e:
        if 400 <= e.code < 500:
            _stop("rejected", f"HTTP {e.code}: {api_client.error_text(e.body) or e}")
        _unconfirmed(
            api_key, started, args.model, args.resolution, args.duration, args.ratio,
            f"HTTP {e.code}: {api_client.error_text(e.body) or e}",
        )
    except URLError as e:
        _unconfirmed(
            api_key, started, args.model, args.resolution, args.duration, args.ratio,
            f"Request failed: {e.reason}",
        )
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        _unconfirmed(
            api_key, started, args.model, args.resolution, args.duration, args.ratio,
            f"Response is not valid JSON: {e}",
        )


if __name__ == "__main__":
    main()
