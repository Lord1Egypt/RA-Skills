#!/usr/bin/env python3
"""JSON interface for Quantum Planning. Input is one object on stdin or --json."""
import json
import sys

sys.dont_write_bytecode = True

from qp.store import STORAGE_HELP, PlanError, require
from qp import boundary
from qp import cli
from qp import dispatch as dispatch_mod

# Re-exported for the testkit and launch-scope tests, which read these tables from the entry module.
COMMANDS = boundary.COMMANDS
HANDLERS = cli.HANDLERS
field_kinds = boundary.field_kinds
json_kind = boundary.json_kind


class Arguments:
    def __init__(self, command, payload=None, help=False):
        self.command, self.payload, self.help = command, payload, help


def parse_args(argv):
    """Read COMMAND [--json OBJECT]. The canonical forms skip argparse, whose import and help formatter cost about
    20 ms a call; any other form, an option or flag included, goes through argparse with the same refusals."""
    if len(argv) in (1, 3) and not argv[0].startswith("-") \
            and (len(argv) == 1 or argv[1] == "--json" and not argv[2].startswith("-")):
        return Arguments(argv[0], argv[2] if len(argv) == 3 else None)
    import argparse

    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise PlanError("invalid_request", message)

    parser = Parser(description=__doc__, add_help=False)
    parser.add_argument("command", nargs="?")
    parser.add_argument("--json", dest="payload")
    parser.add_argument("-h", "--help", action="store_true")
    return parser.parse_args(argv)


def reject_constant(value):
    raise ValueError(f"{value} is not JSON")


def main():
    try:
        args = parse_args(sys.argv[1:])
        if not args.command or args.help:
            result = cli.command_catalog()
        else:
            require(args.command in boundary.COMMANDS, f"Unknown command {args.command}.",
                    allowed=sorted(boundary.COMMANDS))
            # A command without fields never reads stdin, so an inherited open pipe cannot block it.
            reads_stdin = boundary.COMMANDS[args.command] and not sys.stdin.isatty()
            raw = args.payload if args.payload is not None else (sys.stdin.read() if reads_stdin else "")
            data = json.loads(raw or "{}", parse_constant=reject_constant)
            result = dispatch_mod.dispatch(args.command, data)
        print(json.dumps({"ok": True, **result}, ensure_ascii=False, allow_nan=False))
        return 0
    except PlanError as exc:
        error = {"code": exc.code, "message": str(exc), **exc.details}
    except (ValueError, RecursionError) as exc:
        # The same request recovers once it parses, so the error shows a valid object and the catalog of fields.
        error = {"code": "invalid_json", "message": str(exc),
                 "hint": 'Send one JSON object, such as {"key": "my-plan"} or {} with no fields. Quote every key and '
                         'string, and use no trailing comma. next_request lists each command\'s fields.',
                 "next_request": {"command": "commands", "request": {}}}
    except OSError as exc:
        error = {"code": "storage_error", "message": str(exc), "help": STORAGE_HELP}
    print(json.dumps({"ok": False, "error": error}, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    # Windows pipes default to the ANSI code page, and PowerShell can prefix a BOM.
    sys.stdin.reconfigure(encoding="utf-8-sig")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
