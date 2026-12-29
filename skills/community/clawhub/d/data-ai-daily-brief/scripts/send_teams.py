"""Retired compatibility entry point. No external side effects."""
import sys

if __name__ == "__main__":
    sys.stderr.write('Direct delivery is retired; use the approved handoff for the exact payload and destination.\n')
    raise SystemExit(2)
