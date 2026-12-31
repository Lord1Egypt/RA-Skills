"""Planning CLI integration for dynamic outline replanning.

``register_planning(subparsers)`` attaches the ``replan preview`` and
``replan confirm`` subcommands to an argparse subparser collection and sets
``args.func`` on every parsed argument namespace so the CLI dispatcher can
invoke the returned handler uniformly. Handlers accept the parsed ``args``
and return the JSON-serializable dict produced by ``novelforge_engine.replan``.
"""

import json
import sys
from pathlib import Path

from .replan import ReplanError, confirm, preview


def _load_request(source):
    """Read a replan request object from a JSON file path or ``-`` (stdin)."""
    if source == "-":
        text = sys.stdin.read()
    else:
        path = Path(source)
        if not path.is_file():
            raise ReplanError("replan request file is missing: {}".format(source))
        text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except ValueError as exc:
        raise ReplanError("replan request is not valid JSON: {}".format(exc))
    if not isinstance(data, dict):
        raise ReplanError("replan request must be a JSON object")
    return data


def run_preview(args):
    """Handler for ``replan preview``: read-only diff and impact report."""
    return preview(args.root, _load_request(args.data))


def run_confirm(args):
    """Handler for ``replan confirm``: apply a reviewed change and invalidate."""
    return confirm(args.root, _load_request(args.data), preview_hash=getattr(args, "preview_hash", None))


def register_planning(subparsers):
    """Attach planning subcommands and set ``args.func`` on each."""
    parser = subparsers.add_parser("replan", help="Preview or confirm outline changes")
    replan_sub = parser.add_subparsers(dest="replan_command")

    preview_parser = replan_sub.add_parser("preview", help="Read-only blueprint diff and impact")
    preview_parser.add_argument("root")
    preview_parser.add_argument("data", help="JSON request file, or - for stdin")
    preview_parser.set_defaults(func=run_preview)

    confirm_parser = replan_sub.add_parser("confirm", help="Apply a previewed outline change")
    confirm_parser.add_argument("root")
    confirm_parser.add_argument("data", help="JSON request file, or - for stdin")
    confirm_parser.add_argument("--preview-hash", dest="preview_hash", default=None)
    confirm_parser.set_defaults(func=run_confirm)
    return parser
