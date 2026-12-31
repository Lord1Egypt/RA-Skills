#!/usr/bin/env python3
"""svg-icon-gen — генерация простых SVG-иконок без внешних библиотек.

Использование:
    python3 svg_icon_gen.py --shape circle --size 64 --color "#111111" --out icon.svg
    python3 svg_icon_gen.py --shape arrow --fill "#f5c518" --stroke "#111111"
    python3 svg_icon_gen.py --list-shapes
    python3 svg_icon_gen.py --demo
    python3 svg_icon_gen.py --self-test

Что делает:
  1) Собирает SVG-файл из геометрической фигуры: circle, square, triangle, star,
     arrow, diamond, line, bolt.
  2) Задаёт размер (viewBox и width/height), заливку, обводку, толщину линии,
     скругление и необязательный фон.
  3) Печатает готовый SVG в stdout или пишет в файл (--out).
  4) Проверяет, что результат — корректный XML (парсер стандартной библиотеки).
  Код выхода: 0 — успех, 1 — ошибка ввода, 2 — результат не проходит проверку XML.
"""
from __future__ import annotations

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SHAPES = ("circle", "square", "triangle", "star", "arrow", "diamond", "line", "bolt")
SVG_NS = "http://www.w3.org/2000/svg"


def star_points(cx: float, cy: float, r: float, inner: float = 0.42) -> str:
    import math
    pts = []
    for i in range(10):
        radius = r if i % 2 == 0 else r * inner
        angle = math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + radius * math.cos(angle):.2f},{cy - radius * math.sin(angle):.2f}")
    return " ".join(pts)


def shape_element(shape: str, size: int, fill: str, stroke: str, stroke_width: int,
                  radius: int) -> str:
    c = size / 2
    stroke_attrs = f' stroke="{stroke}" stroke-width="{stroke_width}" stroke-linejoin="round"'
    if shape == "circle":
        r = c - stroke_width
        return f'<circle cx="{c}" cy="{c}" r="{r}" fill="{fill}"{stroke_attrs}/>'
    if shape == "square":
        inset = stroke_width
        return (f'<rect x="{inset}" y="{inset}" width="{size - 2 * inset}" '
                f'height="{size - 2 * inset}" rx="{radius}" fill="{fill}"{stroke_attrs}/>')
    if shape == "triangle":
        return (f'<polygon points="{c},{stroke_width} {size - stroke_width},{size - stroke_width} '
                f'{stroke_width},{size - stroke_width}" fill="{fill}"{stroke_attrs}/>')
    if shape == "diamond":
        return (f'<polygon points="{c},{stroke_width} {size - stroke_width},{c} '
                f'{c},{size - stroke_width} {stroke_width},{c}" fill="{fill}"{stroke_attrs}/>')
    if shape == "star":
        return f'<polygon points="{star_points(c, c, c - stroke_width)}" fill="{fill}"{stroke_attrs}/>'
    if shape == "arrow":
        head = size * 0.3
        return (f'<polygon points="{stroke_width},{c - head * 0.6} {size - head},{c - head * 0.6} '
                f'{size - head},{c - head} {size - stroke_width},{c} {size - head},{c + head} '
                f'{size - head},{c + head * 0.6} {stroke_width},{c + head * 0.6}" '
                f'fill="{fill}"{stroke_attrs}/>')
    if shape == "line":
        return (f'<line x1="{stroke_width}" y1="{c}" x2="{size - stroke_width}" y2="{c}" '
                f'stroke="{stroke}" stroke-width="{max(1, stroke_width * 2)}" stroke-linecap="round"/>')
    if shape == "bolt":
        return (f'<polygon points="{c * 1.2},{stroke_width} {c * 0.6},{c} {c * 1.05},{c} '
                f'{c * 0.8},{size - stroke_width} {c * 1.45},{c * 0.9} {c},{c * 0.9} '
                f'{c * 1.25},{stroke_width}" fill="{fill}"{stroke_attrs}/>')
    raise ValueError(f"неизвестная фигура: {shape}")


