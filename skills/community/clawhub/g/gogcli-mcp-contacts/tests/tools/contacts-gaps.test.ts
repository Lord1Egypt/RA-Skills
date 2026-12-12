import { describe, it, expect, vi, beforeEach } from 'vitest';
import { registerExtraContactsTools } from '../../src/tools/contacts-extra.js';
import * as lib from '../../../gogcli-mcp/src/lib.js';
import { createTestHarness, type TestHarness } from '@chrischall/mcp-utils/test';
import { rawTextResult } from '@chrischall/mcp-utils';
import { pos } from '../../../gogcli-mcp/src/argv.js';

vi.mock('../../../gogcli-mcp/src/lib.js', async (importOriginal) => {
  const actual = await importOriginal<typeof lib>();
  return { ...actual, runOrDiagnose: vi.fn() };
});

let harness: TestHarness;

beforeEach(async () => {
  vi.clearAllMocks();
  vi.mocked(lib.runOrDiagnose).mockResolvedValue(rawTextResult('{}'));
  harness = await createTestHarness(registerExtraContactsTools);
});

async function annotationsOf(name: string) {
  const { tools } = await harness.client.listTools();
  return tools.find((t) => t.name === name)?.annotations;
}

describe('gog_contacts_directory_search', () => {
  it('passes the query as a positional', async () => {
    await harness.callTool('gog_contacts_directory_search', { query: 'alice' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['contacts', 'directory', 'search', pos('alice')], { account: undefined });
  });

  it('passes pagination flags; a dash-leading query stays data', async () => {
    await harness.callTool('gog_contacts_directory_search', { query: '-x', max: 10, pageToken: 'tok', all: true, account: 'a@b.com' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['contacts', 'directory', 'search', pos('-x'), '--max=10', '--page=tok', '--all'],
      { account: 'a@b.com' },
    );
  });

  it('accepts the page alias and omits --all when false', async () => {
    await harness.callTool('gog_contacts_directory_search', { query: 'bob', page: 'p2', all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['contacts', 'directory', 'search', pos('bob'), '--page=p2'],
      { account: undefined },
    );
  });

  it('is a read', async () => {
    expect(await annotationsOf('gog_contacts_directory_search')).toEqual({ readOnlyHint: true, openWorldHint: true });
  });
});

describe('gog_contacts_raw', () => {
  it('dumps the contact verbatim (lossless)', async () => {
    await harness.callTool('gog_contacts_raw', { identifier: 'people/c1' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['contacts', 'raw', pos('people/c1')], { account: undefined, lossless: true });
  });

  it('passes --person-fields', async () => {
    await harness.callTool('gog_contacts_raw', { identifier: 'a@b.com', personFields: 'names,emailAddresses', account: 'me@x.com' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['contacts', 'raw', pos('a@b.com'), '--person-fields=names,emailAddresses'],
      { account: 'me@x.com', lossless: true },
    );
  });

  it('is a read', async () => {
    expect(await annotationsOf('gog_contacts_raw')).toEqual({ readOnlyHint: true, openWorldHint: true });
  });
});
