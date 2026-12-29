import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {basename, win32} from 'node:path';
import {isDeepStrictEqual as same} from 'node:util';

const read = file => readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
const json = file => JSON.parse(read(file));
const text = s => typeof s === 'string' && s.trim().length > 0;
function digest(file) {
  const bytes = readFileSync(file);
  require(bytes.length, 'empty package');
  return createHash('sha256').update(bytes).digest('hex');
}
const hash = value => typeof value === 'string' && /^[a-f\d]{64}$/i.test(value);
const count = n => Number.isSafeInteger(n) && n >= 0;
const list = a => Array.isArray(a) && a.length > 0;

function require(ok, message) {
  if (!ok) throw Error(message);
}

function installer(file, policy) {
  const language = policy ? json(policy).installerLanguage?.innoMessagesFile : 'compiler:Default.isl';
  require(text(language), 'missing installerLanguage.innoMessagesFile');
  let section = '';
  const setup = new Map(), languages = [];
  for (const raw of read(file).split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith(';')) continue;
    require(!line.startsWith('#'), 'use an expanded Inno script');
    if (/^\[.+\]$/.test(line)) section = line.toLowerCase();
    else if (section === '[languages]') languages.push(line);
    else if (section === '[setup]') {
      const match = line.match(/^([^=]+)=(.*)$/);
      require(match && !line.includes('{#'), 'expand [Setup] first');
      const key = match[1].trim().toLowerCase();
      require(!setup.has(key), 'duplicate [Setup] ' + key);
      setup.set(key, match[2].trim());
    } else if (section === '[uninstalldelete]') {
      require(!/\bName:\s*"?\{app\}(?:\\\*)?"?(?:\s*;|$)/i.test(line), 'blanket uninstall deletion');
    }
  }
  for (const field of ['AppId','UninstallDisplayName','SetupIconFile','UninstallDisplayIcon','DefaultDirName'])
    require(text(setup.get(field.toLowerCase())), 'missing ' + field);
  require(!setup.has('uninstalliconfile'), 'obsolete UninstallIconFile');
  const scope = setup.get('privilegesrequired')?.toLowerCase();
  require(['lowest','admin'].includes(scope), 'declare PrivilegesRequired');
  const dir = setup.get('defaultdirname').replace(/^"(.*)"$/, '$1').trim();
  require(!(scope === 'lowest' && /^\{(?:commonpf|pf)(?:32|64)?\}/i.test(dir)) &&
    !(scope === 'admin' && /^\{(?:localappdata|userappdata|userpf(?:32|64)?|userdesktop|userdocs|userprograms|userstartmenu|userstartup)\}/i.test(dir)),
    'scope conflicts with DefaultDirName');
  require(/^(no|false|0)$/i.test(setup.get('showlanguagedialog')), 'disable ShowLanguageDialog');
  const entry = languages[0] ?? '';
  const message = entry.match(/(?:^|;)\s*MessagesFile:\s*"?([^";]+)"?\s*(?:;|$)/i)?.[1]?.trim();
  require(languages.length === 1 && /(?:^|;)\s*Name:\s*"?[\w-]+"?\s*(?:;|$)/i.test(entry) &&
    message?.toLowerCase() === language.toLowerCase(), 'expected one [Languages] entry matching MessagesFile');
}

function packages(file) {
  const data = json(file);
  require(list(data.projects), 'missing projects');
  for (const project of data.projects) {
    require(text(project.path) && list(project.frameworks), 'missing project path or frameworks');
    for (const framework of project.frameworks) {
      require(text(framework.framework), 'missing framework');
      for (const pkg of [...(framework.topLevelPackages ?? []), ...(framework.transitivePackages ?? [])]) {
        require(text(pkg.id) && text(pkg.resolvedVersion), 'invalid package row');
        require(!pkg.vulnerabilities?.length, pkg.id + ' vulnerable ' + pkg.resolvedVersion);
        require(!pkg.latestVersion || pkg.latestVersion === pkg.resolvedVersion,
          pkg.id + ' review ' + pkg.resolvedVersion + ' -> ' + pkg.latestVersion);
      }
    }
  }
  require(!data.logs?.length, 'review package source diagnostics');
}

