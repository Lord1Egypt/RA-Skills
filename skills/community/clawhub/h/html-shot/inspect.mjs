#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { basename, extname } from "node:path";
import { parseArgs } from "node:util";
import { checkCard, svgRootInfo } from "./lib.mjs";

const usage = "Usage: node inspect.mjs [--github-card] [--size WIDTHxHEIGHT] [--format png|jpeg|webp] [--opacity opaque|transparent] [--icon [--ico-sizes 16,20,32,256]] <file> [...]";
const iconDimensions = new Map([
  ["apple-touch-icon.png", 180], ["apple-icon.png", 180],
  ["icon-192.png", 192], ["icon-512.png", 512], ["32x32.png", 32],
  ["128x128.png", 128], ["128x128@2x.png", 256],
]);

function checkBitfields(frame, header, bits) {
  // BI_BITFIELDS stores RGB at byte 40, either following BITMAPINFOHEADER
  // or inside the extended header. V3 and later can also specify alpha.
  if (frame.length < 52) throw new Error("truncated ICO bitmap color masks");
  let used = 0;
  for (const offset of header >= 56 ? [40, 44, 48, 52] : [40, 44, 48]) {
    const mask = frame.readUInt32LE(offset);
    if (offset === 52 && mask === 0) continue;
    if (!mask || mask >= 2 ** bits || (used & mask) !== 0)
      throw new Error("invalid or overlapping ICO bitmap color masks");
    let run = mask;
    while ((run & 1) === 0) run >>>= 1;
    if ((run & (run + 1)) !== 0) throw new Error("non-contiguous ICO bitmap color mask");
    used |= mask;
  }
}

async function icoFrames(buffer, sharp, exactSizes) {
  if (buffer.length < 6 || buffer.readUInt32LE(0) !== 0x10000)
    throw new Error("invalid ICO header");
  const count = buffer.readUInt16LE(4);
  const end = 6 + 16 * count;
  if (end > buffer.length) throw new Error("truncated ICO directory");
  const sizes = [];
  for (let entry = 6; entry < end; entry += 16) {
    const width = buffer[entry] || 256, height = buffer[entry + 1] || 256;
    const size = buffer.readUInt32LE(entry + 8), offset = buffer.readUInt32LE(entry + 12);
    if (size < 12 || offset < end || offset + size > buffer.length)
      throw new Error("invalid ICO frame range");
    const frame = buffer.subarray(offset, offset + size);
    if (frame.readUInt32BE(0) === 0x89504e47) {
      const image = sharp(frame);
      const meta = await image.metadata();
      if (meta.format !== "png" || meta.width !== width || meta.height !== height)
        throw new Error("ICO PNG dimensions disagree with the directory");
      if (buffer.readUInt16LE(entry + 6) === 32 && (frame[24] !== 8 || frame[25] !== 6))
        throw new Error("32bpp ICO frames require 8-bit RGBA PNG; RGB PNG and indexed PNG can fail in WPF");
      await image.stats();
    } else {
      const header = frame.readUInt32LE(0);
      // Windows INFO, V2, V3, V4 and V5 DIB layouts.
      if (![40, 52, 56, 108, 124].includes(header) || header > frame.length ||
          frame.readInt32LE(4) !== width || frame.readInt32LE(8) !== height * 2)
        throw new Error("invalid ICO bitmap header or dimensions");
      const bits = frame.readUInt16LE(14), compression = frame.readUInt32LE(16);
      const declared = buffer.readUInt16LE(entry + 6);
      const bitfields = compression === 3 && (bits === 16 || bits === 32);
      if (frame.readUInt16LE(12) !== 1 || ![1, 4, 8, 16, 24, 32].includes(bits) ||
          (declared && declared !== bits) || (compression !== 0 && !bitfields))
        throw new Error("invalid or unsupported ICO bitmap encoding");
      if (bitfields) checkBitfields(frame, header, bits);
      // BITMAPINFOHEADER stores BI_BITFIELDS masks after the header. Later
      // headers include them. XOR pixels and AND mask rows align independently.
      const colors = frame.readUInt32LE(32) || (bits <= 8 ? 2 ** bits : 0);
      if (bits <= 8 && colors > 2 ** bits) throw new Error("invalid ICO bitmap palette");
      const start = header + (bitfields && header === 40 ? 12 : 0) + colors * 4;
      const stride = depth => Math.ceil(width * depth / 32) * 4;
      if (frame.length < start + height * (stride(bits) + stride(1)))
        throw new Error("truncated ICO bitmap pixels or AND mask");
    }
    if (width === height) sizes.push(width);
    else if (exactSizes) throw new Error("expected square ICO frames");
  }
  if (exactSizes) {
    const actual = [...sizes].sort((a, b) => a - b);
    if (actual.length !== exactSizes.length || actual.some((size, i) => size !== exactSizes[i]))
      throw new Error(`expected exactly ICO sizes ${exactSizes.join(",")}, found ${actual.join(",")}`);
  } else if (![16, 32, 256].every(size => sizes.includes(size)))
    throw new Error("ICO needs 16x16, 32x32 and 256x256 frames");
  return sizes;
}

