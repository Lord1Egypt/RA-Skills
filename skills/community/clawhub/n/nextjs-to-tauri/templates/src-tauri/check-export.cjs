const fs = require('node:fs');
const path = require('node:path');
const exists = file => {
  const stat = fs.statSync(file, {throwIfNoEntry: false});
  return stat?.isFile() && stat.size > 0;
};

function checkConfig({app, build, bundle, plugins}, project) {
  const route = app?.windows?.find(window => window.label === 'main')?.url;
  if (typeof route !== 'string' || !/^\/(?:[^/?#\\<>]+\/)*$/.test(route) ||
      route.split('/').some(s => s === '.' || s === '..'))
    throw Error('tauri.conf.json: set the main window URL to the shipped directory, e.g. / or /en/');
  if (typeof build?.frontendDist !== 'string' || !build.frontendDist.trim() || URL.canParse(build.frontendDist))
    throw Error('tauri.conf.json: frontendDist must point to a local export directory');
  if (project) checkExport(path.resolve(project, build.frontendDist),route);
  const csp = app.security?.csp;
  const directives = typeof csp === 'string'
    ? Object.fromEntries(csp.split(';').map(directive => directive.trim().split(/\s+/)).map(([name, ...values]) => [name, values]))
    : csp;
  const scripts = [directives?.['script-src'] ?? directives?.['default-src'], directives?.['script-src-elem'], directives?.['script-src-attr']];
  if (!scripts[0] || scripts.some(values => (Array.isArray(values) ? values : String(values ?? '').split(/\s+/))
    .some(source => ['*', "'unsafe-inline'", "'unsafe-eval'"].includes(source))))
    throw Error('tauri.conf.json: configure the production CSP with a restricted script policy');
  if (bundle?.createUpdaterArtifacts || plugins?.updater) {
    const updater = plugins?.updater;
    if (![true, 'v1Compatible'].includes(bundle?.createUpdaterArtifacts) ||
        typeof updater?.pubkey !== 'string' || !updater.pubkey.trim() || updater.pubkey.includes('<') ||
        !Array.isArray(updater.endpoints) || !updater.endpoints.length ||
        !updater.endpoints.every(url => /^https:\/\/[^<>]+$/i.test(url) && URL.canParse(url)))
      throw Error('tauri.conf.json: set updater artifacts, actual public key and HTTPS feed together');
  }
  return route;
}

function checkExport(out, route) {
  const page = path.join(out, route, 'index.html');
  if (!exists(page)) throw Error('missing launch page ' + page + ' — check the export and main window URL');
  if (!fs.statSync(path.join(out, '_next'), {throwIfNoEntry: false})?.isDirectory() ||
      !fs.readdirSync(path.join(out, '_next'), {recursive: true}).some(file => exists(path.join(out, '_next', file))))
    throw Error('frontendDist/_next/ needs exported assets');
}

if (require.main === module) {
  const config = require('./tauri.conf.json');
  checkConfig(config, __dirname);
}

module.exports = {checkConfig};