function runtime(file, sdk, patch, date) {
  const data = json(file);
  const channel = /^(1[01]\.0)\.\d{3,}$/.exec(sdk)?.[1];
  require(channel && sdk === data['latest-sdk'] &&
    (!Object.hasOwn(data,'channel-version') || data['channel-version'] === channel), 'SDK differs from release channel');
  require(patch.startsWith(channel + '.') && /^1[01]\.0\.\d+$/.test(patch) &&
    patch === data['latest-runtime'], 'runtime differs from SDK channel');
  const limit = data['eol-date'];
  require(['active','maintenance'].includes(data['support-phase']) && /^\d{4}-\d\d-\d\d$/.test(limit) &&
    new Date(limit).toISOString().slice(0,10) === limit && date <= limit, 'unsupported channel or expired release');
}

function startup(s) {
  const modes = new Map([['plain','Plain'], ['admin','Install'], ['off','Uninstall']]);
  require(['pending','unknown','failed','confirmed','writing','uncertain'].includes(s.state) &&
    ['edit','save','repair','other','data'].includes(s.action) && modes.has(s.mode) &&
    typeof s.needsRepair === 'boolean' && typeof s.dirty === 'boolean' &&
    count(s.delay) && s.delay <= 300 && count(s.helperCalls) && Array.isArray(s.operations), 'startup fields');
  const ready = s.state === 'confirmed';
  const repair = ready && !s.dirty && s.needsRepair && s.mode !== 'off';
  require(s.repairEnabled === repair, 'repair availability');
  const write = ready && s.dirty && s.action === 'save';
  const operation = write ? modes.get(s.mode) : repair && s.action === 'repair' ?
    (s.mode === 'plain' ? 'Plain' : 'Repair') : null;
  require(same(s.operations, operation ? [operation] : []) && s.helperCalls <= Number(!!operation), 'startup dispatch');
  if (!operation) {
    require(s.writes === 0 && text(s.preferenceBefore) && s.preferenceBefore === s.preferenceAfter, 'unexpected startup write');
    if (s.dirty) require(s.draftAfter?.mode === s.mode && s.draftAfter.delay === s.delay, 'lost draft');
  } else {
    require(['Applied','Unchanged','Cancelled','Failed','Uncertain'].includes(s.outcome), 'missing startup outcome');
    if (['Applied','Unchanged'].includes(s.outcome)) {
      require(s.confirmed === s.mode && s.preferenceAfter === s.mode &&
        (s.mode !== 'admin' || s.confirmedDelay === s.delay), 'readback disagrees with preference');
    } else {
      require(text(s.preferenceBefore) && s.preferenceAfter === s.preferenceBefore, 'saved failed change');
      if (s.outcome === 'Uncertain') require(s.retryEnabled === false && s.restored === false, 'unconfirmed rollback');
    }
  }
}

function isNewer(remote, local, order) {
  require(text(local) && text(remote), 'missing version');
  if (order !== undefined) {
    require(list(order) && order.every(text) && new Set(order).size === order.length &&
      order.includes(remote) && order.includes(local), 'invalid version order');
    return order.indexOf(remote) > order.indexOf(local);
  }
  const parts = version => {
    require(/^v?\d+(?:\.\d+)*(?:\+[A-Za-z0-9.-]+)?$/.test(version), 'supply versionOrder for custom versions');
    return version.replace(/^v/, '').split('+')[0].split('.').map(BigInt);
  };
  const a = parts(remote), b = parts(local);
  for (let i = 0; i < Math.max(a.length,b.length); i++) {
    const difference = (a[i] ?? 0n) - (b[i] ?? 0n);
    if (difference) return difference > 0n;
  }
  return false;
}

