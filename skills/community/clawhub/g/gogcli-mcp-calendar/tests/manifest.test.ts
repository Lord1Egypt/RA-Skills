import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { createTestHarness } from '@chrischall/mcp-utils/test';
import { authToolsFor, registerCalendarTools } from '../../gogcli-mcp/src/lib.js';
import { registerExtraCalendarTools } from '../src/tools/calendar-extra.js';

describe('manifest.json', () => {
  it('lists exactly the tools src/index.ts registers', async () => {
    // The same registrar list src/index.ts hands to runMcp.
    const harness = await createTestHarness((server) => {
      authToolsFor('calendar')(server as never);
      registerCalendarTools(server as never);
      registerExtraCalendarTools(server as never);
    });
    const names = (await harness.listTools()).map((t) => t.name);
    await harness.close();
    const manifest = JSON.parse(readFileSync(new URL('../manifest.json', import.meta.url), 'utf8')) as { tools: Array<{ name: string }> };
    expect(manifest.tools.map((t) => t.name).sort()).toEqual(names.sort());
  });
});
