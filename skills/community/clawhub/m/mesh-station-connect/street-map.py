"""Mesh monitor station: cuts a region out of an OpenStreetMap file, for the page MAP.

mesh-station.py loads this file for "map streets on" and for nothing else. It needs no library.
The source is a PMTiles file with the layers of Protomaps, on a web server or on this computer:
a header, folders that say where each tile is, and the tiles. So a region needs only a few requests.
The specification is at https://github.com/protomaps/PMTiles, the tiles are Mapbox Vector Tiles.

The result is a small set of lines in km east and north of a centre, in steps of 10 m. No coordinate is in it.
But roads and towns show anybody where this is.
"""
import functools
import math
import struct
import urllib.error
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

# The copy of the Protomaps build at Source Cooperative. It allows requests from anywhere and stays at one address.
SOURCE = "https://s3.us-west-2.amazonaws.com/us-west-2.opendata.source.coop/protomaps/openstreetmap/v4.pmtiles"
# Zoom of the source, km to each side, how far a line may be off in km, how many names.
LEVELS = ((6, 500, 1.0, 60), (8, 130, 0.3, 120), (10, 45, 0.09, 150), (12, 16, 0.025, 150))
LINES = ("water", "river", "motor", "road", "border")
MAX_PART = 4 * 1024 * 1024  # of one request, and of one tile after unpacking 8 times that
KM_LAT = 110.574  # the same numbers as for the stations in mesh-station.py, so that both fit together
KM_LON = 111.32


