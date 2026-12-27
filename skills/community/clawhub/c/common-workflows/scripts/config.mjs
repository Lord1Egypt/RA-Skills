#!/usr/bin/env node
/**
 * Prints the settings that apply to a repository.
 *
 *   node config.mjs [folder]     the folder defaults to the current one
 *
 * Settings are read from three places, each overriding the one before it:
 *   1. assets/defaults.json in this skill
 *   2. the user's file: %APPDATA%\common-workflows\config.json on Windows,
 *      $XDG_CONFIG_HOME/common-workflows/config.json elsewhere
 *      (~/.config when XDG_CONFIG_HOME is not set)
 *   3. .common-workflows.json at the top of the repository
 *
 * Output: JSON with the settings, the files they came from, and any problems.
 * Exit code: 0 when every setting is valid, 1 when one is not. Writes nothing.
 */
import { existsSync, readFileSync, realpathSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const REPO_FILE = '.common-workflows.json';

const DEFAULTS_FILE = fileURLToPath(new URL('../assets/defaults.json', import.meta.url));

const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const isText = (value) => typeof value === 'string' && value.trim() !== '';
const oneOf = (...names) => ({ expected: `one of: ${names.join(', ')}`, test: (value) => names.includes(value) });
const boolean = { expected: 'true or false', test: (value) => typeof value === 'boolean' };
const text = { expected: 'text', test: isText };
const textOrNull = { expected: 'text or null', test: (value) => value === null || isText(value) };

const RULES = {
  'parts.gitignore': boolean,
  'parts.manifest': boolean,
  'parts.license': boolean,
  'parts.readme': boolean,
  'parts.todo': boolean,
  'parts.changelog': boolean,
  'parts.site': boolean,
  'parts.graphics': boolean,
  branch: text,
  host: oneOf('github', 'other'),
  templates: textOrNull,
  'license.id': text,
  'license.holder': textOrNull,
  'license.holders': {
    expected: 'an object of owner names and holders',
    test: (value) => isObject(value) && Object.values(value).every(isText),
  },
  'readme.links': oneOf('ctrl-click', 'plain', 'none'),
  'todo.currentItems': {
    expected: 'a whole number of 1 or more',
    test: (value) => Number.isInteger(value) && value >= 1,
  },
  'changelog.mode': oneOf('auto', 'released', 'dated'),
  'site.generator': text,
  'site.menu': oneOf('auto', 'side', 'top'),
  'site.url': {
    expected: 'an http or https address, or null',
    test: (value) => value === null || (isText(value) && /^https?:\/\/\S+$/.test(value)),
  },
  'version.first': text,
};
const GROUPS = new Set(Object.keys(RULES).filter((key) => key.includes('.')).map((key) => key.split('.')[0]));

export function userFile() {
  const base = process.platform === 'win32'
    ? process.env.APPDATA || join(homedir(), 'AppData', 'Roaming')
    : process.env.XDG_CONFIG_HOME || join(homedir(), '.config');
  return join(base, 'common-workflows', 'config.json');
}

function readJson(file) {
  // A byte order mark, which some Windows editors add, is not valid JSON.
  return JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
}

/** Copies the valid settings of `values` into `settings`; the rest are problems. */
function apply(settings, values, file, problems) {
  if (!isObject(values)) {
    problems.push(`${file}: the file must hold one JSON object`);
    return;
  }
  const set = (key, value) => {
    const rule = RULES[key];
    if (!rule) {
      problems.push(`${file}: unknown setting "${key}"`);
    } else if (!rule.test(value)) {
      problems.push(`${file}: "${key}" must be ${rule.expected}`);
    } else {
      const [group, name] = key.split('.');
      if (key === 'license.holders') Object.assign(settings.license.holders, value);
      else if (name) settings[group][name] = value;
      else settings[group] = value;
    }
  };
  for (const [key, value] of Object.entries(values)) {
    if (key === '$schema') continue;
    if (!GROUPS.has(key)) {
      set(key, value);
    } else if (isObject(value)) {
      for (const [name, inner] of Object.entries(value)) set(`${key}.${name}`, inner);
    } else {
      problems.push(`${file}: "${key}" must be an object`);
    }
  }
}

export function loadConfig(folder = process.cwd()) {
  const settings = readJson(DEFAULTS_FILE);
  const files = [];
  const problems = [];
  for (const file of [userFile(), join(resolve(folder), REPO_FILE)]) {
    if (!existsSync(file)) continue;
    files.push(file);
    try {
      const values = readJson(file);
      apply(settings, values, file, problems);
      // A relative templates folder is relative to the file that names it.
      if (isObject(values) && isText(values.templates)) {
        settings.templates = resolve(dirname(file), values.templates);
        if (!existsSync(settings.templates)) {
          problems.push(`${file}: the templates folder ${settings.templates} does not exist`);
        }
      }
    } catch (error) {
      problems.push(`${file}: ${error.message}`);
    }
  }
  return { settings, files, problems };
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  const folder = process.argv[2] ?? '.';
  if (folder.startsWith('-')) {
    console.log('Usage: node config.mjs [folder]');
    process.exitCode = folder === '-h' || folder === '--help' ? 0 : 1;
  } else {
    const result = loadConfig(folder);
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.problems.length ? 1 : 0;
  }
}