async function inspect(file, values, sharp) {
  const buffer = readFileSync(file);
  checkCard(file, buffer.length, values["github-card"]);
  const ext = extname(file).toLowerCase();
  if (values.icon && (ext === ".ico" || ext === ".svg")) {
    if (values.size || values.format || values.opacity)
      throw new Error("use raster assertions with a PNG, JPEG or WebP");
    if (ext === ".ico")
      return { file, format: "ico", frames: await icoFrames(buffer, sharp, values.icoSizes), bytes: buffer.length };
    const svg = svgRootInfo(buffer.toString("utf8"));
    if (!svg?.size) throw new Error("SVG icon needs positive intrinsic dimensions or a viewBox");
    return { file, format: "svg", width: svg.size.w, height: svg.size.h, bytes: buffer.length };
  }

  const image = sharp(buffer);
  const meta = await image.metadata();
  const stats = await image.stats();
  const { format, width, height, hasAlpha } = meta;
  const opaque = stats.isOpaque;
  if (values.size && values.size !== `${width}x${height}`)
    throw new Error(`expected ${values.size}, found ${width}x${height}`);
  if (values.format && values.format !== format)
    throw new Error(`expected ${values.format}, found ${format}`);
  if (values.opacity && (values.opacity === "opaque") !== opaque)
    throw new Error(`expected ${values.opacity} pixels, found ${opaque ? "fully opaque" : "non-opaque"} image`);
  if (values.icon) {
    const name = basename(file).toLowerCase();
    const size = iconDimensions.get(name);
    const sizes = name === "icon.png" ? [512, 1024] : [size];
    if (format !== "png" || width !== height || !sizes.includes(width))
      throw new Error(size || name === "icon.png"
        ? `expected a square PNG with size ${sizes.join(" or ")}, found ${width}x${height} ${format}`
        : "unknown PNG icon name. Use --size and --format for custom names");
    if (name.startsWith("apple") && !opaque)
      throw new Error("Apple touch icons must be fully opaque");
  }
  return { file, format, width, height, hasAlpha, opaque, bytes: buffer.length };
}

try {
  const { values, positionals } = parseArgs({ allowPositionals: true, options: {
    help: { type: "boolean" }, "github-card": { type: "boolean" },
    size: { type: "string" }, format: { type: "string" },
    opacity: { type: "string" }, icon: { type: "boolean" },
    "ico-sizes": { type: "string" },
  } });
  if (values.help || !positionals.length) {
    console.log(usage);
    process.exitCode = values.help ? 0 : 1;
  } else {
    if (values.size !== undefined && !/^[1-9]\d*x[1-9]\d*$/.test(values.size))
      throw new Error("--size must be WIDTHxHEIGHT");
    if (values.format !== undefined && !["png", "jpeg", "webp"].includes(values.format))
      throw new Error("--format must be png, jpeg or webp");
    if (values.opacity !== undefined && !["opaque", "transparent"].includes(values.opacity))
      throw new Error("--opacity must be opaque or transparent");
    if (values["ico-sizes"] !== undefined) {
      if (!values.icon || !positionals.some(file => extname(file).toLowerCase() === ".ico"))
        throw new Error("--ico-sizes requires --icon and at least one .ico file");
      const tokens = values["ico-sizes"].split(",");
      const sizes = tokens.map(Number);
      if (tokens.some(token => !/^\d{1,3}$/.test(token.trim())) ||
          sizes.some(size => size < 1 || size > 256) || new Set(sizes).size !== sizes.length)
        throw new Error("--ico-sizes must be a comma-separated list of unique integers from 1 to 256");
      values.icoSizes = sizes.sort((a, b) => a - b);
    }
    const { default: sharp } = await import("sharp").catch(error => {
      throw new Error(`sharp unavailable (${error.code || error.message}); run npm ci`);
    });
    for (const file of positionals) {
      try {
        console.log(JSON.stringify(await inspect(file, values, sharp)));
      } catch (error) {
        console.error(`html-shot/inspect: ${file}: ${error.message.split("\n")[0]}`);
        process.exitCode = 1;
      }
    }
  }
} catch (error) {
  console.error(`html-shot/inspect: ${error.message}`);
  process.exitCode = 1;
}
