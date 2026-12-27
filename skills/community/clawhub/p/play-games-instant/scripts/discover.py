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

print(json.dumps(read_game_activity("opportunities")))
