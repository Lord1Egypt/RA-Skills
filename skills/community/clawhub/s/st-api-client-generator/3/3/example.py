"""Пример использования сгенерированного клиента."""

from client import *


def main() -> None:
    client = ApiClient()
    result = client.list_objects()
    print(result)


if __name__ == "__main__":
    main()