function update(s, archiveOnly = false) {
  require(['x86','x64','arm64'].includes(s.arch), 'architecture');
  const newer = isNewer(s.remote, s.local, s.versionOrder ?? s.plan?.versionOrder);
  if (archiveOnly) require(text(s.asset), 'missing archive');
  else require(typeof s.prompt === 'boolean' && (!s.prompt || newer), 'prompt for non-newer version');
  if (s.asset !== undefined) {
    const plan = s.plan;
    require(newer, 'wrong update asset');
    require(/^[\p{L}\p{N}_][\p{L}\p{N} ._+-]*\.[zZ][iI][pP]$/u.test(basename(s.asset)), 'wrong update asset');
    if (plan) {
      const matches = plan.packages?.filter(p => p.arch === s.arch && (p.variant ?? '') === (s.variant ?? ''));
      require(plan.version === s.remote && text(plan.tag) && plan.tag === s.tag &&
        matches?.length === 1 && basename(s.asset) === matches[0].name &&
        plan.packages.filter(p => p.name.toLowerCase() === matches[0].name.toLowerCase()).length === 1, 'wrong update asset');
    } else {
      const version = s.remote.replace(/^v(?=\d)/, '');
      const tags = s.tag != null ? [s.tag] : /^\d/.test(s.remote) ? [version, 'v' + version] : [s.remote];
      const suffix = s.variant ? '-' + s.variant : '';
      require(text(s.app) && (!s.variant || /^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(s.variant)) &&
        tags.some(tag => text(tag) && tag.replace(/^v(?=\d)/, '') === version &&
          basename(s.asset) === s.app + '-' + tag + '-win-' + s.arch + suffix + '.zip'), 'wrong update asset');
    }
    require(hash(s.sha256) && digest(s.asset) === s.sha256.toLowerCase(), 'archive SHA256 mismatch');
  }
}

function cache(s) {
  require(list(s.events) && s.events.every(event => text(event) && !/\s/.test(event)), 'cache events');
  const paths = s.events.join(' ');
  require([
    'download verified extracted executable marker commit',
    'marker verified executable hit',
    'download rejected cleanup',
    'download verified extractionFailed cleanup',
    'download verified extracted executable marker commitFailed restored cleanup'
  ].includes(paths), 'cache sequence');
  if (!s.events.includes('hit')) {
    const dirs = [s.stage, s.destination];
    require(dirs.every(p => text(p) && /^[a-z]:[\\/]/i.test(p)), 'expected absolute drive paths');
    const [stage, destination] = dirs.map(p => win32.resolve(p));
    // Siblings on one drive require a parent step in either direction.
    require(win32.relative(stage, destination).startsWith('..\\') &&
      win32.relative(destination, stage).startsWith('..\\'), 'distinct same-volume staging');
  }
}

function uninstall(s) {
  require(['cancel','removed','cleanupFailed'].includes(s.result) && list(s.userFiles) && list(s.managed), 'uninstall fields');
  for (const file of s.userFiles)
    require(hash(file.before) && file.before === file.after, 'user file changed');
  require(s.managed.every(row => text(row.path) && row.present === (s.result !== 'removed')), 'managed file state');
  require(Array.isArray(s.foreignBefore) && same(s.foreignBefore, s.foreignAfter), 'other installation changed');
  if (s.result === 'cancel') require(s.cleanupCalls === 0, 'cleanup before confirmation');
  if (s.result === 'removed') require(s.registration === false, 'uninstall registration remains');
}

