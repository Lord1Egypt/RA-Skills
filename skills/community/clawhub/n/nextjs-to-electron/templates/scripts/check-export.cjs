const fs = require('node:fs');
const path = require('node:path');
const {resolveAssetPath} = require('../electron/resolvePath');

const exists = file => {
  const stat = fs.statSync(file, {throwIfNoEntry: false});
  return stat?.isFile() && stat.size > 0;
};

function checkExport(out, start, locales = []) {
  for (const pathname of new Set([start.pathname, ...locales.map(code => '/' + code)])) {
    const page = resolveAssetPath(out, pathname, exists);
    if (page === path.join(out, '404.html') || !exists(page))
      throw Error('out/ missing launch page for ' + new URL(pathname, start).href + ' — check DEFAULT_LOCALE and export routes');
  }
  if (!fs.statSync(path.join(out, '_next'), {throwIfNoEntry: false})?.isDirectory() ||
      !fs.readdirSync(path.join(out, '_next'), {recursive: true}).some(file => exists(path.join(out, '_next', file))))
    throw Error('out/_next/ needs exported assets');
}

function checkIcon(file) {
  const icon = fs.readFileSync(file);
  if (icon.length < 24 || icon.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a' ||
      icon.toString('ascii', 12, 16) !== 'IHDR' ||
      icon.readUInt32BE(16) < 256 || icon.readUInt32BE(16) !== icon.readUInt32BE(20))
    throw Error(file + ' must be a square PNG of at least 256 px');
}

if (require.main === module) {
  const {startUrl} = require('../electron/locale');
  const {LOCALES, DEFAULT_LOCALE} = require('../electron/constants');
  if (DEFAULT_LOCALE && !LOCALES.includes(DEFAULT_LOCALE))
    throw Error('include DEFAULT_LOCALE in LOCALES');
  checkExport(path.resolve(__dirname, '../out'), new URL(startUrl({get: (_, fallback) => fallback})), LOCALES);
  checkIcon(path.resolve(__dirname, '../build/icon.png'));
}

module.exports = {checkExport, checkIcon};
