import {existsSync, readFileSync, readdirSync, statSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import path from 'node:path';
import {parseArgs} from 'node:util';

const exportChecks = createRequire(import.meta.url)('../templates/scripts/check-export.cjs');
const usage = 'Usage: node check-project.mjs [--project <directory>] [--source-only | --unpacked <directory>]';

try {
  const {values} = parseArgs({options: {
    help: {type: 'boolean', short: 'h'},
    project: {type: 'string'},
    'source-only': {type: 'boolean'},
    unpacked: {type: 'string'},
  }});
  if (values.help) console.log(usage);
  else checkProject(values);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

function checkProject(options) {
  const unpacked = options.unpacked;
  if (options['source-only'] && unpacked !== undefined) throw Error(usage);
  const root = path.resolve(options.project ?? '.');
  const read = file => readFileSync(path.join(root, file), 'utf8').replace(/^\uFEFF/, '');
  const source = file => read(file).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  const issues = [];
  const requireRule = (valid, issue) => { if (!valid) issues.push(issue); };
  const pkg = JSON.parse(read('package.json'));
  const deps = pkg.devDependencies ?? {};
  const next = ['next.config.ts','next.config.js','next.config.mjs','next.config.cjs']
    .find(file => existsSync(path.join(root,file)));
  const config = next && source(next);
  requireRule(config && /\boutput\s*:\s*['"]export['"]/.test(config),
    'next.config: enable static export for desktop builds');
  requireRule(config && /\b(?:unoptimized\s*:\s*true|loader\s*:\s*['"]custom['"])/.test(config),
    'next.config: use unoptimized images or an export-compatible custom loader');
  requireRule(deps.electron && deps['electron-builder'], 'package.json: declare electron and electron-builder as devDependencies');
  const build = pkg.scripts?.['electron:build'] ?? '';
  requireRule(/check-export\.cjs\s*&&[^\n]*\belectron-builder\b/.test(build),
    'package.json: electron:build must check the export before packaging');
  requireRule(pkg.scripts?.['test:electron'], 'package.json: define test:electron');
  if (typeof pkg.main !== 'string' || path.isAbsolute(pkg.main) || pkg.main.split(/[\\/]/).includes('..'))
    throw Error('package.json: main must name a project-local Electron entry');
  const main = source(pkg.main);
  requireRule(!/\bwebSecurity\s*:\s*false\b/.test(main), pkg.main+': do not disable webSecurity');
  const relaunch = main.match(/['"]second-instance['"][\s\S]*?\n\s*}\s*\);/)?.[0] ?? '';
  requireRule(['restore','show','focus'].every(action=>relaunch.includes('.'+action+'(')),
    pkg.main+': restore, show and focus the existing window on relaunch');
  for (const [setting, expected] of [['contextIsolation', true], ['sandbox', true], ['nodeIntegration', false]]) {
    const values = [...main.matchAll(new RegExp(`\\b${setting}\\s*:\\s*(true|false)\\b`, 'g'))];
    requireRule(values.length && values.every(([, value]) => value === String(expected)),
      `${pkg.main}: set ${setting} to ${expected} on BrowserWindow`);
  }
  const scheme = main.indexOf('registerScheme(');
  const ready = main.indexOf('.whenReady(');
  requireRule(scheme >= 0 && scheme < ready && main.indexOf('handleProtocol(') > ready,
    `${pkg.main}: register the scheme before ready and attach the protocol handler after ready`);
  const shell = path.dirname(pkg.main);
  const protocol = source(path.join(shell, 'protocol.js'));
  requireRule(/\.registerSchemesAsPrivileged\s*\(/.test(protocol) && /\.handle\s*\(/.test(protocol) &&
    /\bstandard\s*:\s*true\b/.test(protocol) && /\bsecure\s*:\s*true\b/.test(protocol),
    'protocol.js: register a secure standard scheme and serve the export through protocol.handle');
  requireRule(/\.requestSingleInstanceLock\s*\(/.test(main) && /['"]second-instance['"]/.test(main),
    `${pkg.main}: lock the first instance and register the second-instance handler`);
  requireRule(/\.loadURL\s*\(\s*startUrl\s*\(/.test(main),
    `${pkg.main}: load the configured start URL for the packaged window`);
  if (/\bsetupTray\s*\(/.test(main)) {
    requireRule(/['"]window-all-closed['"][\s\S]*?!tray[^\n]*\.quit\s*\(/.test(main),
      `${pkg.main}: quit after the last window closes if tray setup fails`);
  }
  if (/\brequire\s*\(/.test(main) && pkg.type === 'module' && pkg.main.endsWith('.js')) {
    requireRule(JSON.parse(read(path.join(shell, 'package.json'))).type === 'commonjs',
      'electron/package.json: keep CommonJS scope for the shell inside an ESM project');
  }
  // Skip comments before looking for the array boundary, preserving quoted strings.
  const constants = read(path.join(shell, 'constants.js')).replace(
    /(['"`])(?:\\[\s\S]|(?!\1)[^\\])*\1|\/\/.*|\/\*[\s\S]*?\*\//g,
    (token, quote) => quote ? token : ' ');
  const locale = constants.match(/\bDEFAULT_LOCALE\s*=\s*(['"`])([\w-]*)\1/)?.[2];
  const schemeName = constants.match(/\bSCHEME\s*=\s*(['"`])([a-z][a-z\d+.-]*)\1/i)?.[2];
  requireRule(locale !== undefined && schemeName, 'constants.js: declare literal SCHEME and DEFAULT_LOCALE values');
  const list = constants.match(/\bLOCALES\s*=\s*\[([^\]]*)\]/)?.[1];
  const locales = [...(list ?? '').matchAll(/(['"`])([\w-]+)\1/g)].map(match => match[2]);
  if (locale) {
    requireRule(locales.includes(locale),
      'constants.js: include DEFAULT_LOCALE in LOCALES');
  }

  if (pkg.build?.extraResources) {
    const resources = pkg.build.extraResources;
    for (const [from, to] of [['out', 'out'], ['build/icon.png', 'icon.png']]) {
      requireRule(Array.isArray(resources) && resources.some(item => item?.from === from && (item.to ?? from) === to),
        `package.json: map ${from} to ${to} in build.extraResources`);
    }
  } else {
    const builder = read('electron-builder.yml').replace(/\r/g, '');
    const resources = builder.match(/^extraResources:\s*(?:#.*)?\n((?:[ \t]+.*\n?)*)/m)?.[1] ?? '';
    for (const [from, to] of [['out', 'out'], ['build/icon.png', 'icon.png']]) {
      const entries = resources.split(/^\s*-\s+/m).map(entry => Object.fromEntries([...entry.matchAll(
        /(?:^|\n)\s*(from|to):\s*['"]?([^'"\s#]+)['"]?/g)].map(([, key, value]) => [key, value])));
      requireRule(entries.some(item => item.from === from && (item.to ?? from) === to),
        `electron-builder.yml: map ${from} to ${to} in extraResources`);
    }
  }

  collect(() => exportChecks.checkIcon(path.join(root, 'build/icon.png')));
  if (!options['source-only'] && locale !== undefined && schemeName) {
    const start = new URL(`${schemeName}://local/${locale}`);
    collect(() => exportChecks.checkExport(path.join(root, 'out'), start, locales));
    if (unpacked !== undefined) {
      const directory = path.resolve(root, unpacked);
      collect(() => requireRule(readdirSync(directory, {withFileTypes: true})
        .some(entry => entry.isFile() && /\.exe$/i.test(entry.name) && statSync(path.join(directory, entry.name)).size > 0),
        'unpacked directory: missing a nonempty Windows EXE'));
      collect(() => exportChecks.checkExport(path.join(directory, 'resources/out'), start, locales));
      collect(() => exportChecks.checkIcon(path.join(directory, 'resources/icon.png')));
      const digest = file => createHash('sha256').update(readFileSync(file)).digest('hex');
      const inventory = base => readdirSync(path.join(base,'out'),{recursive:true,withFileTypes:true})
        .filter(item=>item.isFile()).map(item=>path.relative(base,path.join(item.parentPath,item.name)));
      const assets = new Set(inventory(root));
      for (const file of inventory(path.join(directory, 'resources')))
        requireRule(assets.has(file), 'unexpected packaged file: ' + file);
      for (const file of ['build/icon.png',...assets]) {
        const packaged = path.join(directory,'resources',file === 'build/icon.png' ? 'icon.png' : file);
        collect(()=>requireRule(digest(path.join(root,file)) === digest(packaged),'stale packaged file: '+file));
      }
    }
  }
  if (issues.length) throw Error(issues.map(issue => `FAIL ${issue}`).join('\n'));
  console.log(`PASS Electron project (${unpacked ? 'unpacked files and export' : options['source-only'] ? 'source only' : 'source and export'})`);

  function collect(check) {
    try { check(); } catch (error) { issues.push(error.message); }
  }
}
