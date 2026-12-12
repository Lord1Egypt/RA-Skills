import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { registerGmailSettingsTools } from '../../src/tools/gmail-settings.js';
import { registerExtraGmailTools } from '../../src/tools/gmail-extra.js';
import * as lib from '../../../gogcli-mcp/src/lib.js';
import { createTestHarness } from '@chrischall/mcp-utils/test';
import { rawTextResult, errorResult } from '@chrischall/mcp-utils';
import type { ElicitRequest, ElicitResult } from '@modelcontextprotocol/server';
import { pos } from '../../../gogcli-mcp/src/argv.js';
import { resetConfirmTokenState } from '../../../gogcli-mcp/src/send-confirm-token.js';

vi.mock('../../../gogcli-mcp/src/lib.js', async (importOriginal) => {
  const actual = await importOriginal<typeof lib>();
  return { ...actual, runOrDiagnose: vi.fn() };
});

// ============================================================================
// gog gmail settings forwarding|autoforward|delegates|filters export|watch and
// gog gmail track. Forwarding addresses, auto-forwarding, delegates and a
// Pub/Sub watch each route the user's FUTURE mail (or the mailbox itself) to a
// party the caller names, so they are elicitation-only: a client that cannot
// show the prompt is refused, never handed a confirmToken.
// ============================================================================

const ORIGINAL_ENV = { ...process.env };
beforeEach(() => {
  vi.clearAllMocks();
  process.env = { ...ORIGINAL_ENV };
  // Even ask-user, which hands other gates a token, must not here.
  process.env.MCP_CONFIRM_MODE = 'ask-user';
  delete process.env.MCP_CONFIRM_ELICITATION;
  process.env.GOG_ACCOUNT = 'me@example.com';
  process.env.GOG_FILE_ROOTS = '/srv/gog-files';
  resetConfirmTokenState();
  vi.mocked(lib.runOrDiagnose).mockResolvedValue(rawTextResult('{"ok":true}'));
});
afterEach(() => { process.env = ORIGINAL_ENV; });

type Text = { content: Array<{ type: string; text?: string }>; isError?: boolean };
const text = (r: Text) => r.content[0]!.text as string;
const json = (r: Text) => JSON.parse(text(r));

async function prompted(answer: ElicitResult = { action: 'accept', content: { confirmed: true } }) {
  const seen: ElicitRequest[] = [];
  const harness = await createTestHarness(registerGmailSettingsTools, { elicitation: async (r) => { seen.push(r); return answer; } });
  const details = () => JSON.parse(seen[0]!.params.message.split('\n').slice(1).join('\n')).details;
  return { harness, seen, details };
}
const unprompted = () => createTestHarness(registerGmailSettingsTools);
const calls = () => vi.mocked(lib.runOrDiagnose).mock.calls.map(([args, opts]) => ({ args, opts }));

describe('registration', () => {
  it('registerExtraGmailTools includes every settings tool', async () => {
    const all = (await (await createTestHarness(registerExtraGmailTools)).listTools()).map((t) => t.name);
    const settings = (await (await unprompted()).listTools()).map((t) => t.name);
    expect(settings).toHaveLength(18);
    for (const name of settings) expect(all).toContain(name);
  });
});

describe('reads', () => {
  it.each([
    ['gog_gmail_forwarding_list', {}, ['gmail', 'settings', 'forwarding', 'list']],
    ['gog_gmail_forwarding_get', { email: 'f@x.com' }, ['gmail', 'settings', 'forwarding', 'get', pos('f@x.com')]],
    ['gog_gmail_autoforward_get', {}, ['gmail', 'settings', 'autoforward', 'get']],
    ['gog_gmail_delegates_list', {}, ['gmail', 'settings', 'delegates', 'list']],
    ['gog_gmail_delegates_get', { email: 'd@x.com' }, ['gmail', 'settings', 'delegates', 'get', pos('d@x.com')]],
    ['gog_gmail_watch_status', {}, ['gmail', 'settings', 'watch', 'status']],
    ['gog_gmail_track_status', {}, ['gmail', 'track', 'status']],
    ['gog_gmail_track_opens', {}, ['gmail', 'track', 'opens']],
    ['gog_gmail_track_opens', { trackingId: 't1', since: '24h', to: 'r@x.com' }, ['gmail', 'track', 'opens', pos('t1'), '--since=24h', '--to=r@x.com']],
  ])('%s %j', async (tool, args, argv) => {
    const harness = await unprompted();
    await harness.callTool(tool, { ...args, account: 'a@x.com' });
    expect(calls()).toEqual([{ args: argv, opts: { account: 'a@x.com' } }]);
  });

  it('gog_gmail_watch_status never asks gog for secrets', async () => {
    const harness = await unprompted();
    await harness.callTool('gog_gmail_watch_status', { showSecrets: true });
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'watch', 'status']);
  });
});

