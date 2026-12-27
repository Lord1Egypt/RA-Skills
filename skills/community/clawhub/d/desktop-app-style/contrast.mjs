import {readFileSync} from 'node:fs';

const thresholds = new Map([['text', 4.5], ['large', 3], ['control', 3]]);
const usage = 'Usage: node contrast.mjs text|large|control "#RRGGBB" "#RRGGBB" (use composited colors) or node contrast.mjs --file contrast.json';

function luminance(hex) {
  const [r, g, b] = hex.slice(1).match(/../g).map(pair => {
    const s = parseInt(pair, 16) / 255;
    return s <= 0.04045 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function readPairs(args) {
  if (args[0] === '--file' && args.length === 2) {
    const pairs = JSON.parse(readFileSync(args[1], 'utf8').replace(/^\uFEFF/, ''));
    if (!Array.isArray(pairs) || !pairs.length) throw Error('Supply at least one measured color pair');
    return pairs;
  }
  if (args.length !== 3) throw Error(usage);
  const [role, foreground, background] = args;
  return [{role, foreground, background}];
}

try {
  for (const [index, pair] of readPairs(process.argv.slice(2)).entries()) {
    const {role, foreground, background} = pair ?? {};
    const minimum = thresholds.get(role);
    if (!minimum || ![foreground, background].every(c => typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c)))
      throw Error(`[${index}] Invalid role, foreground or background. ${usage}`);
    const [a, b] = [foreground, background].map(luminance);
    const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    if (process.argv[2] !== '--file') console.log(role, foreground, background, ratio.toFixed(4), 'minimum', minimum);
    if (ratio < minimum) {
      console.error(`[${index}] Increase contrast between foreground and background. ${role} ${ratio.toFixed(4)} < ${minimum}`);
      process.exitCode = 1;
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}
