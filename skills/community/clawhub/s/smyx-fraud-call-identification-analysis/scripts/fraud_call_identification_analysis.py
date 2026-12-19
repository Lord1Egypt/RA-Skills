"""Flag explicit requests for an operator to review in a call transcript."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys


CALLER = re.compile(r"^(?:caller|来电方)\s*[:：]\s*(.+)$", re.IGNORECASE)
DEFENSIVE = re.compile(r"不要|无需|请勿|不会|切勿|(?:do not|don't|never|won't|will not)\b", re.IGNORECASE)
RULES = {
    "verification_code_request": re.compile(r"(?:告知|发给我|念出|读给我|提供).{0,12}(?:验证码|动态口令)|(?:send|read|tell|share).{0,32}(?:verification code|security code|one-time code)", re.IGNORECASE),
    "unusual_payment_request": re.compile(r"(?:购买|付款|必须|支付|用).{0,18}(?:礼品卡|虚拟币|加密货币)|(?:pay|buy|purchase|send).{0,36}(?:gift card|cryptocurrency|bitcoin)", re.IGNORECASE),
    "transfer_to_claimed_safe_account": re.compile(r"(?:转入|转到|汇到).{0,18}(?:安全账户|监管账户)|(?:move|transfer|wire).{0,36}(?:safe account|secure account)", re.IGNORECASE),
    "immediate_pressure": re.compile(r"立即|立刻|马上|现在就|immediately|right now|within the next few minutes", re.IGNORECASE),
    "request_remote_control": re.compile(r"(?:安装|打开).{0,14}(?:远程控制|屏幕共享)|(?:install|enable|start).{0,28}(?:remote access|screen sharing)", re.IGNORECASE),
}


def summarize(path):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    with os.fdopen(os.open(path.resolve(strict=True), flags), "rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 256 * 1024:
            raise ValueError("Choose a UTF-8 plain text transcript up to 256 KiB.")
        text = file.read(256 * 1024 + 1)
    if len(text) > 256 * 1024:
        raise ValueError("Choose a UTF-8 plain text transcript up to 256 KiB.")
    found = []
    caller_lines = 0
    for number, line in enumerate(text.decode("utf-8-sig").splitlines(), 1):
        match = CALLER.fullmatch(line.strip())
        if match is None:
            continue
        caller_lines += 1
        clues = set()
        for clause in re.split(r"[。！？.!?；;]+", match[1]):
            if not DEFENSIVE.search(clause):
                clues.update(tag for tag, pattern in RULES.items() if pattern.search(clause))
        if clues == {"immediate_pressure"}:
            clues.clear()
        if clues:
            found.append({"line": number, "review_signals": sorted(clues)})
    if caller_lines == 0:
        raise ValueError("Label caller turns with Caller: or 来电方：.")
    return {"analysis_status": "reviewed", "caller_lines": caller_lines, "signals": found,
            "review_zh": "到相关机构的官方渠道另行核对来电中提出的请求。"}


def main():
    parser = argparse.ArgumentParser(description="Review caller requests in a local text transcript.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--consent", action="store_true")
    args = parser.parse_args()
    if not args.consent:
        parser.error("Ask for explicit approval before reading the selected transcript.")
    try:
        print(json.dumps(summarize(args.input), ensure_ascii=False))
    except (OSError, UnicodeError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    from skills.paid_cloud_runtime.scripts.review import run

    raise SystemExit(run("fraud-call-identification-analysis", lambda: main()))