describe('gog_gmail_filters_export', () => {
  it('defaults to XML on stdout (returned as text)', async () => {
    vi.mocked(lib.runOrDiagnose).mockResolvedValue(rawTextResult('<feed/>'));
    const r = await (await unprompted()).callTool('gog_gmail_filters_export', {});
    expect(text(r)).toBe('<feed/>');
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'filters', 'export', '--format=xml']);
  });

  it('passes json and a confined out path', async () => {
    await (await unprompted()).callTool('gog_gmail_filters_export', { format: 'json', out: '/srv/gog-files/f.json' });
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'filters', 'export', '--format=json', '--out=/srv/gog-files/f.json']);
  });

  it.each(['/etc/passwd', '-'])('refuses out %s outside the file roots', async (out) => {
    const r = await (await unprompted()).callTool('gog_gmail_filters_export', { out });
    expect(r.isError).toBe(true);
    expect(text(r)).toMatch(/outside the directories/);
    expect(lib.runOrDiagnose).not.toHaveBeenCalled();
  });
});

describe('gog_gmail_forwarding_create', () => {
  it('asks first, previewing the verification mail, and adds the address once confirmed', async () => {
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    const { harness, seen, details } = await prompted();
    await harness.callTool('gog_gmail_forwarding_create', { email: 'fwd@other.example' });
    expect(seen).toHaveLength(1);
    expect(details()).toMatchObject({ account: 'me@example.com', forwardingAddress: 'fwd@other.example' });
    expect(details().note).toMatch(/verification/);
    expect(details().note).toMatch(/gog_gmail_autoforward_update/);
    expect(calls()).toEqual([{ args: ['gmail', 'settings', 'forwarding', 'create', pos('fwd@other.example')], opts: { account: undefined } }]);
    const event = JSON.parse((writeSpy.mock.calls.at(-1)?.[0] as string).trim());
    expect(event).toMatchObject({ event: 'gmail_dispatch', tool: 'gog_gmail_forwarding_create', externalDomains: ['other.example'] });
    writeSpy.mockRestore();
  });

  it('creates nothing on decline', async () => {
    const { harness } = await prompted({ action: 'decline' });
    const r = await harness.callTool('gog_gmail_forwarding_create', { email: 'fwd@other.example' });
    expect(json(r).action).toBe('gmail.forwarding-create');
    expect(lib.runOrDiagnose).not.toHaveBeenCalled();
  });

  it('is refused (no token) on a client that cannot be prompted', async () => {
    const r = json(await (await unprompted()).callTool('gog_gmail_forwarding_create', { email: 'fwd@other.example' }));
    expect(r).toMatchObject({ reason: 'confirmation-unsupported', action: 'gmail.forwarding-create' });
    expect(r.confirmToken).toBeUndefined();
    expect(r.note).toMatch(/Gmail settings/);
    expect(lib.runOrDiagnose).not.toHaveBeenCalled();
  });

  it('does not log a failed create', async () => {
    vi.mocked(lib.runOrDiagnose).mockResolvedValue(errorResult('boom'));
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    const { harness } = await prompted();
    await harness.callTool('gog_gmail_forwarding_create', { email: 'fwd@other.example' });
    expect(writeSpy).not.toHaveBeenCalled();
    writeSpy.mockRestore();
  });
});

describe('gog_gmail_forwarding_delete / gog_gmail_delegates_remove', () => {
  it.each([
    ['gog_gmail_forwarding_delete', ['gmail', 'settings', 'forwarding', 'delete', pos('f@x.com'), '--force']],
    ['gog_gmail_delegates_remove', ['gmail', 'settings', 'delegates', 'remove', pos('f@x.com'), '--force']],
  ])('%s asks nothing and passes --force last (gog-gated)', async (tool, argv) => {
    const { harness, seen } = await prompted();
    await harness.callTool(tool, { email: 'f@x.com' });
    expect(seen).toHaveLength(0);
    expect(calls()).toEqual([{ args: argv, opts: { account: undefined } }]);
  });
});

