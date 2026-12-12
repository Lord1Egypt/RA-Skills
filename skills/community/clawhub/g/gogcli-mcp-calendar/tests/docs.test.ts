import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { createTestHarness } from '@chrischall/mcp-utils/test';
import { authToolsFor, registerCalendarTools } from '../../gogcli-mcp/src/lib.js';
import { registerExtraCalendarTools } from '../src/tools/calendar-extra.js';

// Hand-maintained docs drift (see gogcli-mcp's server.test.ts): derive the
// truth from the registrars and fail on a mismatch.
const read = (rel: string) => readFileSync(new URL(rel, import.meta.url), 'utf8');

async function liveToolNames(): Promise<string[]> {
  // The same registrar list src/index.ts hands to runMcp.
  const harness = await createTestHarness((server) => {
    authToolsFor('calendar')(server as never);
    registerCalendarTools(server as never);
    registerExtraCalendarTools(server as never);
  });
  const names = (await harness.listTools()).map((t) => t.name);
  await harness.close();
  return names;
}

describe('package docs', () => {
  it.each(['../README.md', '../SKILL.md'])('%s states the real tool total and lists every non-auth tool', async (file) => {
    const names = await liveToolNames();
    const text = read(file);
    const heading = /^## Tools \((\d+)\)$/m.exec(text);
    expect(heading, `${file} has no "## Tools (N)" heading`).not.toBeNull();
    expect(Number(heading![1])).toBe(names.length);
    for (const name of names.filter((n) => !n.startsWith('gog_auth_'))) {
      expect(text, `${file} does not document ${name}`).toContain(`\`${name}\``);
    }
  });
});