def reader(source, most=MAX_PART):
    """A function that gives bytes from a place in the file. satellite.py uses it, too."""
    def web(start, length):
        ask = urllib.request.Request(source, headers={"Range": f"bytes={start}-{start + length - 1}", "User-Agent": "mesh-monitor-station"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(ask, timeout=30) as answer:
                    if answer.status != 206:
                        raise OSError("the server of the map does not give parts of a file")
                    return answer.read(length)
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    raise FileNotFoundError("the file is not on the server") from None
                if attempt == 2:
                    raise
            except OSError:
                if attempt == 2:
                    raise
        return b""

    def disk(start, length):
        with open(source, "rb") as file:
            file.seek(start)
            return file.read(length)

    part = web if source.startswith("https://") else disk

    def read(start, length):
        if not 0 < length <= most:
            raise ValueError("a part of the map has an odd size")
        found = part(start, length)
        if len(found) != length:
            raise ValueError("the map file ends too early")
        return found

    return read


def unpack(raw):
    pump = zlib.decompressobj(31)
    text = pump.decompress(raw, 8 * MAX_PART)
    if pump.unconsumed_tail:
        raise ValueError("a part of the map is too large")
    return text


def varint(raw, at):
    value = shift = 0
    while True:
        byte = raw[at]
        at += 1
        value |= (byte & 127) << shift
        if byte < 128:
            return value, at
        shift += 7


def varints(raw):
    at, found = 0, []
    while at < len(raw):
        value, at = varint(raw, at)
        found.append(value)
    return found


def fields(raw):
    """The fields of a protobuf message as (number, value)."""
    at = 0
    while at < len(raw):
        key, at = varint(raw, at)
        kind = key & 7
        if kind == 0:
            value, at = varint(raw, at)
        elif kind in (1, 2, 5):
            size, at = varint(raw, at) if kind == 2 else ({1: 8, 5: 4}[kind], at)
            value, at = raw[at:at + size], at + size
        else:
            raise ValueError("a tile of the map is damaged")
        yield key >> 3, value


# ---- the file ---------------------------------------------------------------------

def folder(raw):
    """The entries of a PMTiles folder: first tile, how many tiles, size, place."""
    raw = unpack(raw)
    count, at = varint(raw, 0)
    columns = []
    for _ in range(4):
        column = []
        for _ in range(count):
            value, at = varint(raw, at)
            column.append(value)
        columns.append(column)
    steps, runs, sizes, places = columns
    tile, found = 0, []
    for step, run, size, spot in zip(steps, runs, sizes, places):
        tile += step
        found.append((tile, run, size, spot - 1 if spot else found[-1][3] + found[-1][2]))  # 0: right after the one before
    return found


def tile_number(zoom, x, y):
    """Tiles are numbered along a Hilbert curve, zoom after zoom."""
    number, side = (4 ** zoom - 1) // 3, (1 << zoom) >> 1
    while side:
        right, down = bool(x & side), bool(y & side)
        number += side * side * ((3 * right) ^ down)
        x, y = x & (side - 1), y & (side - 1)
        if not down:
            if right:
                x, y = side - 1 - x, side - 1 - y
            x, y = y, x
        side >>= 1
    return number


class Tiles:
    def __init__(self, source):
        self.read = reader(source)
        head = self.read(0, 127)
        # Version 3, folders and tiles packed with gzip, vector tiles.
        if head[:7] != b"PMTiles" or head[7] != 3 or head[97] != 2 or head[98] != 2 or head[99] != 1:
            raise ValueError("this is not a map file of the right kind")
        root, root_size, _, _, self.leaves, _, self.tiles, _ = struct.unpack("<8Q", head[8:72])
        self.root = folder(self.read(root, root_size))
        self.leaf = functools.cache(lambda spot, size: folder(self.read(self.leaves + spot, size)))

    def find(self, number):
        """Where a tile is, or None: the sea far from any coast has no tiles."""
        entries = self.root
        for _ in range(4):
            entry = next((e for e in reversed(entries) if e[0] <= number), None)
            if entry is None:
                return None
            tile, run, size, spot = entry
            if run:
                return (self.tiles + spot, size) if number < tile + run else None
            entries = self.leaf(spot, size)
        return None

    def tile(self, place):
        return unpack(self.read(*place)) if place else b""


# ---- a tile -------------------------------------------------------------------------

def features(raw):
    """(layer, properties, kind of shape, shape, size of the tile) of the layers that count here."""
    for key, layer in fields(raw):
        if key != 3:
            continue
        name, names, values, found, extent = "", [], [], [], 4096
        for part, value in fields(layer):
            if part == 1:
                name = value.decode()
            elif part == 2:
                found.append(value)
            elif part == 3:
                names.append(value.decode())
            elif part == 4:
                kind, inner = next(fields(value))
                values.append(inner.decode() if kind == 1 else inner if isinstance(inner, int) else None)
            elif part == 5:
                extent = value
        if name not in ("water", "roads", "boundaries", "places"):
            continue
        for one in found:
            parts = dict(fields(one))
            tags = varints(parts.get(2, b""))
            yield name, {names[k]: values[v] for k, v in zip(tags[::2], tags[1::2])}, parts.get(3), parts.get(4, b""), extent


def paths(shape):
    """The lines of a shape in the steps of its tile."""
    numbers = iter(varints(shape))
    x = y = 0
    found = []
    for command in numbers:
        if command & 7 == 7:  # close the ring. The display does that for water
            continue
        for _ in range(command >> 3):
            dx, dy = next(numbers), next(numbers)
            x += (dx >> 1) ^ -(dx & 1)
            y += (dy >> 1) ^ -(dy & 1)
            if command & 7 == 1:
                found.append([])
            found[-1].append((x, y))
    return found


def what(layer, tags, kind):
    """Only what helps to find your way on a small dark display. Woods cost a small computer seconds to draw."""
    sort = tags.get("kind")
    if layer == "water":
        return "water" if kind == 3 else "river" if kind == 2 and sort == "river" else None
    if layer == "roads":
        return {"highway": "motor", "major_road": "road"}.get(sort) if kind == 2 else None
    if layer == "boundaries":
        return "border" if sort == "country" and kind == 2 else None
    return "names" if sort == "locality" and kind == 1 else None


def simpler(line, off):
    """Douglas and Peucker: leaves out points as long as no one was further away than "off"."""
    keep, todo = {0, len(line) - 1}, [(0, len(line) - 1)]
    while todo:
        a, b = todo.pop()
        (ax, ay), (bx, by) = line[a], line[b]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        worst, at = off, None
        for i in range(a + 1, b):
            x, y = line[i][0] - ax, line[i][1] - ay
            away = abs(dy * x - dx * y) / length if length else math.hypot(x, y)
            if away > worst:
                worst, at = away, i
        if at:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [line[i] for i in sorted(keep)]


def level(tiles, lat, lon, zoom, reach, off, most):
    side = 1 << zoom
    km_lon = KM_LON * math.cos(math.radians(lat))

    def tile_at(north, east):
        fair = math.radians(max(-85, min(85, lat + north / KM_LAT)))
        return (lon + east / km_lon + 180) / 360 * side, (1 - math.asinh(math.tan(fair)) / math.pi) / 2 * side

    (left, top), (right, bottom) = tile_at(reach, -reach), tile_at(-reach, reach)
    wanted = [(x, y) for x in range(math.floor(left), math.floor(right) + 1) for y in range(max(0, int(top)), min(side - 1, int(bottom)) + 1)]
    if len(wanted) > 200:
        raise ValueError("this is too close to a pole for a map")
    spots = [tiles.find(tile_number(zoom, x % side, y)) for x, y in wanted]
    with ThreadPoolExecutor(6) as many:
        raw = list(many.map(tiles.tile, spots))
    found, names = {key: [] for key in LINES}, {}
    for (tx, ty), tile in zip(wanted, raw):
        for layer, tags, kind, shape, extent in features(tile):
            key = what(layer, tags, kind)
            if not key:
                continue
            for path in paths(shape):
                line = [(((tx + x / extent) / side * 360 - 180 - lon) * km_lon,
                         (math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (ty + y / extent) / side)))) - lat) * KM_LAT) for x, y in path]
                if key == "names":
                    (east, north), name = line[0], str(tags.get("name") or "")[:40]
                    if name and abs(east) <= reach and abs(north) <= reach:
                        names[name, round(east), round(north)] = [name, round(east, 1), round(north, 1), tags.get("population_rank") or 0]
                    continue
                easts, norths = [p[0] for p in line], [p[1] for p in line]
                wide, high = max(easts) - min(easts), max(norths) - min(norths)
                if min(easts) > reach or max(easts) < -reach or min(norths) > reach or max(norths) < -reach:
                    continue
                if wide * high < (6 * off) ** 2 if key == "water" else wide + high < 3 * off:
                    continue  # smaller than a few pixels
                flat, before = [], (0, 0)
                for east, north in simpler(line, off):
                    now = (round(east * 100), round(north * 100))
                    flat += [now[0] - before[0], now[1] - before[1]]
                    before = now
                found[key].append(flat)
    places = sorted(names.values(), key=lambda n: -n[3])[:most]
    return {"km": reach, **found, "names": [n[:3] for n in places]}


def cut(lat, lon, source=SOURCE):
    """The region around a place, from far to near. Each line is a list of steps of 10 m: east, north, east, north."""
    try:
        tiles = Tiles(source)
        return [level(tiles, lat, lon, *one) for one in LEVELS]
    except (IndexError, KeyError, StopIteration, RuntimeError, struct.error, zlib.error, UnicodeDecodeError) as error:
        raise ValueError(f"the map file is damaged ({type(error).__name__})") from None
