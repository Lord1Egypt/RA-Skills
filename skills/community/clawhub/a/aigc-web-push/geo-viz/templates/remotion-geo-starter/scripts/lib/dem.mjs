// Terrarium-encoded DEM tiles (Mapterhorn) → elevations, in Node. Used to keep cameras above ground and to
// build heightmaps for Blender. Tiles must already be downloaded to <dir>/{z}/{x}/{y}.webp.
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import sharp from "sharp";
import { deflateSync } from "node:zlib";

const decodeTerrarium = (r, g, b) => r * 256 + g + b / 256 - 32768;

export const createDem = (dir, z, tileSize = 512) => {
  const cache = new Map();
  const tile = async (x, y) => {
    const key = `${x}/${y}`;
    if (!cache.has(key)) {
      cache.set(
        key,
        readFile(join(dir, `${z}/${x}/${y}.webp`))
          .then((buf) => sharp(buf).removeAlpha().raw().toBuffer({ resolveWithObject: true }))
          .then(({ data, info }) => ({ data, w: info.width }))
          .catch(() => null),
      );
    }
    return cache.get(key);
  };
  /** Elevation in metres (bilinear), or null where no tile was downloaded. */
  const at = async ([lng, lat]) => {
    const n = 2 ** z;
    const fx = ((lng + 180) / 360) * n;
    const s = Math.sin((lat * Math.PI) / 180);
    const fy = (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n;
    const [tx, ty] = [Math.floor(fx), Math.floor(fy)];
    const t = await tile(tx, ty);
    if (!t) return null;
    const px = (fx - tx) * (t.w - 1);
    const py = (fy - ty) * (t.w - 1);
    const [x0, y0] = [Math.floor(px), Math.floor(py)];
    const [x1, y1] = [Math.min(x0 + 1, t.w - 1), Math.min(y0 + 1, t.w - 1)];
    const v = (x, y) => {
      const i = (y * t.w + x) * 3;
      return decodeTerrarium(t.data[i], t.data[i + 1], t.data[i + 2]);
    };
    const [kx, ky] = [px - x0, py - y0];
    return (v(x0, y0) * (1 - kx) + v(x1, y0) * kx) * (1 - ky) + (v(x0, y1) * (1 - kx) + v(x1, y1) * kx) * ky;
  };
  return { at, z, tileSize };
};

/** Minimal 16-bit greyscale PNG writer (big-endian samples, filter 0). Exact, unlike re-encoding pipelines. */
export const png16 = (width, height, values) => {
  const crcTable = Array.from({ length: 256 }, (_, n) => {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    return c >>> 0;
  });
  const crc = (buf) => {
    let c = 0xffffffff;
    for (const b of buf) c = crcTable[(c ^ b) & 0xff] ^ (c >>> 8);
    return (c ^ 0xffffffff) >>> 0;
  };
  const chunk = (type, data) => {
    const len = Buffer.alloc(4);
    len.writeUInt32BE(data.length);
    const body = Buffer.concat([Buffer.from(type, "ascii"), data]);
    const c = Buffer.alloc(4);
    c.writeUInt32BE(crc(body));
    return Buffer.concat([len, body, c]);
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(width, 0);
  ihdr.writeUInt32BE(height, 4);
  ihdr.set([16, 0, 0, 0, 0], 8); // bit depth 16, colour type 0 (grey)
  const raw = Buffer.alloc(height * (1 + width * 2));
  for (let y = 0; y < height; y++) {
    const o = y * (1 + width * 2);
    for (let x = 0; x < width; x++) raw.writeUInt16BE(values[y * width + x], o + 1 + x * 2);
  }
  return Buffer.concat([
    Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    chunk("IHDR", ihdr),
    chunk("IDAT", deflateSync(raw, { level: 6 })),
    chunk("IEND", Buffer.alloc(0)),
  ]);
};
