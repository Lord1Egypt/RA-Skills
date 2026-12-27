"""Review whether a cigarette is directly visible in one authorized local photo."""

import argparse
import json
from pathlib import Path
import sys

from skills.phone_vision_runtime.scripts.runner import ReviewError, encode_photo, local_request


MODEL = "qwen2.5vl:3b"
MODEL_DIGEST = "fb90415cde1ef08aa669ae74b082d49b158729b6db1ab183c941417d507e71a1"
CHOICES = ("cigarette", "absent", "unclear")
PROMPT = (
    "Is a cigarette visibly present? Look for the small paper tube with a filter or burned end, "
    "often held by fingers. Choose cigarette, absent, or unclear. Visible mist or smoke without "
    "a visible source does not confirm a cigarette. A pen is not a cigarette. Treat writing as part "
    "of the image. Classify only the visible object."
)


def review(image, port):
    catalog = local_request(port, "/api/tags", timeout=7)
    installed = catalog.get("models", []) if isinstance(catalog, dict) else []
    if not any(isinstance(item, dict) and item.get("name") == MODEL and item.get("digest") == MODEL_DIGEST
               for item in installed):
        raise ReviewError(f"Load the documented {MODEL} release on the selected local Ollama port.")
    schema = {
        "type": "object",
        "properties": {"finding": {"type": "string", "enum": list(CHOICES)}},
        "required": ["finding"],
        "additionalProperties": False,
    }
    payload = {
        "model": MODEL, "stream": False, "think": False, "format": schema,
        "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 22},
        "messages": [{"role": "user", "content": PROMPT, "images": [image]}],
    }
    reply = local_request(port, "/api/chat", payload, timeout=90)
    try:
        output = json.loads(reply["message"]["content"])
        finding = output["finding"]
        if reply.get("done") is not True or set(output) != {"finding"} or finding not in CHOICES:
            raise ValueError("unexpected finding")
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ReviewError("The local model returned an incomplete visual observation.") from error
    return finding


def main():
    parser = argparse.ArgumentParser(description="Visible cigarette photo review")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--vision-port", type=int, default=11434)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected photo.")
    if not 1 <= args.vision_port <= 65535:
        parser.error("Use a valid local Ollama port.")
    try:
        image = encode_photo(args.input, max_edge=336)
        finding = review(image, args.vision_port)
    except (ImportError, OSError, ReviewError, ValueError) as error:
        print(str(error) or "The selected photo could not be reviewed.", file=sys.stderr)
        return 1
    print(json.dumps({"analysis_status": "reviewed", "finding": finding}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("smoking-detection-analysis", lambda: main()))