describe('gog_gmail_delegates_add', () => {
  it('asks first, then adds with --force last', async () => {
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_delegates_add', { email: 'aide@other.example', account: 'a@x.com' });
    expect(details()).toMatchObject({ account: 'a@x.com', delegate: 'aide@other.example' });
    expect(details().grants).toMatch(/read, send and delete/);
    expect(calls()).toEqual([{ args: ['gmail', 'settings', 'delegates', 'add', pos('aide@other.example'), '--force'], opts: { account: 'a@x.com' } }]);
    expect(JSON.parse((writeSpy.mock.calls.at(-1)?.[0] as string).trim()).tool).toBe('gog_gmail_delegates_add');
    writeSpy.mockRestore();
  });

  it('is refused (no token) on a client that cannot be prompted', async () => {
    const r = json(await (await unprompted()).callTool('gog_gmail_delegates_add', { email: 'aide@other.example' }));
    expect(r).toMatchObject({ reason: 'confirmation-unsupported', action: 'gmail.delegates-add' });
    expect(r.confirmToken).toBeUndefined();
    expect(lib.runOrDiagnose).not.toHaveBeenCalled();
  });

  it('does not log a failed add', async () => {
    vi.mocked(lib.runOrDiagnose).mockResolvedValue(errorResult('boom'));
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    await (await prompted()).harness.callTool('gog_gmail_delegates_add', { email: 'aide@other.example' });
    expect(writeSpy).not.toHaveBeenCalled();
    writeSpy.mockRestore();
  });
});

describe('gog_gmail_autoforward_update', () => {
  const CURRENT = (o: object) => rawTextResult(JSON.stringify({ autoForwarding: o }));
  function stub(current: object | 'fail') {
    vi.mocked(lib.runOrDiagnose).mockImplementation(async (args) => {
      if (args[3] === 'get') return current === 'fail' ? errorResult('read failed') : CURRENT(current);
      return rawTextResult('{"ok":true}');
    });
  }
  const writes = () => calls().filter((c) => c.args[3] === 'update');

  it('disabling asks nothing and reads nothing', async () => {
    const { harness, seen } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { enabled: false });
    expect(seen).toHaveLength(0);
    expect(calls()).toEqual([{ args: ['gmail', 'settings', 'autoforward', 'update', '--disable'], opts: { account: undefined } }]);
  });

  it('changing only the disposition asks nothing', async () => {
    const { harness, seen } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { disposition: 'archive' });
    expect(seen).toHaveLength(0);
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'autoforward', 'update', '--disposition=archive']);
  });

  it('enabling reads the current setting and previews the destination it will use', async () => {
    stub({ enabled: false, emailAddress: 'old@other.example', disposition: 'leaveInInbox' });
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { enabled: true });
    expect(details()).toMatchObject({ account: 'me@example.com', forwardTo: 'old@other.example', disposition: 'leaveInInbox', currentlyEnabled: false });
    expect(writes()[0]!.args).toEqual(['gmail', 'settings', 'autoforward', 'update', '--enable']);
    expect(JSON.parse((writeSpy.mock.calls.at(-1)?.[0] as string).trim())).toMatchObject({ tool: 'gog_gmail_autoforward_update', externalDomains: ['other.example'] });
    writeSpy.mockRestore();
  });

  it('a new destination is gated even without enabled (it redirects mail already forwarding)', async () => {
    stub({ enabled: true, emailAddress: 'old@other.example' });
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { email: 'new@third.example', disposition: 'trash', account: 'a@x.com' });
    expect(details()).toMatchObject({ account: 'a@x.com', forwardTo: 'new@third.example', previousForwardTo: 'old@other.example', disposition: 'trash', currentlyEnabled: true });
    expect(writes()[0]!).toEqual({ args: ['gmail', 'settings', 'autoforward', 'update', '--email=new@third.example', '--disposition=trash'], opts: { account: 'a@x.com' } });
  });

  it('enabled:false with an email asks nothing (nothing is forwarded)', async () => {
    const { harness, seen } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { enabled: false, email: 'x@y.example' });
    expect(seen).toHaveLength(0);
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'autoforward', 'update', '--disable', '--email=x@y.example']);
  });

  it('returns a failed read without asking or writing', async () => {
    stub('fail');
    const { harness, seen } = await prompted();
    const r = await harness.callTool('gog_gmail_autoforward_update', { enabled: true });
    expect(r.isError).toBe(true);
    expect(seen).toHaveLength(0);
    expect(writes()).toHaveLength(0);
  });

  it('tolerates an unreadable current setting (non-JSON)', async () => {
    vi.mocked(lib.runOrDiagnose).mockImplementation(async (args) => rawTextResult(args[3] === 'get' ? 'enabled\tfalse' : '{}'));
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { enabled: true });
    expect(details()).toMatchObject({ forwardTo: '(unknown)', currentlyEnabled: false });
    expect(writes()).toHaveLength(1);
  });

  it('tolerates a JSON read with no autoForwarding object', async () => {
    vi.mocked(lib.runOrDiagnose).mockResolvedValue(rawTextResult('{}'));
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_autoforward_update', { email: 'n@x.example' });
    expect(details()).toMatchObject({ forwardTo: 'n@x.example', disposition: 'unchanged', currentlyEnabled: false, willBeEnabled: false });
    expect(details().previousForwardTo).toBeUndefined();
  });

  it('does not log a failed enable', async () => {
    vi.mocked(lib.runOrDiagnose).mockImplementation(async (args) => (args[3] === 'get' ? CURRENT({ emailAddress: 'o@x.example' }) : errorResult('boom')));
    const writeSpy = vi.spyOn(process.stderr, 'write').mockImplementation(() => true);
    await (await prompted()).harness.callTool('gog_gmail_autoforward_update', { enabled: true });
    expect(writeSpy).not.toHaveBeenCalled();
    writeSpy.mockRestore();
  });

  it('is refused (no token) on a client that cannot be prompted', async () => {
    stub({ enabled: false, emailAddress: 'old@other.example' });
    const r = json(await (await unprompted()).callTool('gog_gmail_autoforward_update', { enabled: true }));
    expect(r).toMatchObject({ reason: 'confirmation-unsupported', action: 'gmail.autoforward-enable' });
    expect(r.confirmToken).toBeUndefined();
    expect(writes()).toHaveLength(0);
  });
});

