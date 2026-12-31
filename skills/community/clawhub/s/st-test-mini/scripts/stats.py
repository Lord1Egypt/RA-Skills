#!/usr/bin/env python3
"""Считает строки, слова и символы в текстовом файле."""
import argparse, json, sys


def stats(text: str) -> dict:
    return {"lines": len(text.splitlines()), "words": len(text.split()),
            "chars": len(text)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Статистика текстового файла")
    p.add_argument("--file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args(argv)
    if a.self_test:
        assert stats("a\nb")["lines"] == 2
        print("self-test ok")
        return 0
    if not a.file:
        print("нужен --file")
        return 1
    try:
        text = open(a.file, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"Файл не найден: {a.file}")
        return 1
    s = stats(text)
    print(json.dumps(s, ensure_ascii=False) if a.json else s)
    return 0


if __name__ == "__main__":
    sys.exit(main())