def build_svg(shape: str, size: int, fill: str, stroke: str, stroke_width: int,
              radius: int, background: str | None, title: str) -> str:
    body = shape_element(shape, size, fill, stroke, stroke_width, radius)
    bg = ""
    if background:
        bg = f'<rect x="0" y="0" width="{size}" height="{size}" rx="{radius}" fill="{background}"/>'
    label = f"<title>{title}</title>" if title else ""
    return (f'<svg xmlns="{SVG_NS}" width="{size}" height="{size}" '
            f'viewBox="0 0 {size} {size}" role="img">{label}{bg}{body}</svg>')


def is_valid_xml(svg: str) -> bool:
    try:
        ET.fromstring(svg)
    except ET.ParseError:
        return False
    return True


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    svg = build_svg("circle", 64, "#111111", "#222222", 2, 4, None, "точка")
    check("есть svg", svg.startswith("<svg"))
    check("есть namespace", SVG_NS in svg)
    check("размер", 'width="64"' in svg and 'viewBox="0 0 64 64"' in svg)
    check("заголовок", "<title>точка</title>" in svg)
    check("xml валиден", is_valid_xml(svg))
    for shape in SHAPES:
        check(f"фигура {shape} строится", is_valid_xml(build_svg(shape, 48, "#000", "#000", 1, 0, None, "")))
    check("фон добавляется", "<rect" in build_svg("square", 32, "#000", "#000", 1, 0, "#fff", ""))
    check("звезда имеет 10 точек", len(build_svg("star", 64, "#000", "#000", 1, 0, None, "").split('points="')[1].split('"')[0].split()) == 10)
    check("скругление в квадрате", 'rx="6"' in build_svg("square", 64, "#000", "#000", 1, 6, None, ""))
    check("линия — stroke", "<line" in build_svg("line", 64, "#000", "#000", 2, 0, None, ""))
    try:
        shape_element("nope", 32, "#000", "#000", 1, 0)
        ok = False
    except ValueError:
        ok = True
    check("неизвестная фигура — ошибка", ok)
    check("json списка фигур", json.dumps(list(SHAPES)) is not None)

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="svg-icon-gen — генерация простых SVG-иконок")
    ap.add_argument("--shape", default="circle", help="фигура: " + ", ".join(SHAPES))
    ap.add_argument("--size", type=int, default=64, help="размер иконки в пикселях")
    ap.add_argument("--fill", default="#f5c518", help="цвет заливки")
    ap.add_argument("--stroke", default="#111111", help="цвет обводки")
    ap.add_argument("--stroke-width", type=int, default=2, help="толщина обводки")
    ap.add_argument("--radius", type=int, default=0, help="скругление углов")
    ap.add_argument("--background", default=None, help="цвет фона (необязательно)")
    ap.add_argument("--title", default="", help="подпись внутри SVG")
    ap.add_argument("--out", help="файл для записи SVG")
    ap.add_argument("--list-shapes", action="store_true", help="показать список фигур")
    ap.add_argument("--demo", action="store_true", help="демо-пример")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.list_shapes:
        for shape in SHAPES:
            print(shape)
        return 0
    if args.demo:
        print("Демо: иконка «стрелка» 64×64")
        print(build_svg("arrow", 64, "#f5c518", "#111111", 2, 4, "#ffffff", "Стрелка"))
        return 0

    if args.shape not in SHAPES:
        print(f"Неизвестная фигура '{args.shape}'. Доступны: {', '.join(SHAPES)}", file=sys.stderr)
        return 1
    if not 8 <= args.size <= 1024:
        print("--size должен быть от 8 до 1024", file=sys.stderr)
        return 1
    if args.stroke_width < 0:
        print("--stroke-width не может быть отрицательным", file=sys.stderr)
        return 1
    svg = build_svg(args.shape, args.size, args.fill, args.stroke, args.stroke_width,
                    args.radius, args.background, args.title)
    if not is_valid_xml(svg):
        print("Сгенерированный SVG не проходит проверку XML", file=sys.stderr)
        return 2
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(svg + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(svg)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
