#!/usr/bin/env python3
"""palette-from-image — извлечение палитры из PNG-картинки (только стандартная библиотека).

PNG декодируется вручную: разбор чанков IHDR/IDAT, zlib-распаковка, отмена фильтров.

Использование:
    python3 palette_from_image.py --input photo.png --colors 6
    python3 palette_from_image.py --input photo.png --colors 6 --json --out palette.json
    python3 palette_from_image.py --demo
    python3 palette_from_image.py --self-test
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

SIG = b"\x89PNG\r\n\x1a\n"


def paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def decode_png(data: bytes) -> tuple[int, int, list[tuple[int, int, int]]]:
    if not data.startswith(SIG):
        raise ValueError("Это не PNG-файл")
    pos = len(SIG)
    width = height = 0
    bit_depth = color_type = 0
    idat = bytearray()
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", body)
            if bit_depth != 8 or interlace != 0:
                raise ValueError("Поддерживается только 8-битный неинтерлейсный PNG")
        elif ctype == b"IDAT":
            idat += body
        elif ctype == b"IEND":
            break
    if not width or not height:
        raise ValueError("В PNG нет заголовка IHDR")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type)
    if channels is None:
        raise ValueError(f"Неподдерживаемый тип цвета: {color_type}")
    raw = zlib.decompress(bytes(idat))
    stride = width * channels
    out = bytearray()
    prev = bytearray(stride)
    pos = 0
    for _ in range(height):
        ftype = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if ftype == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                upleft = prev[i - channels] if i >= channels else 0
                line[i] = (line[i] + paeth(left, prev[i], upleft)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"Неизвестный PNG-фильтр: {ftype}")
        out += line
        prev = line
    pixels: list[tuple[int, int, int]] = []
    for i in range(0, len(out), channels):
        if channels == 1:
            g = out[i]
            pixels.append((g, g, g))
        elif channels == 2:
            g = out[i]
            pixels.append((g, g, g))
        elif channels == 3:
            pixels.append((out[i], out[i + 1], out[i + 2]))
        else:
            r, g, b = out[i], out[i + 1], out[i + 2]
            a = out[i + 3]
            if a < 255:
                r = (r * a + 255 * (255 - a)) // 255
                g = (g * a + 255 * (255 - a)) // 255
                b = (b * a + 255 * (255 - a)) // 255
            pixels.append((r, g, b))
    return width, height, pixels


def to_hex(rgb: tuple[int, int, int]) -> str:
    return "#%02X%02X%02X" % rgb


def luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def distance(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def extract_palette(pixels: list[tuple[int, int, int]], colors: int) -> list[dict]:
    colors = max(1, min(colors, 16))
    buckets: dict[tuple[int, int, int], int] = {}
    for p in pixels:
        key = (p[0] // 16 * 16, p[1] // 16 * 16, p[2] // 16 * 16)
        buckets[key] = buckets.get(key, 0) + 1
    ordered = sorted(buckets.items(), key=lambda kv: -kv[1])
    picked: list[tuple[int, int, int]] = []
    counts: list[int] = []
    for color, count in ordered:
        if any(distance(color, chosen) < 40 for chosen in picked):
            continue
        picked.append(color)
        counts.append(count)
        if len(picked) >= colors:
            break
    total = sum(counts) or 1
    palette = []
    for color, count in zip(picked, counts):
        palette.append({
            "hex": to_hex(color),
            "rgb": list(color),
            "share": round(100 * count / total, 1),
            "luminance": round(luminance(color), 1),
        })
    return palette


def contrast_text(hex_color: str) -> str:
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return "#111111" if luminance((r, g, b)) > 140 else "#FFFFFF"


def render(palette: list[dict], width: int, height: int, source: str) -> str:
    lines = [f"Палитра: {source}", f"Размер: {width}x{height}", ""]
    for i, item in enumerate(palette, start=1):
        lines.append(f"{i}. {item['hex']}  rgb{tuple(item['rgb'])}  "
                     f"{item['share']}%  текст {contrast_text(item['hex'])}")
    lines.append("")
    lines.append("Превью: " + "".join(f"[{p['hex']}]" for p in palette))
    return "\n".join(lines)


def make_png(width: int, height: int, pixels: list[tuple[int, int, int]]) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            r, g, b = pixels[y * width + x]
            raw += bytes((r, g, b))

    def chunk(ctype: bytes, body: bytes) -> bytes:
        return (struct.pack(">I", len(body)) + ctype + body
                + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (SIG + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw)))
            + chunk(b"IEND", b""))


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    # картинка 4x2: левая половина красная, правая синяя
    pixels = [(220, 30, 40)] * 4 + [(20, 40, 200)] * 4
    png = make_png(4, 2, pixels)
    check("сигнатура", png.startswith(SIG))
    w, h, dec = decode_png(png)
    check("размер декодирован", (w, h) == (4, 2))
    check("пикселей 8", len(dec) == 8)
    check("цвета совпали", dec[0] == (220, 30, 40) and dec[-1] == (20, 40, 200))

    pal = extract_palette(dec, 4)
    check("палитра не пуста", len(pal) >= 2)
    check("есть красный", any(p["rgb"][0] > 150 and p["rgb"][1] < 80 for p in pal))
    check("есть синий", any(p["rgb"][2] > 150 and p["rgb"][0] < 80 for p in pal))
    check("доли в сумме ~100", abs(sum(p["share"] for p in pal) - 100) < 1.0)
    check("hex формат", all(p["hex"].startswith("#") and len(p["hex"]) == 7 for p in pal))
    check("яркость посчитана", pal[0]["luminance"] >= 0)

    check("контраст на светлом", contrast_text("#F0F0F0") == "#111111")
    check("контраст на тёмном", contrast_text("#101010") == "#FFFFFF")
    check("рендер", "Палитра:" in render(pal, w, h, "demo.png"))
    check("json сериализуется", json.dumps(pal, ensure_ascii=False) is not None)

    try:
        decode_png(b"not a png")
        check("ошибка на мусоре", False)
    except ValueError:
        check("ошибка на мусоре", True)

    gray = make_png(2, 2, [(128, 128, 128)] * 4)
    check("grayscale ok", len(decode_png(gray)[2]) == 4)

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="palette-from-image — палитра из PNG")
    ap.add_argument("--input", "-i", help="PNG-файл")
    ap.add_argument("--colors", "-c", type=int, default=6, help="сколько цветов (1–16)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", help="файл для сохранения")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        pixels = [(220, 30, 40)] * 4 + [(20, 40, 200)] * 4
        png = make_png(4, 2, pixels)
        tmp = Path("/tmp/palette_from_image_demo.png")
        tmp.write_bytes(png)
        w, h, dec = decode_png(png)
        print(render(extract_palette(dec, args.colors), w, h, tmp.name))
        tmp.unlink()
        return 0

    if not args.input:
        print("Нужен --input (PNG-файл)", file=sys.stderr)
        return 1
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    try:
        w, h, pixels = decode_png(path.read_bytes())
    except ValueError as exc:
        print(f"Не удалось прочитать PNG: {exc}", file=sys.stderr)
        return 1
    palette = extract_palette(pixels, args.colors)
    text = (json.dumps({"source": path.name, "width": w, "height": h, "palette": palette},
                       ensure_ascii=False, indent=2) if args.json
            else render(palette, w, h, path.name))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
