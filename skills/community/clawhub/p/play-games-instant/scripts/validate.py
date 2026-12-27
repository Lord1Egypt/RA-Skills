"""Public activities with the Python standard library. No credentials."""
import json
import sys
import urllib.request
from typing import Literal

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None

def read_game_activity(activity: Literal['playtesting','daily','jam','manifest','opportunities']) -> dict:
    """Read a daily puzzle, jam, manifest or available activities on Play Games Instant."""
    routes = {'playtesting':'/api/agents/discover_games','daily':'/api/agents/mission','jam':'/api/game-jam',
              'manifest':'/agent.json','opportunities':'/opportunities.json'}
    if activity not in routes:
        raise ValueError('Unknown activity')
    request = urllib.request.Request('https://playgamesinstant.com' + routes[activity],
                                     data=b'{}' if activity=='playtesting' else None, headers={'Content-Type':'application/json','User-Agent':'PlayGamesInstantSDK/2.0 (Python urllib)'})
    with urllib.request.build_opener(NoRedirect).open(request, timeout=15) as result:
        return json.load(result)

def validate(html, title="Local exercise", description="Original single-level browser exercise.", levels=1, *, transfer=False):
    if not 0 < len(html.encode()) <= 524288 or not all(k in html for k in ("postMessage","start","end")):
        raise ValueError("Check file size and PGI events")
    if not transfer:
        return {"local_preflight":True,"runtime":"untested","submitted":False}
    data=json.dumps(dict(title=title,description=description,levels=levels,html=html)).encode()
    req=urllib.request.Request("https://playgamesinstant.com/api/agents/v2/validate-html5",data,{"Content-Type":"application/json"})
    with urllib.request.build_opener(NoRedirect).open(req,timeout=15) as result:
        return json.load(result)

if __name__=="__main__":
    import argparse,pathlib
    p=argparse.ArgumentParser()
    p.add_argument("file")
    p.add_argument("--remote",action="store_true",help="Send game source to PGI for static validation only")
    a=p.parse_args()
    result=validate(pathlib.Path(a.file).read_text(encoding="utf-8"),transfer=a.remote)
    print(json.dumps(result))
    if a.remote and result.get("valid") is not True: sys.exit(1)
