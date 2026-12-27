#!/usr/bin/env node
import { lstatSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';
import { createPublishHelpers, expireDays, validateConfig } from './upload.js';

const skillDir = dirname(fileURLToPath(import.meta.url));
const usage = 'Usage: node check-project.mjs [--config FILE] [--viewer DIR] [DOCUMENT ...]';
const viewer = createPublishHelpers(skillDir, { log() {} });

function checkConfig(file) {
  const directory = lstatSync(dirname(resolve(file)));
  const stat = lstatSync(file);
  if (!directory.isDirectory() || !stat.isFile())
    throw new Error('use a regular config file in a real directory');
  if (process.platform !== 'win32' &&
      ((directory.mode & 0o777) !== 0o700 || (stat.mode & 0o777) !== 0o600 ||
        directory.uid !== process.getuid() || stat.uid !== process.getuid()))
    throw new Error('config requires an owner-only directory (0700) and file (0600)');
  let data;
  try {
    data = JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    throw new Error('cannot read config as JSON');
  }
  const { config } = validateConfig(data);
  return { check: 'config', file, expireDays: expireDays(config) };
}

function checkViewer(directory) {
  const index = readFileSync(join(directory, 'index.html'));
  const deploy = viewer.createViewerDeployment();
  const source = viewer.listServerFiles();
  const sourceIndex = source.find(file => file.key === 'index.html');
  let files, layout;
  if (index.equals(deploy.index)) {
    files = deploy.files;
    layout = 'deployed';
  } else if (index.equals(readFileSync(sourceIndex.full))) {
    files = source.filter(file => file !== sourceIndex)
      .map(file => ({ key: file.key, payload: readFileSync(file.full) }));
    layout = 'source';
  } else {
    throw new Error('index.html differs from the installed viewer');
  }
  for (const { key, payload } of files) {
    if (!readFileSync(join(directory, key)).equals(payload))
      throw new Error(`${key} differs from the installed viewer`);
  }
  return { check: 'viewer', directory, layout, files: files.length + 1 };
}

function checkDocument(file) {
  const body = viewer.checkedMarkdown(readFileSync(file), file);
  return { check: 'document', file, bytes: body.length };
}

try {
  const { values, positionals } = parseArgs({ allowPositionals: true, options: {
    help: { type: 'boolean' }, config: { type: 'string' }, viewer: { type: 'string' },
  } });
  if (values.help) {
    console.log(usage);
  } else {
    const checks = positionals.map(file => [file, checkDocument]);
    if (values.config !== undefined) checks.push([values.config, checkConfig]);
    if (values.viewer !== undefined) checks.push([values.viewer, checkViewer]);
    if (!checks.length) throw new Error(usage);
    for (const [target, check] of checks) {
      try {
        console.log(JSON.stringify(check(target)));
      } catch (error) {
        console.error(`${target}: ${error.message}`);
        process.exitCode = 1;
      }
    }
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
