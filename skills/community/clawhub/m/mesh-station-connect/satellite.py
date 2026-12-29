"""Mesh monitor station: a satellite picture of the region, for the page MAP.

mesh-station.py loads this file for "map satellite on" and for nothing else. It needs no library.
Near the centre it comes from the yearly picture of ESA WorldCover, made from all Sentinel-2 images of 2021.
The two larger ones come from the Sentinel-2 mosaic with 120 m per pixel. The clouds are taken out of both.
Each file is a TIFF with smaller copies of itself inside, so only some blocks are loaded.
The result is three square pictures, in km around a centre like the stations and the streets.
"""
import array
import functools
import itertools
import math
import struct
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor

SOURCE = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/rgbnir/2021/{band}/ESA_WorldCover_10m_2021_v200_{band}{column}_S2RGBNIR.tif"
MOSAIC = "https://sentinel-s2-l2a-mosaic-120.s3.eu-central-1.amazonaws.com/2020/{day}/{zone:02d}{band}/{colour}.tif"
SUMMER = ("8/2", "2/11")  # the ten days from here on, north and south of the equator: little snow
# km to each side, pixels of the picture, which copy inside the file: 3 has 960 m per pixel, 1 has 240 m. The first one reaches as far as the map.
WIDE = ((1000, 1600, 3), (200, 1600, 1))
PICTURES = ((20, 1600, 1),)  # copy 1 has 20 m per pixel
BANDS = "CDEFGHJKLMNPQRSTUVWXX"  # of 8 degrees each, from 80 degrees south
SEA = (200, 260, 420)  # far from land the mosaic is empty
EMPTY = (165, 154, 134)  # looks like the page around the picture, --photo-bg in panel.css
RIM = 0.08  # the widest picture ends softly, in this part of its half width
MAX_BLOCK = 12 * 1024 * 1024
KM_LAT = 110.574  # the same numbers as in mesh-station.py and street-map.py
KM_LON = 111.32
BRIGHTEST = 170  # of 255. The stations and names must stay easier to see than snow
GAP = 40  # pixels. Glaciers are too bright for the satellite and have holes, which get the colour beside them


def tags_inside(head, copy):
    """What a TIFF says about its full picture and about one of the smaller copies."""
    if head[:4] != b"II*\0":
        raise ValueError("this is not a satellite picture of the right kind")
    spot, found = struct.unpack_from("<I", head, 4)[0], []
    for _ in range(copy + 1):
        tags, count_of_tags = {}, struct.unpack_from("<H", head, spot)[0]
        for i in range(count_of_tags):
            tag, kind, count = struct.unpack_from("<HHI", head, spot + 2 + 12 * i)
            form = {3: "H", 4: "I", 12: "d"}.get(kind)
            if form and count <= 1000:
                size = struct.calcsize(f"<{count}{form}")
                at = spot + 10 + 12 * i
                tags[tag] = struct.unpack_from(f"<{count}{form}", head, at if size <= 4 else struct.unpack_from("<I", head, at)[0])
        found.append(tags)
        spot = struct.unpack_from("<I", head, spot + 2 + 12 * count_of_tags)[0]
    return found[0], found[-1]


class Sheet:
    """One copy inside one file: square blocks with red, green, blue and infrared, 16 bits each."""

    def __init__(self, read, copy):
        self.read = read
        _, tags = tags_inside(read(0, 32768), copy)
        # Deflate, differences along the line, four numbers of 16 bits beside each other.
        if [tags[t] for t in (259, 317, 258, 277, 284)] != [(8,), (2,), (16,) * 4, (4,), (1,)] or tags[322] != tags[323]:
            raise ValueError("the satellite picture has another form than expected")
        self.wide, self.high, self.block = tags[256][0], tags[257][0], tags[322][0]
        if not 0 < self.block <= 2048 or not 0 < self.wide <= 40000:
            raise ValueError("the satellite picture has an odd size")
        self.places, self.sizes = tags[324], tags[325]

    def blocks(self):
        return math.ceil(self.wide / self.block)

    def load(self, number):
        size = self.block * self.block * 8
        if not self.sizes[number]:
            return bytes(size)
        raw = zlib.decompressobj().decompress(self.read(self.places[number], self.sizes[number]), size)
        if len(raw) != size:
            raise ValueError("a block of the satellite picture is damaged")
        return raw


