// Standalone in both skills. Encode each candidate from the same source.
const candidates = {
  png: [
    ["lossless", { compressionLevel: 9 }],
    ["filtered", { compressionLevel: 9, adaptiveFiltering: true }],
    ["colors16", { palette: true, colours: 16, dither: 0, compressionLevel: 9 }],
    ["adaptive", { palette: true, quality: 80, effort: 10, dither: 0, compressionLevel: 9 }],
    ["colors256", { palette: true, colours: 256, dither: 0, compressionLevel: 9 }],
  ],
  jpeg: [["moz82", { quality: 82, mozjpeg: true }], ["moz90", { quality: 90, mozjpeg: true }]],
  webp: [["q82", { quality: 82, effort: 4 }], ["q90", { quality: 90, effort: 4 }]],
};

async function pixels(image) {
  return image.clone().toColourspace("srgb").ensureAlpha().raw().toBuffer({ resolveWithObject: true });
}

function psnr(a, b) {
  if (a.info.width !== b.info.width || a.info.height !== b.info.height ||
      a.info.channels !== 4 || b.info.channels !== 4) return -Infinity;
  let error = 0;
  for (let i = 0; i < a.data.length; i += 4) {
    if (a.data[i + 3] !== b.data[i + 3]) return -Infinity;
    for (let j = i; j < i + 3; j++) error += (a.data[j] - b.data[j]) ** 2;
  }
  return 10 * Math.log10(255 ** 2 * a.data.length * 0.75 / error);
}

// The baseline is the original upload or the normal render at the requested size.
// A PNG render already uses compressionLevel 9, so skip that duplicate encode.
export async function optimize(sharp, source, format, bytes, minPsnr = 40, rendered = false) {
  let best = null;
  let reference;
  for (const [name, options] of candidates[format]) {
    if (rendered && name === "lossless") continue;
    // Filtered rows can rescue smooth gradients when the normal PNG grew.
    if (name === "filtered" && best) continue;
    try {
      const data = await source.clone()[format](options).toBuffer();
      if (data.length >= (best?.data.length ?? bytes)) continue;
      reference ??= await pixels(source);
      const score = psnr(reference, await pixels(sharp(data)));
      if (score < minPsnr || (score !== Infinity && data.length > bytes * 0.95)) continue;
      best = { data, name, score };
    } catch {
      // A failed optional encoder or decode must never replace a usable baseline.
      continue;
    }
  }
  return best;
}
