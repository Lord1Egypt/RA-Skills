import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { createTestHarness } from '@chrischall/mcp-utils/test';
import { authToolsFor, registerGmailTools, registerUploadTools } from '../../gogcli-mcp/src/lib.js';
import { registerExtraGmailTools } from '../src/tools/gmail-extra.js';

const read = (file: string) => readFileSync(new URL(`../${file}`, import.meta.url), 'utf8');

describe('manifest.json and docs', () => {
  it('lists exactly the tools src/index.ts registers', async () => {
    // The same registrar list src/index.ts hands to runMcp.
    const harness = await createTestHarness((server) => {
      for (const register of [authToolsFor('gmail'), registerGmailTools, registerExtraGmailTools, registerUploadTools]) {
        register(server as never);
      }
    });
    const names = (await harness.listTools()).map((t) => t.name);
    await harness.close();
    const manifest = JSON.parse(read('manifest.json')) as { tools: Array<{ name: string }> };
    expect(manifest.tools.map((t) => t.name).sort()).toEqual(names.sort());
  });

  it('README states the live extra-tool count', async () => {
    const harness = await createTestHarness(registerExtraGmailTools);
    const count = (await harness.listTools()).length;
    await harness.close();
    expect(read('README.md')).toContain(`## Extra Gmail Tools (${count})`);
    expect(read('SKILL.md')).toContain(`${count} extra dedicated Gmail tools`);
  });
});