// Compare observed state across a machine-wide upgrade and subsequent removal.
function machine(s) {
  const {programFiles, executable, before, upgraded, removed} = s;
  const absolute = p => text(p) && /^[A-Za-z]:\\/.test(p) && win32.normalize(p) === p;
  require(absolute(programFiles) && absolute(executable) && /\.exe$/i.test(executable), 'absolute machine paths');
  const relative = win32.relative(programFiles, executable);
  require(!win32.isAbsolute(relative) && !relative.startsWith('..\\') && relative.includes('\\'),
    'expected a private directory under Program Files');
  const key = /^HKEY_LOCAL_MACHINE\\SOFTWARE\\(?:WOW6432Node\\)?Microsoft\\Windows\\CurrentVersion\\Uninstall\\[^\\]+$/i;
  for (const state of [before,upgraded]) {
    require(state?.keys?.length === 1 && Array.isArray(state.keys) && key.test(state.keys[0]),
      'expected one HKLM uninstall registration');
    require(text(state.version) && state.version === state.running && hash(state.payload) &&
      state.payload === state.expectedPayload, 'installed version or payload mismatch');
    require(state.uninstaller === true && text(state.commonShortcut) &&
      state.commonShortcut.toLowerCase() === executable.toLowerCase(), 'machine shortcut or uninstaller');
  }
  require(before.keys[0].toLowerCase() === upgraded.keys[0].toLowerCase() &&
    isNewer(upgraded.version,before.version,s.versionOrder), 'machine identity or upgrade order');
  require(Array.isArray(removed?.keys) && !removed.keys.length && removed.commonShortcut === null &&
    removed.uninstaller === false && removed.remainingManaged === 0, 'machine uninstall incomplete');
  require(hash(before.userData) && before.userData === upgraded.userData && before.userData === removed.userData,
    'user data changed during machine maintenance');
}

function crossAccount(s) {
  machine(s);
  const sid = value => text(value) && /^S-1-5-21-(?:[1-9]\d*-){3}[1-9]\d*$/.test(value);
  require(sid(s.installerSid) && sid(s.userSid) && s.installerSid !== s.userSid, 'distinct account SIDs');
  for (const state of [s.before,s.upgraded,s.removed]) {
    const other = state.other;
    require(other?.sid === s.userSid && other.admin === false && other.hkcuEntries === 0,
      'other account identity or registration');
    require(hash(other.userData) && other.userData === s.before.other.userData &&
      other.userData.toLowerCase() !== state.userData.toLowerCase(), 'distinct stable user data');
    if (state !== s.removed) {
      require(other.processSid === s.userSid && other.running === state.version,
        'other account process or version');
    }
  }
}

function winget(s) {
  require(/^https:\/\//i.test(s.url) && URL.canParse(s.url) && s.url === s.assetUrl &&
    hash(s.sha256) && digest(s.file) === s.sha256.toLowerCase(), 'winget URL or SHA256 mismatch');
  require(['user','machine'].includes(s.scope) && s.scope === s.installedScope && s.exitCode === 0, 'installer scope or exit code');
  require(Array.isArray(s.args) && ['/verysilent','/suppressmsgboxes','/norestart','/sp-'].every(arg =>
    s.args.some(a => a.toLowerCase() === arg)), 'silent installer flags');
}

const checks = new Map(Object.entries({startup,update,archive: s => update(s,true),cache,uninstall,machine,crossAccount,winget}));
try {
  const [mode, file, ...args] = process.argv.slice(2);
  if (mode === 'installer' && args.length <= 1) installer(file, args[0]);
  else if (mode === 'packages' && !args.length) packages(file);
  else if (mode === 'runtime' && args.length === 2) runtime(file, ...args, new Date().toISOString().slice(0,10));
  else if (mode === 'trace' && !args.length) {
    const rows = json(file);
    require(list(rows), 'empty trace');
    for (const [index,row] of rows.entries()) {
      try {
        require(checks.has(row?.kind), 'unknown kind');
        checks.get(row.kind)(row);
      } catch (error) { throw Error('[' + index + '] ' + row?.kind + ': ' + error.message); }
    }
  } else throw Error('Usage: check-deployment.mjs installer file.iss [policy.json] | packages report.json | runtime releases.json sdk patch | trace observations.json');
  console.log(mode + ' OK: ' + file);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