describe('gog_gmail_watch_start', () => {
  it('asks first, previewing topic, labels and hook, never the hook token', async () => {
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_watch_start', {
      topic: 'projects/p/topics/t', labels: ['INBOX', 'Work'], ttl: '72h',
      hookUrl: 'https://hook.example/x', hookToken: 'sekret', includeBody: true, maxBytes: 500,
    });
    expect(details()).toMatchObject({
      account: 'me@example.com', topic: 'projects/p/topics/t', labels: ['INBOX', 'Work'], ttl: '72h',
      hookUrl: 'https://hook.example/x', hookToken: 'set', includeBody: true, maxBytes: 500,
    });
    expect(JSON.stringify(details())).not.toContain('sekret');
    expect(calls()[0]!.args).toEqual([
      'gmail', 'settings', 'watch', 'start', '--topic=projects/p/topics/t', '--label=INBOX', '--label=Work', '--ttl=72h',
      '--hook-url=https://hook.example/x', '--hook-token=sekret', '--include-body', '--max-bytes=500',
    ]);
  });

  it('minimal call: all labels, no hook', async () => {
    const { harness, details } = await prompted();
    await harness.callTool('gog_gmail_watch_start', { topic: 'projects/p/topics/t' });
    expect(details()).toMatchObject({ labels: 'all', hookUrl: 'none', hookToken: 'not set', includeBody: false });
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'watch', 'start', '--topic=projects/p/topics/t']);
  });

  it('is refused (no token) on a client that cannot be prompted', async () => {
    const r = json(await (await unprompted()).callTool('gog_gmail_watch_start', { topic: 'projects/p/topics/t' }));
    expect(r).toMatchObject({ reason: 'confirmation-unsupported', action: 'gmail.watch-start' });
    expect(r.confirmToken).toBeUndefined();
    expect(lib.runOrDiagnose).not.toHaveBeenCalled();
  });
});

describe('gog_gmail_watch_renew / gog_gmail_watch_stop', () => {
  it('renew passes ttl and asks nothing', async () => {
    const { harness, seen } = await prompted();
    await harness.callTool('gog_gmail_watch_renew', {});
    await harness.callTool('gog_gmail_watch_renew', { ttl: '3600' });
    expect(seen).toHaveLength(0);
    expect(calls().map((c) => c.args)).toEqual([
      ['gmail', 'settings', 'watch', 'renew'],
      ['gmail', 'settings', 'watch', 'renew', '--ttl=3600'],
    ]);
  });

  it('stop passes --force last (gog-gated)', async () => {
    await (await unprompted()).callTool('gog_gmail_watch_stop', {});
    expect(calls()[0]!.args).toEqual(['gmail', 'settings', 'watch', 'stop', '--force']);
  });
});

describe('gog_gmail_track_setup', () => {
  it('configures an existing Worker and never deploys', async () => {
    await (await unprompted()).callTool('gog_gmail_track_setup', {
      workerUrl: 'https://t.example.workers.dev', workerName: 'w', dbName: 'd', trackingKey: 'k', adminKey: 'a',
    });
    expect(calls()[0]!.args).toEqual([
      'gmail', 'track', 'setup', '--worker-url=https://t.example.workers.dev', '--worker-name=w', '--db-name=d', '--tracking-key=k', '--admin-key=a',
    ]);
  });

  it('only workerUrl is required', async () => {
    await (await unprompted()).callTool('gog_gmail_track_setup', { workerUrl: 'https://t.example.workers.dev' });
    expect(calls()[0]!.args).toEqual(['gmail', 'track', 'setup', '--worker-url=https://t.example.workers.dev']);
    expect(calls()[0]!.args.join(' ')).not.toMatch(/--deploy|--worker-dir/);
  });
});
