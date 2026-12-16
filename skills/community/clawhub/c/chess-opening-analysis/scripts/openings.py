"""Read one monthly response or an array of monthly responses from stdin."""
import argparse
from collections import Counter, defaultdict
import json
import re
import sys

DRAWS = {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username", type=str.casefold)
    args = parser.parse_args()
    try:
        payload = json.load(sys.stdin)
        months = payload if isinstance(payload, list) else [payload]
        groups, skipped, seen = defaultdict(Counter), Counter(), set()
        for month in months:
            for game in month["data"]["data"]["games"]:
                if game.get("rules") != "chess":
                    skipped["other rules"] += 1
                    continue
                colors = [c for c in ("white", "black") if game[c]["username"].casefold() == args.username]
                if len(colors) != 1:
                    skipped["different player"] += 1
                    continue
                game_id = game.get("uuid") or game.get("url")
                if not game_id or game_id in seen:
                    skipped["missing ID or duplicate"] += 1
                    continue
                seen.add(game_id)
                color = colors[0]
                own = game[color]["result"]
                other = game["black" if color == "white" else "white"]["result"]
                result = ("wins" if own == "win" else "losses" if other == "win"
                          else "draws" if own in DRAWS else None)
                if not result:
                    skipped["unknown result"] += 1
                    continue
                match = re.search(r'^\[ECO "([A-E][0-9]{2})"\]\s*$', game.get("pgn") or "", re.M)
                eco = match.group(1) if match else "unknown"
                key = (game["time_class"], color, eco)
                groups[key][result] += 1
    except (ValueError, TypeError, KeyError, AttributeError):
        parser.error("expected Chess.com monthly game responses")
    rows = []
    for (speed, color, eco), counts in sorted(groups.items()):
        n = sum(counts.values())
        rows.append(dict(time_class=speed, color=color, eco=eco, games=n,
                         wins=counts["wins"], draws=counts["draws"], losses=counts["losses"],
                         win_pct=round(100*counts["wins"]/n, 1),
                         score_pct=round(100*(counts["wins"]+counts["draws"]/2)/n, 1)))
    print(json.dumps(dict(groups=rows, skipped=dict(skipped))))


if __name__ == "__main__":
    main()
