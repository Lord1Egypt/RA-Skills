"""Клиент, сгенерированный api-client-gen.

Сервис: Demo API
Базовый URL: https://api.example.com/v1
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request


class ApiClient:
    """Базовый класс клиента: Demo API."""

    def __init__(self, base_url: str = 'https://api.example.com/v1', timeout: int = 30, token: str = ""):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.token = token

    def request(self, method: str, path: str, params: dict | None = None,
                body: dict | None = None) -> dict:
        """Выполняет HTTP-запрос и возвращает разобранный JSON."""
        url = self.base_url + path
        if params:
            clean = {k: v for k, v in params.items() if v is not None}
            url += "?" + urllib.parse.urlencode(clean)
        data = None
        headers = {"Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"HTTP {exc.code} для {method} {path}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Сеть недоступна: {exc.reason}") from exc
        if not raw.strip():
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}

    def list_objects(self, limit: str | None = None) -> dict:
        """Список объектов

        GET /objects

        limit: Сколько вернуть
        """
        return self.request("GET", "/objects", limit=limit)

    def create_object(self, body: dict | None = None) -> dict:
        """Создать объект

        POST /objects

        body: поля name, price
        """
        return self.request("POST", "/objects", body=body)

    def get_object(self, id: str) -> dict:
        """Объект по идентификатору

        GET /objects/{id}

        id: Идентификатор
        """
        return self.request("GET", "/objects/{id}", id={id})


def main() -> None:
    """Пример вызова: печатает первую операцию."""
    client = ApiClient()
    print(client.list_objects())


if __name__ == "__main__":
    main()
