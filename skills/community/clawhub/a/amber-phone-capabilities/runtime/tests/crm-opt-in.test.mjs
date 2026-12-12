import test from 'node:test';
import assert from 'node:assert/strict';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
const exec = promisify(execFile);
const sourceRoot = process.env.AMBER_CRM_SOURCE_ROOT || path.resolve('..');

// Real handler and real SQLite in disposable fixtures: no operator config or DB.
for (const scenario of [
  { name: 'unset', local: '', enabled: false },
  { name: 'false', local: '', env: 'false', enabled: false },
  { name: 'noncanonical TRUE', local: '', env: 'TRUE', enabled: false },
  { name: 'local .env opt-in', local: 'AMBER_CRM_ENABLED=true\n', enabled: true },
  { name: 'process opt-in', local: 'AMBER_CRM_ENABLED=false\n', env: 'true', enabled: true },
  { name: 'process disable overrides local opt-in', local: 'AMBER_CRM_ENABLED=true\n', env: 'false', enabled: false },
]) {
  test(`direct CRM handler honors ${scenario.name} before database access`, async t => {
    const fixture = await fs.mkdtemp(path.join(os.tmpdir(), 'amber-crm-optin-'));
    t.after(() => fs.rm(fixture, { recursive: true, force: true }));
    await fs.mkdir(path.join(fixture, 'amber-skills/crm'), { recursive: true });
    await fs.mkdir(path.join(fixture, 'runtime'));
    await fs.copyFile(path.join(sourceRoot, 'amber-skills/crm/handler.js'), path.join(fixture, 'amber-skills/crm/handler.js'));
    await fs.copyFile(path.join(sourceRoot, 'runtime/secrets.cjs'), path.join(fixture, 'runtime/secrets.cjs'));
    await fs.symlink(path.resolve('node_modules'), path.join(fixture, 'runtime/node_modules'));
    await fs.writeFile(path.join(fixture, 'runtime/.env'), scenario.local);
    const database = path.join(fixture, 'data/crm.sqlite');
    const env = { PATH: process.env.PATH, AMBER_CRM_DB_PATH: database };
    if (scenario.env !== undefined) env.AMBER_CRM_ENABLED = scenario.env;
    await exec(process.execPath, ['--input-type=commonjs', '-e', `
      const assert = require('node:assert/strict');
      const fs = require('node:fs');
      const handler = require(process.argv[1]);
      const enabled = process.argv[2] === 'true';
      const phone = '+12025550142';
      const actions = [
        { action: 'upsert_contact', phone, name: 'Synthetic Contact', context_notes: 'Follow up' },
        { action: 'lookup_contact', phone },
        { action: 'log_interaction', phone, summary: 'Synthetic call', outcome: 'info_provided' },
        { action: 'get_history', phone },
        { action: 'search_contacts', query: 'Synthetic' },
        { action: 'tag_contact', phone, add: ['follow-up'] },
      ];
      (async () => {
        for (const args of actions) {
          const result = await handler(args, { direction: 'outbound', callSid: 'synthetic-call' });
          if (!enabled) {
            assert.equal(result.success, false, args.action);
            assert.equal(result.reason, 'crm_disabled', args.action);
            assert.equal(fs.existsSync(process.env.AMBER_CRM_DB_PATH), false, 'disabled must not create database');
          } else {
            assert.equal(result.success, true, JSON.stringify(result));
            if (args.action === 'lookup_contact') assert.equal(result.result.contact.name, 'Synthetic Contact');
            if (args.action === 'get_history') { assert.equal(result.result.length, 1); assert.equal(result.result[0].direction, 'outbound'); }
            if (args.action === 'search_contacts') assert.equal(result.result.length, 1);
            if (args.action === 'tag_contact') assert.deepEqual(result.result.tags, ['follow-up']);
          }
        }
        assert.equal(fs.existsSync(process.env.AMBER_CRM_DB_PATH), enabled);
      })().catch(error => { console.error(error); process.exitCode = 1; });
    `, path.join(fixture, 'amber-skills/crm/handler.js'), String(scenario.enabled)], { env });
  });
}
