#!/usr/bin/env python3
"""
Estimate video models and print the lowest credit.
Does not create a task. Calls POST /v1/video/estimate once per candidate.
Prompt-only by default. Image URLs switch the search to image, start/end, or reference models.
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
import query_models
from urllib.error import URLError


_IMAGE_FIELDS = ("first_frame", "last_frame", "reference_images")


def _audio_arg(value: str) -> bool:
    lowered = value.lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError("--generate-audio must be true or false")


def _param(slim: dict, name: str):
    for item in slim.get("input_parameters") or []:
        if isinstance(item, dict) and item.get("name") == name:
            return item
    return None


def _allows(param, value) -> bool:
    if not isinstance(param, dict):
        return False
    options = param.get("options")
    if isinstance(options, list) and options:
        return value in options
    minimum = param.get("minimum")
    if minimum is not None and value < minimum:
        return False
    maximum = param.get("maximum")
    if maximum is not None and value > maximum:
        return False
    return True


def _image_required(slim: dict) -> bool:
    for item in slim.get("input_parameters") or []:
        if not isinstance(item, dict):
            continue
        if item.get("name") in _IMAGE_FIELDS and item.get("required") is True:
            return True
    return False


def candidate_fields(
    slim: dict,
    resolution: str,
    duration,
    ratio: str,
    tasks=("general", "text"),
    skip_if_image_required: bool = True,
):
    """Fields to estimate for one model. None means skip it."""
    if slim.get("task") not in tasks:
        return None
    if not slim.get("id") or (skip_if_image_required and _image_required(slim)):
        return None

    res_param = _param(slim, "resolution")
    dur_param = _param(slim, "duration")
    ratio_param = _param(slim, "aspect_ratio")
    if resolution:
        if not _allows(res_param, resolution):
            return None
        use_resolution = resolution
    else:
        if not isinstance(res_param, dict) or res_param.get("default") in (None, ""):
            return None
        use_resolution = res_param["default"]

    fields = {
        "id": slim["id"],
        "showname": slim.get("showname") or slim["id"],
        "resolution": use_resolution,
    }
    if duration is not None:
        if not _allows(dur_param, duration):
            return None
        fields["duration"] = duration
    elif isinstance(dur_param, dict) and dur_param.get("default") is not None:
        fields["duration"] = dur_param["default"]

    if ratio:
        if not _allows(ratio_param, ratio):
            return None
        fields["aspect_ratio"] = ratio
    elif slim.get("task") != "image" and isinstance(ratio_param, dict) and ratio_param.get("default") not in (None, ""):
        fields["aspect_ratio"] = ratio_param["default"]
    return fields


def choose_cheapest(quotes: list):
    priced = []
    for item in quotes:
        credit = item.get("credit")
        if isinstance(credit, bool) or not isinstance(credit, (int, float)):
            continue
        priced.append(item)
    if not priced:
        return None
    priced.sort(key=lambda item: (item["credit"], item.get("index", 0)))
    return priced[0]


def _load_models(api_key: str, no_cache: bool) -> dict:
    if not no_cache:
        cached = query_models._load_cached()
        if cached is not None:
            return cached

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    raw, _status = api_client.read_request(
        "GET",
        query_models._models_url(),
        headers=headers,
        timeout=30,
    )
    out = json.loads(raw.decode("utf-8"))
    if not isinstance(out, dict) or out.get("object") != "list" or not isinstance(out.get("data"), list):
        raise RuntimeError(api_client.error_text(raw.decode("utf-8", errors="replace")))
    if not query_models._save_cache(out):
        print(
            "outcome=cache_not_saved Model list could not be saved. A create with images needs this cache.",
            file=sys.stderr,
        )
    return out


def _credit_number(value):
    if isinstance(value, bool) or value is None:
        return None
    if not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _estimate_once(api_key: str, body: dict) -> dict:
    data = json.dumps(body).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    url = f"{api_client.get_api_base()}/v1/video/estimate"
    raw, _status = api_client.read_request("POST", url, headers=headers, data=data, timeout=30)
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise RuntimeError("Estimate response is not a JSON object")
    return payload


def _public_quote(quote: dict) -> dict:
    kept = {
        "id": quote["id"],
        "showname": quote["showname"],
        "resolution": quote["resolution"],
    }
    if "duration" in quote:
        kept["duration"] = quote["duration"]
    if "aspect_ratio" in quote:
        kept["aspect_ratio"] = quote["aspect_ratio"]
    if "generate_audio" in quote:
        kept["generate_audio"] = quote["generate_audio"]
    if "credit" in quote:
        kept["credit"] = quote["credit"]
    if "usd" in quote:
        kept["usd"] = quote["usd"]
    if quote.get("error"):
        kept["error"] = quote["error"]
    return kept


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Price matching video models and print the cheapest credit. Does not create a task. With no image URL, prices general and text models. Image URLs select image, start/end, or reference models."
    )
    parser.add_argument("--prompt", default="estimate placeholder", help="Prompt sent to the estimate call. Defaults to a placeholder; pass the user's prompt")
    parser.add_argument(
        "--model",
        action="append",
        default=None,
        help="Only estimate this model id. Repeat to compare a few ids. Omit to estimate every candidate for this input.",
    )
    parser.add_argument("--duration", type=int, default=None, help="Seconds the user asked for")
    parser.add_argument("--resolution", default="", help="Resolution the user asked for")
    parser.add_argument("--ratio", default="", help="Aspect ratio the user asked for")
    parser.add_argument("--image-url", default="", help="Public first-frame URL. Switches the search to image models.")
    parser.add_argument("--last-image-url", default="", help="Public last-frame URL. Switches the search to start/end models.")
    parser.add_argument(
        "--ref-image-urls",
        nargs="*",
        default=None,
        help="Public reference image URLs. Switches the search to reference models.",
    )
    parser.add_argument(
        "--generate-audio",
        type=_audio_arg,
        default=None,
        help="true or false. Omit when the user did not mention audio.",
    )
    parser.add_argument("--no-cache", action="store_true", help="Refresh the model list before estimating")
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

    try:
        raw_models = _load_models(api_key, args.no_cache)
    except api_client.APIError as e:
        print(f"HTTP {e.code}: {api_client.error_text(e.body) or e}", file=sys.stderr)
        sys.exit(1)
    except URLError as e:
        print(f"Request failed: {e.reason}", file=sys.stderr)
        sys.exit(1)
    except (UnicodeError, json.JSONDecodeError, RecursionError, RuntimeError) as e:
        print(f"Model list failed: {e}", file=sys.stderr)
        sys.exit(1)

    only_ids = set(args.model or [])
    if args.ref_image_urls:
        wanted_task = "reference"
        needed_input = "reference_images"
    elif args.last_image_url:
        wanted_task = "start_end"
        needed_input = "last_frame"
    elif args.image_url:
        wanted_task = "image"
        needed_input = "first_frame"
    else:
        wanted_task = ""
        needed_input = ""

    candidates = []
    for slim in query_models.slim_list(raw_models).get("data") or []:
        if only_ids and slim.get("id") not in only_ids:
            continue
        if wanted_task:
            accepts = slim.get("accepts") if isinstance(slim.get("accepts"), list) else []
            named = slim.get("id") in only_ids
            if slim.get("task") == "edit" or needed_input not in accepts:
                continue
            if not named and slim.get("task") != wanted_task:
                continue
            fields = candidate_fields(
                slim,
                args.resolution,
                args.duration,
                args.ratio,
                tasks=(slim.get("task"),),
                skip_if_image_required=False,
            )
        else:
            fields = candidate_fields(slim, args.resolution, args.duration, args.ratio)
        if fields is None:
            continue
        if query_models.reject_inputs(slim, args.image_url, args.last_image_url, args.ref_image_urls):
            continue
        if query_models.reject_parameter_values(
            slim, fields["resolution"], fields.get("duration"), fields.get("aspect_ratio"), args.generate_audio
        ):
            continue
        mode_param = query_models._parameter(slim, "generation_mode")
        mode = query_models.resolve_generation_mode(
            mode_param,
            None,
            args.image_url,
            args.last_image_url,
            args.ref_image_urls,
        )
        if mode_param and mode_param.get("required") and not mode:
            continue
        if mode:
            fields["generation_mode"] = mode
        candidates.append(fields)

    if not candidates:
        if wanted_task:
            print(
                "No model accepts this image input with this duration and resolution.",
                file=sys.stderr,
            )
        else:
            print(
                "No prompt-only model accepts this duration and resolution.",
                file=sys.stderr,
            )
        sys.exit(1)

    quotes = []
    for index, fields in enumerate(candidates):
        print(
            f"estimating {index + 1}/{len(candidates)} model={fields['id']}",
            file=sys.stderr,
            flush=True,
        )
        body = {
            "model": fields["id"],
            "prompt": args.prompt or "estimate placeholder",
            "resolution": fields["resolution"],
        }
        if "duration" in fields:
            body["duration"] = fields["duration"]
        if "aspect_ratio" in fields:
            body["aspect_ratio"] = fields["aspect_ratio"]
        if "generation_mode" in fields:
            body["generation_mode"] = fields["generation_mode"]
        if args.image_url:
            body["first_frame"] = {"url": args.image_url}
        if args.last_image_url:
            body["last_frame"] = {"url": args.last_image_url}
        if args.ref_image_urls:
            body["reference_images"] = [{"url": url} for url in args.ref_image_urls]
        if args.generate_audio is not None:
            body["generate_audio"] = args.generate_audio

        quote = {
            "index": index,
            "id": fields["id"],
            "showname": fields["showname"],
            "resolution": fields["resolution"],
        }
        if "duration" in fields:
            quote["duration"] = fields["duration"]
        if "aspect_ratio" in fields:
            quote["aspect_ratio"] = fields["aspect_ratio"]
        if args.generate_audio is not None:
            quote["generate_audio"] = args.generate_audio
        try:
            estimated = _estimate_once(api_key, body)
            credit = _credit_number(estimated.get("credit"))
            if credit is None:
                quote["error"] = "Estimate returned no credit"
            else:
                quote["credit"] = credit
                usd = _credit_number(estimated.get("usd"))
                if usd is not None:
                    quote["usd"] = usd
        except api_client.APIError as e:
            quote["error"] = f"HTTP {e.code}: {api_client.error_text(e.body) or e}"
        except URLError as e:
            quote["error"] = f"Request failed: {e.reason}"
        except (UnicodeError, json.JSONDecodeError, RecursionError, RuntimeError) as e:
            quote["error"] = str(e)
        quotes.append(quote)

    chosen = choose_cheapest(quotes)
    public_quotes = [_public_quote(item) for item in quotes]
    if chosen is None:
        print(json.dumps({"chosen": None, "quotes": public_quotes}, ensure_ascii=False))
        print("No estimate returned a credit. Do not create a task.", file=sys.stderr)
        sys.exit(1)

    public_chosen = _public_quote(chosen)
    print(json.dumps({"chosen": public_chosen, "quotes": public_quotes}, ensure_ascii=False))
    duration = public_chosen.get("duration")
    duration_text = f"{duration}s" if duration is not None else "the model default duration"
    print(
        f"Chosen {public_chosen['id']} at {public_chosen['resolution']} for {duration_text}, about {public_chosen['credit']} credits.",
        file=sys.stderr,
        flush=True,
    )


if __name__ == "__main__":
    main()
