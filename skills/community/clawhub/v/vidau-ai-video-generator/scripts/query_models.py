#!/usr/bin/env python3
"""
Query Vidau Router video models.
Reads API key from env VIDAU_API_KEY. If unset, also reads OpenClaw config.
Caches the raw list for 10 minutes per API key (env VIDAU_MODELS_CACHE or ~/.vidau_models_cache.json). The cache stores a key fingerprint, not the key.
Prints a short list: id, showname, task, accepts, and the compatible
POST /v1/video/generations parameters. Native request schemas are not printed.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import tempfile
from typing import Optional
from urllib.error import URLError
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client

CACHE_TTL_SECONDS = 600
COMPAT_PATH = "/v1/video/generations"
KEEP_FIELDS = (
    "prompt",
    "resolution",
    "aspect_ratio",
    "duration",
    "generate_audio",
    "seed",
    "negative_prompt",
    "generation_mode",
    "first_frame",
    "last_frame",
    "reference_images",
)


def _cache_path() -> str:
    return os.environ.get("VIDAU_MODELS_CACHE", os.path.expanduser("~/.vidau_models_cache.json"))


def _key_fingerprint(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def _load_cached() -> Optional[dict]:
    path = _cache_path()
    if not os.path.isfile(path):
        return None
    api_key = api_client.get_api_key()
    if not api_key:
        return None
    try:
        content = api_client._read_private_text(path, 8 * 1024 * 1024)
        if content is None:
            return None
        obj = json.loads(content)
        if not isinstance(obj, dict):
            return None
        cached_at = obj.get("cachedAt", 0)
        if time.time() - cached_at > CACHE_TTL_SECONDS:
            return None
        response = obj.get("response")
        if obj.get("url") != _models_url():
            return None
        if obj.get("keyFingerprint") != _key_fingerprint(api_key):
            return None
        if not isinstance(response, dict) or response.get("object") != "list" or not isinstance(response.get("data"), list):
            return None
        return response
    except (OSError, ValueError, TypeError, RecursionError):
        return None


def _models_url() -> str:
    query = urlencode({"categories": "video/generations"})
    return f"{api_client.get_api_base()}/v1/models?{query}"


def _save_cache(response: dict) -> bool:
    api_key = api_client.get_api_key()
    if not api_key:
        return False
    path = _cache_path()
    temporary = None
    saved = False
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                         dir=os.path.dirname(os.path.abspath(path)), delete=False) as f:
            temporary = f.name
            json.dump(
                {
                    "cachedAt": time.time(),
                    "url": _models_url(),
                    "keyFingerprint": _key_fingerprint(api_key),
                    "response": response,
                },
                f,
                ensure_ascii=False,
            )
        os.replace(temporary, path)
        saved = True
    except (OSError, ValueError):
        saved = False
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary)
            except OSError:
                pass
    return saved


def _is_compat_path(path: object) -> bool:
    if not isinstance(path, str):
        return False
    return path.rstrip("/").endswith(COMPAT_PATH)


def _compatible_raw(model: dict) -> Optional[list]:
    """Parameters for POST /v1/video/generations, not the provider-native body."""
    endpoint = model.get("api_endpoint")
    if _is_compat_path(endpoint):
        params = model.get("input_parameters") or []
        return params if isinstance(params, list) else []

    alternatives = model.get("alternative_endpoints")
    for alt in alternatives if isinstance(alternatives, list) else []:
        if isinstance(alt, dict) and _is_compat_path(alt.get("path")):
            params = alt.get("input_parameters") or []
            return params if isinstance(params, list) else []

    if endpoint:
        return None

    params = model.get("input_parameters") or []
    return params if isinstance(params, list) else []


def _keep_parameter(item: dict) -> Optional[dict]:
    name = item.get("name")
    if name not in KEEP_FIELDS:
        return None

    kept = {"name": name, "required": item.get("required") is True}
    if item.get("type"):
        kept["type"] = item["type"]
    if "options" in item:
        kept["options"] = item["options"]
    if "default" in item:
        kept["default"] = item["default"]
    if "minimum" in item:
        kept["minimum"] = item["minimum"]
    if "maximum" in item:
        kept["maximum"] = item["maximum"]
    if "max_items" in item:
        kept["max_items"] = item["max_items"]
    return kept


def compatible_parameters(model: dict) -> list:
    kept = []
    by_name = {}
    for item in _compatible_raw(model) or []:
        if not isinstance(item, dict):
            continue
        slim = _keep_parameter(item)
        if slim is not None:
            by_name[slim["name"]] = slim

    for name in KEEP_FIELDS:
        if name in by_name:
            kept.append(by_name[name])
    return kept


def task_hint(name: str) -> str:
    text = name.lower()
    if "reference" in text:
        return "reference"
    if "start-end" in text or "start end" in text:
        return "start_end"
    if "image to video" in text or "first-frame" in text or "first frame" in text:
        return "image"
    if "text to video" in text:
        return "text"
    if "video edit" in text:
        return "edit"
    return "general"


def accepts_from(params: list) -> list:
    names = {item.get("name") for item in params if isinstance(item, dict)}
    accepts = ["text"]
    if "first_frame" in names:
        accepts.append("first_frame")
    if "last_frame" in names:
        accepts.append("last_frame")
    if "reference_images" in names:
        accepts.append("reference_images")
    return accepts


def slim_model(model: dict) -> dict:
    params = compatible_parameters(model)
    model_id = model.get("id")
    showname = model.get("showname") or model.get("show_name") or model_id
    return {
        "id": model_id,
        "showname": showname,
        "task": task_hint(str(showname or model_id or "")),
        "accepts": accepts_from(params),
        "input_parameters": params,
    }


def slim_list(payload: dict) -> dict:
    data = []
    for item in payload.get("data") or []:
        if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"] and _compatible_raw(item) is not None:
            data.append(slim_model(item))
    return {"object": "list", "data": data}


def _cached_model(model_id: str) -> Optional[dict]:
    cached = _load_cached()
    if not cached:
        return None
    for item in cached.get("data") or []:
        if isinstance(item, dict) and item.get("id") == model_id and _compatible_raw(item) is not None:
            return item
    return None


def cache_loaded() -> bool:
    return _load_cached() is not None


def cached_slim(model_id: str) -> Optional[dict]:
    model = _cached_model(model_id)
    if model is None:
        return None
    return slim_model(model)


def _parameter(slim: dict, name: str) -> Optional[dict]:
    for item in slim.get("input_parameters") or []:
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return None


def reject_parameter_values(
    slim: dict,
    resolution: str,
    duration: Optional[int],
    ratio: str,
    audio: Optional[bool] = None,
    seed: Optional[int] = None,
    negative_prompt: str = "",
) -> Optional[str]:
    """Reject a value outside the advertised options. With no options, use minimum and maximum."""
    messages = []
    checks = [("resolution", resolution)]
    if duration is not None:
        checks.append(("duration", duration))
    if ratio:
        checks.append(("aspect_ratio", ratio))
    for name, value in (("seed", seed), ("negative_prompt", negative_prompt or None)):
        if value is not None and _parameter(slim, name) is None:
            messages.append(f"This model does not advertise {name} on the compatible endpoint.")
        elif value is not None:
            checks.append((name, value))
    if audio is not None:
        checks.append(("generate_audio", audio))
    for name, value in checks:
        param = _parameter(slim, name)
        options = param.get("options") if param else None
        if isinstance(options, list) and options:
            if value in options:
                continue
            allowed = ", ".join(str(item) for item in options)
            label = "aspect_ratio" if name == "aspect_ratio" else name
            messages.append(f"{label} {value!r} is not allowed. Allowed: {allowed}")
            continue
        if param and type(value) is int:
            minimum, maximum = param.get("minimum"), param.get("maximum")
            if type(minimum) in (int, float) and value < minimum:
                messages.append(f"{name} must be at least {minimum}.")
            if type(maximum) in (int, float) and value > maximum:
                messages.append(f"{name} must be at most {maximum}.")
    if not messages:
        return None
    return " ".join(messages)


def reject_inputs(
    slim: dict,
    image_url: str,
    last_image_url: str,
    ref_urls: Optional[list],
) -> Optional[str]:
    """Return an error when the cached model cannot carry these inputs. None means allow."""
    if slim.get("task") == "edit":
        return (
            "This skill cannot edit a video. An edit model needs a source video URL, "
            "and this script does not send one."
        )

    accepts = slim.get("accepts") if isinstance(slim.get("accepts"), list) else []
    names = set(accepts)
    allowed = ", ".join(str(item) for item in accepts) or "(none)"
    if image_url and "first_frame" not in names:
        return f"This model does not accept a first-frame image. Allowed inputs: {allowed}"
    if last_image_url and "last_frame" not in names:
        return f"This model does not accept a last-frame image. Allowed inputs: {allowed}"
    ref_param = _parameter(slim, "reference_images") or {}
    max_items = ref_param.get("max_items")
    if ref_urls and isinstance(max_items, int) and len(ref_urls) > max_items:
        return f"This model accepts at most {max_items} reference images."
    for name, value in (("first_frame", image_url), ("last_frame", last_image_url), ("reference_images", ref_urls)):
        param = _parameter(slim, name)
        if param and param.get("required") and not value:
            return f"This model requires {name}."
    if ref_urls and "reference_images" not in names:
        return f"This model does not accept reference images. Allowed inputs: {allowed}"
    return None


def _mode_options(param: Optional[dict]) -> list:
    if not param or not isinstance(param.get("options"), list):
        return []
    return param["options"]


def _wanted_generation_mode(
    image_url: str,
    last_image_url: str,
    ref_urls: Optional[list],
) -> Optional[str]:
    if last_image_url:
        return "start-end-to-video"
    if ref_urls:
        return "reference-to-video"
    if image_url:
        return "image-to-video"
    return None


def generation_mode_conflict(
    param: Optional[dict],
    explicit: Optional[str],
    image_url: str,
    last_image_url: str,
    ref_urls: Optional[list],
) -> Optional[str]:
    """Reject a mode that the cached model does not list, or that disagrees with the images."""
    if not param or not param.get("required"):
        return None

    options = _mode_options(param)
    wanted = _wanted_generation_mode(image_url, last_image_url, ref_urls)
    chosen = explicit or wanted
    if chosen and options and chosen not in options:
        allowed = ", ".join(str(item) for item in options)
        return f"generation_mode {chosen} is not allowed for this model. Allowed: {allowed}"
    if explicit and wanted and explicit != wanted:
        return f"generation_mode {explicit} does not match the supplied images ({wanted})."
    return None


def resolve_generation_mode(
    param: Optional[dict],
    explicit: Optional[str],
    image_url: str,
    last_image_url: str,
    ref_urls: Optional[list],
) -> Optional[str]:
    """Pick a generation_mode that matches the images. None means omit the field."""
    if explicit:
        return explicit

    if not param or not param.get("required"):
        return None

    options = _mode_options(param)
    wanted = _wanted_generation_mode(image_url, last_image_url, ref_urls)
    if wanted:
        if not options or wanted in options:
            return wanted
        return None

    if len(options) == 1:
        return options[0]

    default = param.get("default")
    if default is not None and (not options or default in options):
        return default
    return None


def _print_models(payload: dict) -> None:
    slim = slim_list(payload)
    if not slim["data"]:
        print("API returned no video models", file=sys.stderr)
        sys.exit(1)
    print(json.dumps(slim, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query Vidau video models for the compatible create call. Cached 10 min. Reads VIDAU_API_KEY from the environment. If unset, also reads ~/.openclaw/openclaw.json."
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Ignore cache and force refresh from API",
    )
    args = parser.parse_args()

    api_key = api_client.get_api_key()
    if not api_key:
        print(api_client.missing_key_message(), file=sys.stderr)
        sys.exit(1)

    if not args.no_cache:
        cached = _load_cached()
        if cached is not None:
            _print_models(cached)
            return

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    url = _models_url()
    try:
        raw, _status = api_client.read_request("GET", url, headers=headers, timeout=30)
        raw_str = raw.decode("utf-8")
        out = json.loads(raw_str)
        if not isinstance(out, dict) or out.get("object") != "list" or not isinstance(out.get("data"), list):
            print(
                f"API returned an unexpected model list: {api_client.error_text(raw_str)}",
                file=sys.stderr,
            )
            sys.exit(1)
        saved = _save_cache(out)
        _print_models(out)
        if not saved:
            print(
                "outcome=cache_not_saved Model list could not be saved. A create with images needs this cache.",
                file=sys.stderr,
            )
            sys.exit(1)
    except api_client.APIError as e:
        print(f"HTTP {e.code}: {api_client.error_text(e.body) or e}", file=sys.stderr)
        sys.exit(1)
    except URLError as e:
        print(f"Request failed: {e.reason}", file=sys.stderr)
        sys.exit(1)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        print(f"Response is not valid JSON: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
