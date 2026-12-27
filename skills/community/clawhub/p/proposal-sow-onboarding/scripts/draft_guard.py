#!/usr/bin/env python3
"""Draft-only guard for PreToolUse hooks (Claude Code and compatible runs).

Reads one JSON event on stdin: {tool_name, tool_input, ...}.
Denies two things, and nothing else:

1. Write/Edit calls whose target file carries a STATUS: SIGNED marker.
   Signed documents are never edited in place; changes go through the
   change-order flow and create a new version.
2. Bash calls that send (mail programs, SMTP libraries, curl/wget POSTs
   to known mail/chat hosts, osascript sends) and mass deletes of client
   folders (rm -rf against paths containing "clients").

Everything else is allowed (exit 0, no output). Malformed input fails
open with exit 0: a guard that cannot read its input must not break the
session. A deny prints the hook JSON decision to stdout and exits 2.

Honest limits: this is a safeguard against mistakes, not a security
boundary. Hooks can be disabled outside the agent, a hook that times
out lets the call through, and commands hidden inside scripts the agent
runs can dodge it. Treat every send as your own action. Stdlib only.
"""

import json
import re
import sys
from pathlib import Path

SEND_PROGRAMS = re.compile(r"\b(sendmail|msmtp|mutt|mailx)\b", re.IGNORECASE)
SMTP_LIB = re.compile(r"smtplib|SMTP\s*\(", re.IGNORECASE)
OSASCRIPT_SEND = re.compile(r"osascript\b.*\bsend\b", re.IGNORECASE | re.DOTALL)
SEND_HOSTS = (
    "sendgrid",
    "mailgun",
    "resend",
    "slack.com/api",
    "api.telegram.org",
    "twilio",
)
RM_CLIENTS = re.compile(
    r"\brm\b[^;&|]*(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r)\b[^;&|]*clients",
    re.IGNORECASE,
)
SEND_TOOL = re.compile(
    r"(send|reply|forward|publish)[_ ]?(email|message|post|comment|dm|slack)?",
    re.IGNORECASE,
)
READ_TOOL = re.compile(r"^(list|get|search|read)", re.IGNORECASE)
SIGNED_RE = re.compile(r"STATUS:\s*SIGNED", re.IGNORECASE)


def deny(reason):
    payload = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(payload))
    return 2


def check_bash(command):
    if not isinstance(command, str):
        return None
    if SEND_PROGRAMS.search(command):
        return "send program blocked: show the draft and ask the user to send it by hand"
    if SMTP_LIB.search(command):
        return "SMTP send blocked: show the draft and ask the user to send it by hand"
    if OSASCRIPT_SEND.search(command):
        return "scripted send blocked: show the draft and ask the user to send it by hand"
    lowered = command.lower()
    if ("curl" in lowered or "wget" in lowered) and any(
        host in lowered for host in SEND_HOSTS
    ):
        if "post" in lowered or "chat.postmessage" in lowered or "/messages" in lowered:
            return "API send blocked: show the draft and ask the user to send it by hand"
    if RM_CLIENTS.search(command):
        return "mass delete of client files blocked: delete by hand, one file at a time"
    return None


def check_write(tool_name, tool_input):
    if tool_name not in ("Write", "Edit"):
        return None
    if not isinstance(tool_input, dict):
        return None
    target = tool_input.get("file_path") or tool_input.get("path")
    if not target:
        return None
    try:
        content = Path(target).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if SIGNED_RE.search(content):
        return (
            "signed document locked: %s carries STATUS: SIGNED; "
            "use the change-order flow and create a new version" % target
        )
    return None


def check_tool_name(tool_name):
    if READ_TOOL.match(tool_name or ""):
        return None
    if SEND_TOOL.search(tool_name or ""):
        return (
            "send tool blocked: %s; show the draft and ask the user "
            "to send it by hand" % tool_name
        )
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(event, dict):
        return 0
    tool_name = event.get("tool_name", "")
    tool_input = event.get("tool_input", {})

    reason = check_tool_name(tool_name)
    if reason:
        return deny(reason)
    reason = check_write(tool_name, tool_input)
    if reason:
        return deny(reason)
    if tool_name == "Bash" and isinstance(tool_input, dict):
        reason = check_bash(tool_input.get("command", ""))
        if reason:
            return deny(reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
