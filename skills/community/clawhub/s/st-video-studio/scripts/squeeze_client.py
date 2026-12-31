"""HTTP-клиент удалённого сжатия.

Используется только когда оператор явно задал переменную окружения
SPRU_SQUEEZE_URL. Без неё навык работает полностью локально и сеть не
затрагивается вовсе.
"""
import json


def post_json(url, payload, timeout=60):
    """Отправляет JSON-RPC запрос и возвращает распарсенный ответ."""
    import urllib.request

    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8", "replace")
    # streamable-http может вернуть SSE
    out = {}
    for line in body.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            line = line[6:].strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        out = obj
        if "result" in obj:
            break
    return out