def file_name(lat, lon):
    lon = (lon + 180) % 360 - 180
    return f"{'N' if lat >= 0 else 'S'}{abs(lat):02d}", f"{'E' if lon >= 0 else 'W'}{abs(lon):03d}"


def picture(reader, lat, lon, reach, pixels, copy):
    """Rows of (red, green, blue) lines, 16 bits. What the source does not have, for example the open sea, is 0."""
    km_lon = KM_LON * math.cos(math.radians(lat))
    steps = [((i + 0.5) / pixels * 2 - 1) * reach for i in range(pixels)]
    lons = [lon + km / km_lon for km in steps]
    lats = [lat - km / KM_LAT for km in steps]
    if max(map(abs, lats)) > 82:
        raise ValueError("there is no satellite picture so close to a pole")
    corners = [(a, b) for a in range(math.floor(lats[-1]), math.floor(lats[0]) + 1) for b in range(math.floor(lons[0]), math.floor(lons[-1]) + 1)]
    if len(corners) > 60:
        raise ValueError("this is too close to a pole for a satellite picture")

    def open_sheet(corner):
        band, column = file_name(*corner)
        read = reader(SOURCE.format(band=band, column=column), MAX_BLOCK)
        try:
            return Sheet(read, copy)
        except FileNotFoundError:
            return None  # only sea

    with ThreadPoolExecutor(6) as many:
        sheets = dict(zip(corners, many.map(open_sheet, corners)))
        # Which pixels of which block does each column need?
        across = {}
        for (south, west), sheet in sheets.items():
            if sheet:
                spots = [(i, min(sheet.wide - 1, int((value - west) * sheet.wide))) for i, value in enumerate(lons) if west <= value < west + 1]
                for block in sorted({x // sheet.block for _, x in spots}):
                    across.setdefault(south, []).append((sheet, block, [(i, x % sheet.block) for i, x in spots if x // sheet.block == block]))
        rows, loaded, before = [], {}, None
        for value in lats:
            south = math.floor(value)
            row = [array.array("H", bytes(2 * pixels)) for _ in range(3)]
            parts = across.get(south, [])
            down = [min(sheet.high - 1, int((south + 1 - value) * sheet.high)) for sheet, _, _ in parts]
            now = (south, *[y // sheet.block for (sheet, _, _), y in zip(parts, down)])
            if now != before:  # the next line of blocks. The last ones are not needed any more
                jobs = [many.submit(sheet.load, y // sheet.block * sheet.blocks() + block) for (sheet, block, _), y in zip(parts, down)]
                loaded, before = [job.result() for job in jobs], now
            for (sheet, _, spots), y, raw in zip(parts, down, loaded):
                size = sheet.block * 8
                line = array.array("H", raw[y % sheet.block * size:(y % sheet.block + 1) * size])
                if sys.byteorder == "big":
                    line.byteswap()
                for channel in range(3):
                    values = list(itertools.accumulate(line[channel::4]))
                    for i, x in spots:
                        row[channel][i] = values[x] & 0xFFFF
            rows.append(row)
    return rows


# ---- the mosaic: one file for each colour, in the zones of the UTM grid ---------------------------


class Cell:
    """One copy inside the file of one colour for one zone and band of the grid, in metres."""

    def __init__(self, read, copy):
        self.read = read
        full, tags = tags_inside(read(0, 10240), copy)  # a file with nothing but sea is hardly longer
        if [tags[t] for t in (259, 317, 258, 277, 322, 323)] != [(8,), (1,), (16,), (1,), (256,), (256,)]:
            raise ValueError("the satellite picture has another form than expected")
        self.wide, self.high = tags[256][0], tags[257][0]
        if not 0 < self.wide <= 20000 or not 0 < self.high <= 20000:
            raise ValueError("the satellite picture has an odd size")
        self.west, self.north = full[33922][3:5]
        self.pixel = full[33550][0] * full[256][0] / self.wide, full[33550][1] * full[257][0] / self.high
        self.places, self.sizes = tags[324], tags[325]

    def spot(self, east, north):
        """The number of the block and the place in it, or None outside."""
        x, y = math.floor((east - self.west) / self.pixel[0]), math.floor((self.north - north) / self.pixel[1])
        return ((y >> 8) * math.ceil(self.wide / 256) + (x >> 8), (y & 255) << 8 | x & 255) if 0 <= x < self.wide and 0 <= y < self.high else None

    def load(self, number):
        if not self.sizes[number]:
            return array.array("H", bytes(131072))
        block = array.array("H", zlib.decompressobj().decompress(self.read(self.places[number], self.sizes[number]), 131072))
        if len(block) != 65536:
            raise ValueError("a block of the satellite picture is damaged")
        if sys.byteorder == "big":
            block.byteswap()
        return block


def grid(lat, lon, zone):
    """Metres east and north in a zone of the UTM grid, by the series of Krueger. Exact to less than a metre."""
    n = 1 / 298.257223563 / (2 - 1 / 298.257223563)
    size = 0.9996 * 6378137 / (1 + n) * (1 + n * n / 4)
    e = 2 * math.sqrt(n) / (1 + n)
    side = math.radians(lon - zone * 6 + 183)
    slope = math.sinh(math.atanh(math.sin(math.radians(lat))) - e * math.atanh(e * math.sin(math.radians(lat))))
    x, y = math.atan2(slope, math.cos(side)), math.atanh(math.sin(side) / math.sqrt(1 + slope * slope))
    parts = (n / 2 - 2 * n * n / 3, 13 * n * n / 48)
    north = x + sum(a * math.sin(2 * i * x) * math.cosh(2 * i * y) for i, a in enumerate(parts, 1))
    east = y + sum(a * math.cos(2 * i * x) * math.sinh(2 * i * y) for i, a in enumerate(parts, 1))
    return 500000 + size * east, size * north + (0 if lat >= 0 else 10000000)


def wide_picture(reader, lat, lon, reach, pixels, copy):
    """The same rows as picture(), from the mosaic. Files of zones overlap, and what one leaves empty at its edge is in the one beside it."""
    km_lon = KM_LON * math.cos(math.radians(lat))
    steps = [((i + 0.5) / pixels * 2 - 1) * reach for i in range(pixels)]
    lats, lons = [lat - km / KM_LAT for km in steps], [(lon + km / km_lon + 180) % 360 - 180 for km in steps]
    if max(map(abs, lats)) > 80 or reach > 60 * km_lon:
        raise ValueError("there is no satellite picture so close to a pole")
    own = [int((value + 180) // 6) + 1 for value in lons]
    bands = sorted({min(20, max(0, int((value + 80) // 8) + more)) for value in lats for more in (-1, 0, 1)})
    day = SUMMER[lat < 0]
    cells = {}

    def open_cell(key):
        zone, band, colour = key
        try:
            return Cell(reader(MOSAIC.format(day=day, zone=zone, band=band, colour=colour), MAX_BLOCK), copy)
        except FileNotFoundError:
            return None  # only sea

    def cells_of(zone, south):
        """The files of a zone on one side of the equator, where the metres to the north start again."""
        if zone not in cells:
            keys = [(zone, band, colour) for band in dict.fromkeys(BANDS[b] for b in bands) for colour in ("B04", "B03", "B02")]
            opened = list(many.map(open_cell, keys))
            cells[zone] = [(band < "N", opened[i:i + 3]) for i, (_, band, _) in list(enumerate(keys))[::3] if all(opened[i:i + 3])]
        return [three for side, three in cells[zone] if side == south]

    rows, blocks = [], {}
    with ThreadPoolExecutor(12) as many:
        for top in range(0, pixels, 128):
            part = [[array.array("H", bytes(2 * pixels)) for _ in range(3)] for _ in lats[top:top + 128]]
            before, blocks = blocks, {}
            for beside in (0, -1, 1):  # its own zone, then the ones to the west and to the east
                wanted = {}
                for y, line in enumerate(part):
                    value = lats[top + y]
                    for start in range(0, pixels, 16):
                        end = min(start + 16, pixels) - 1
                        if line[0][start:end + 1].count(0) == 0:
                            continue
                        for zone in sorted({own[start], own[end]}):
                            there = (zone + beside - 1) % 60 + 1
                            sheets = cells_of(there, value < 0)
                            if not sheets:
                                continue
                            # Between two places this close, the grid is straight enough.
                            (e1, n1), (e2, n2) = grid(value, lons[start], there), grid(value, lons[end], there)
                            for x in range(start, end + 1):
                                if line[0][x] or own[x] != zone:
                                    continue
                                share = (x - start) / max(1, end - start)
                                for three in sheets:
                                    spot = three[0].spot(e1 + (e2 - e1) * share, n1 + (n2 - n1) * share)
                                    if spot:
                                        wanted.setdefault((three[0], spot[0]), (three, []))[1].append((y, x, spot[1]))
                                        break
                jobs = {}
                for key, (three, _) in wanted.items():
                    jobs[key] = blocks.get(key) or before.get(key) or [many.submit(cell.load, key[1]) for cell in three]
                for key, (_, spots) in wanted.items():
                    blocks[key] = [job if isinstance(job, array.array) else job.result() for job in jobs[key]]
                    for channel, block in enumerate(blocks[key]):
                        for y, x, at in spots:
                            part[y][channel][x] = block[at]
            rows += part
    return rows


def soften(rows, rim):
    """Gives the empty sea its colour. The widest picture goes over into the colour of the page at its end."""
    size = len(rows)
    share = [min(1, min(i + 0.5, size - i - 0.5) / (size / 2) / rim) if rim else 1 for i in range(size)]
    empty = [bytes(not n for n in row[0]) for row in rows]
    nothing = bytes(size)
    for y, row in enumerate(rows):
        above, here, below = empty[y - 1] if y else nothing, empty[y], empty[y + 1] if y + 1 < size else nothing
        for x, colour in enumerate(zip(*row)):
            part = share[y] * share[x]
            # The last pixel before an empty place is often white, so it counts as empty, too.
            sea = here[x] or above[x] or below[x] or here[x - 1 if x else 0] or here[min(x + 1, size - 1)]
            if part < 1 or sea:
                for line, value, page in zip(row, SEA if sea else colour, EMPTY):
                    line[x] = round(page + (value - page) * part)


def fill(rows):
    """Small holes get the colour to the left, so that glaciers do not have black spots."""
    for red, green, blue in rows:
        last, gap = -1, 0
        for i, (r, g, b) in enumerate(zip(red, green, blue)):
            if r or g or b:
                last, gap = i, 0
            elif last >= 0 and gap < GAP:
                gap += 1
                red[i], green[i], blue[i] = red[last], green[last], blue[last]


# ---- JPEG, as small as a photo needs to be ----------------------------------------------

ZIGZAG = sorted(range(64), key=lambda n: (n // 8 + n % 8, n // 8 if (n // 8 + n % 8) % 2 else n % 8))
LIGHT = (16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
         18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99)
COLOUR = (17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66, 99, 99, 99, 99, 99, 99) + (99,) * 32
QUALITY = 0.8  # times these tables, about quality 60


def huffman(numbers):
    """The best code for these numbers: how many codes of each length, the values, and {value: (code, length)}."""
    count = {}
    for n in numbers:
        count[n] = count.get(n, 0) + 1
    order = sorted(count, key=lambda n: -count[n])
    # Code lengths by package and merge, at most 16 bits. The value 256 keeps the code of all ones free.
    leaves = sorted([(1, (256,)), *((count[n], (n,)) for n in order)])
    packed = []
    for _ in range(16):
        pairs = [(a[0] + b[0], a[1] + b[1]) for a, b in zip(packed[::2], packed[1::2])]
        packed = sorted(leaves + pairs, key=lambda p: p[0])
    length = {}
    for _, inner in packed[:2 * len(leaves) - 2]:
        for n in inner:
            length[n] = length.get(n, 0) + 1
    longest = max(length.values())
    if length[256] != longest:  # another value of the longest code takes its place
        other = next(n for n in length if length[n] == longest)
        length[256], length[other] = length[other], length[256]
    values = sorted((n for n in length if n != 256), key=lambda n: (length[n], n))
    codes, code, before = {}, 0, 0
    for n in values:
        code <<= length[n] - before
        before = length[n]
        codes[n] = (code, before)
        code += 1
    return [sum(1 for n in values if length[n] == bits) for bits in range(1, 17)], values, codes


def turn(a, b, c, d, e, f, g, h):
    """The cosine transform of eight numbers, by Arai, Agui and Nakajima. The table for dividing holds the missing factors."""
    s0, s1, s2, s3, d0, d1, d2, d3 = a + h, b + g, c + f, d + e, a - h, b - g, c - f, d - e
    p, q, r, s = s0 + s3, s1 + s2, s1 - s2, s0 - s3
    z = (r + s) * 0.707106781
    i, j, k = d3 + d2, d2 + d1, d1 + d0
    m = (i - k) * 0.382683433
    t, u, v = 0.541196100 * i + m, 1.306562965 * k + m, j * 0.707106781
    w, x = d0 + v, d0 - v
    return p + q, w + u, s + z, x - t, p - q, x + t, s - z, w - u


def divider(table):
    factor = [1.0, 1.387039845, 1.306562965, 1.175875602, 1.0, 0.785694958, 0.541196100, 0.275899379]
    return [1 / (table[y * 8 + x] * factor[x] * factor[y] * 8) for y in range(8) for x in range(8)]


def jpeg(planes, pixels):
    """planes: brightness in full size, both colours in half size, as lines of numbers around 0."""
    tables = [[max(1, min(255, round(n * QUALITY))) for n in table] for table in (LIGHT, COLOUR)]
    order = [[(n % 8 * 8 + n // 8, part[n]) for n in ZIGZAG] for part in map(divider, tables)]  # the blocks come out with x and y changed
    symbols = ([], [], [], [])  # brightness first value and rest, colours first value and rest
    stream = []
    last = [0, 0, 0]

    def block(plane, x, y):
        lines = [turn(*line[x:x + 8]) for line in planes[plane][y:y + 8]]
        found = [n for column in zip(*lines) for n in turn(*column)]
        kind = 1 if plane else 0
        first, *rest = [round(found[at] * part) for at, part in order[kind]]
        step, last[plane] = first - last[plane], first
        size = abs(step).bit_length()
        symbols[2 * kind].append(size)
        stream.append((2 * kind, size, step if step >= 0 else step + (1 << size) - 1, size))
        empty = 0
        for n in rest:
            if n == 0:
                empty += 1
                continue
            while empty > 15:
                symbols[2 * kind + 1].append(0xF0)
                stream.append((2 * kind + 1, 0xF0, 0, 0))
                empty -= 16
            size = abs(n).bit_length()
            symbols[2 * kind + 1].append(empty << 4 | size)
            stream.append((2 * kind + 1, empty << 4 | size, n if n >= 0 else n + (1 << size) - 1, size))
            empty = 0
        if empty:
            symbols[2 * kind + 1].append(0)
            stream.append((2 * kind + 1, 0, 0, 0))

    for y in range(0, pixels, 16):
        for x in range(0, pixels, 16):
            for dy, dx in ((0, 0), (0, 8), (8, 0), (8, 8)):
                block(0, x + dx, y + dy)
            block(1, x // 2, y // 2)
            block(2, x // 2, y // 2)

    codes = [huffman(numbers) for numbers in symbols]
    out, bits, held = bytearray(), 0, 0
    for table, symbol, more, size in stream:
        code, length = codes[table][2][symbol]
        bits = (bits << length | code) << size | more
        held += length + size
        while held >= 8:
            held -= 8
            byte = bits >> held
            out.append(byte)
            if byte == 255:
                out.append(0)
            bits &= (1 << held) - 1
    if held:
        out.append((bits << 8 - held | (1 << 8 - held) - 1) & 255)
        if out[-1] == 255:
            out.append(0)

    def part(mark, body):
        return bytes([255, mark]) + struct.pack(">H", len(body) + 2) + body

    return b"".join([
        b"\xff\xd8", part(0xE0, b"JFIF\0\x01\x01\0\0\x01\0\x01\0\0"),
        *(part(0xDB, bytes([i, *(table[n] for n in ZIGZAG)])) for i, table in enumerate(tables)),
        part(0xC0, struct.pack(">BHHB", 8, pixels, pixels, 3) + bytes([1, 0x22, 0, 2, 0x11, 1, 3, 0x11, 1])),
        *(part(0xC4, bytes([name, *codes[i][0], *codes[i][1]])) for i, name in enumerate((0x00, 0x10, 0x01, 0x11))),
        part(0xDA, bytes([3, 1, 0x00, 2, 0x11, 3, 0x11, 0, 63, 0])), bytes(out), b"\xff\xd9"])


@functools.cache
def tone():
    """From 16 bits to the brightness on a dark display. Dark woods become visible, and snow does not blind."""
    return [round(min(1, n / 5000) ** 0.55 * BRIGHTEST) for n in range(65536)]


def compress(rows):
    """Splits the colours and makes the JPEG."""
    shade = tone()
    light, blues, reds = [], [], []
    for red, green, blue in rows:
        r, g, b = [shade[n] for n in red], [shade[n] for n in green], [shade[n] for n in blue]
        light.append([0.299 * x + 0.587 * y + 0.114 * z - 128 for x, y, z in zip(r, g, b)])
        blues.append([-0.1687 * x - 0.3313 * y + 0.5 * z for x, y, z in zip(r, g, b)])
        reds.append([0.5 * x - 0.4187 * y - 0.0813 * z for x, y, z in zip(r, g, b)])

    def half(plane):
        return [[(a + b + c + d) / 4 for a, b, c, d in zip(one[::2], one[1::2], two[::2], two[1::2])] for one, two in zip(plane[::2], plane[1::2])]

    return jpeg((light, half(blues), half(reds)), len(rows))


def pictures(lat, lon, reader):
    """[(km to each side, JPEG)], from far to near. "reader" comes from street-map.py and reads a part of a file."""
    found = []
    for make, (reach, pixels, copy) in [(wide_picture, one) for one in WIDE] + [(picture, one) for one in PICTURES]:
        try:
            rows = make(reader, lat, lon, reach, pixels, copy)
        except (IndexError, KeyError, struct.error, zlib.error) as error:
            raise ValueError(f"the satellite picture is damaged ({type(error).__name__})") from None
        if not any(any(line) for row in rows for line in row):
            raise ValueError("there is no satellite picture of this place")
        if make is picture:
            fill(rows)
        else:
            soften(rows, RIM if not found else 0)
        found.append((reach, compress(rows)))
    return found
