import {existsSync, readFileSync, readdirSync} from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {parseArgs} from 'node:util';

const {checkConfig} = createRequire(import.meta.url)('../templates/src-tauri/check-export.cjs');
const usage = 'Usage: node check-project.mjs [--project <directory>] [--source-only]';

try {
  const {values} = parseArgs({options: {
    help: {type: 'boolean', short: 'h'},
    project: {type: 'string'},
    'source-only': {type: 'boolean'},
  }});
  if (values.help) console.log(usage);
  else checkProject(path.resolve(values.project ?? '.'), values['source-only']);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

function checkProject(root, sourceOnly) {
  const read = file => readFileSync(path.join(root, file), 'utf8').replace(/^\uFEFF/, '');
  const source = file => read(file).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  const json = file => JSON.parse(read(file));
  const pkg = json('package.json');
  const config = json('src-tauri/tauri.conf.json');
  const issues = [];
  const requireRule = (valid, issue) => { if (!valid) issues.push(issue); };
  const build = pkg.scripts?.['build:tauri'] ?? '';
  const jsDeps = {...pkg.dependencies, ...pkg.devDependencies};
  requireRule(/\bTAURI_BUILD\s*=\s*['"]?1\b/.test(build) && /\bnext\s+build\b[^\n]*&&[^\n]*check-export\.cjs\b/.test(build),
    'package.json: build:tauri must enable TAURI_BUILD, run next build, then check the export');
  const before = config.build?.beforeBuildCommand;
  requireRule(/\b(?:yarn|npm|pnpm|bun)\s+(?:run\s+)?build:tauri\b/.test(typeof before === 'string' ? before : before?.script ?? ''),
    'tauri.conf.json: beforeBuildCommand must run build:tauri');
  const next = ['next.config.ts', 'next.config.mjs', 'next.config.js', 'next.config.cjs']
    .find(file => existsSync(path.join(root, file)));
  if (next) {
    const text = source(next);
    requireRule(/\b(?:unoptimized\s*:\s*true|loader\s*:\s*['"]custom['"])/.test(text),
      next+': use unoptimized images or an export-compatible custom loader');
    requireRule(/\bTAURI_BUILD\b/.test(text) && /\boutput\s*:\s*['"]export['"]/.test(text) &&
      /\btrailingSlash\s*:\s*true\b/.test(text), `${next}: gate export and trailingSlash with TAURI_BUILD`);
  } else issues.push('Missing next.config file for the desktop export');
  requireRule(pkg.version && pkg.version === config.version, 'package.json and tauri.conf.json: synchronize the desktop version');
  if (config.mainBinaryName !== undefined) requireRule(/^[\w.-]+$/.test(config.mainBinaryName),
    'tauri.conf.json: mainBinaryName must be a filename without spaces');

  const rust = ['src-tauri/src/lib.rs', 'src-tauri/src/main.rs']
    .filter(file => existsSync(path.join(root, file))).map(source).join('\n');
  const cargo = read('src-tauri/Cargo.toml');
  const cargoHas = name => new RegExp(`^\\s*["']?${name}["']?\\s*=`, 'm').test(cargo) ||
    new RegExp(`^\\[dependencies\\.${name}\\]`, 'm').test(cargo);
  const registrations = [...rust.matchAll(/\.plugin\s*\(\s*tauri_plugin_(\w+)::/g)].map(([, name]) => name);
  requireRule(registrations[0] === 'single_instance' && cargoHas('tauri-plugin-single-instance'),
    'native shell: declare single-instance and register it before other plugins');
  for (const plugin of new Set(registrations))
    requireRule(cargoHas('tauri-plugin-' + plugin.replaceAll('_', '-')), `Cargo.toml: declare registered plugin ${plugin}`);

  const capabilities = path.join(root, 'src-tauri/capabilities');
  const permissions = new Set((existsSync(capabilities) ? readdirSync(capabilities) : [])
    .filter(file => file.endsWith('.json')).flatMap(file => {
      const value = json(path.join('src-tauri/capabilities', file));
      const entries = Array.isArray(value) ? value : value.capabilities ?? [value];
      return entries.filter(entry => entry.local !== false && [...(entry.windows ?? []), ...(entry.webviews ?? [])]
        .some(label => label === 'main' || label === '*')).flatMap(entry => entry.permissions ?? []);
    }).map(permission => typeof permission === 'string' ? permission : permission.identifier));
  const updater = Boolean(config.bundle?.createUpdaterArtifacts || config.plugins?.updater);
  for (const dir of ['src/app/desktop','app/desktop','desktop']) {
    if (!existsSync(path.join(root,dir))) continue;
    for (const file of readdirSync(path.join(root,dir),{withFileTypes:true})) {
      if (!file.isFile() || !/\.[jt]sx?$/.test(file.name)) continue;
      const name = path.join(dir,file.name);
      const text = source(name);
      for (const [,pkgName] of text.matchAll(/(?:from\s*|import\s*\(\s*)['"](@tauri-apps\/(?:api|plugin-[\w-]+))(?:\/[^'"]*)?['"]/g))
        requireRule(jsDeps[pkgName],name+': missing dependency '+pkgName);
      if (!updater) requireRule(!/\buseAutoUpdate\s*\(/.test(text),name+': remove disabled updater hook');
    }
  }
  for (const hasLayer of [Boolean(jsDeps['@tauri-apps/plugin-updater']), cargoHas('tauri-plugin-updater'),
    registrations.includes('updater'), [...permissions].some(permission => permission?.startsWith('updater:'))]) {
    if (hasLayer !== updater) {
      issues.push('updater: align JS dependency, Cargo dependency, Rust registration, main-window permissions and bundle configuration');
      break;
    }
  }
  const allows = (plugin, command) => !permissions.has(plugin+':deny-'+command) &&
    (permissions.has(plugin+':default') || permissions.has(plugin+':allow-'+command));
  if (updater) requireRule(['check','download','install'].every(command => allows('updater',command)),
    'updater: allow check, download and install in the main window');
  if (updater) requireRule(jsDeps['@tauri-apps/plugin-process'] && cargoHas('tauri-plugin-process') &&
    registrations.includes('process') && allows('process','restart'),
  'updater: declare and register the process plugin and allow restart in the main window');
  if (jsDeps['@tauri-apps/plugin-opener']) requireRule(cargoHas('tauri-plugin-opener') && registrations.includes('opener') &&
    allows('opener','open-url'),
  'opener: declare and register the plugin and allow opening links in the main window');

  try {
    checkConfig(config, sourceOnly ? undefined : path.join(root,'src-tauri'));
  } catch (error) { issues.push(error.message); }
  if (issues.length) throw Error(issues.map(issue => `FAIL ${issue}`).join('\n'));
  console.log(`PASS Tauri project (${sourceOnly ? 'source only' : 'source and export'})`);
}
