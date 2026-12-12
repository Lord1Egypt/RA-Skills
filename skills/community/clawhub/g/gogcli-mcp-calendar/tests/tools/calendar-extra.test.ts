import { describe, it, expect, vi, beforeEach } from 'vitest';
import { registerExtraCalendarTools } from '../../src/tools/calendar-extra.js';
import * as lib from '../../../gogcli-mcp/src/lib.js';
import { createTestHarness, type TestHarness } from '@chrischall/mcp-utils/test';
import { rawTextResult } from '@chrischall/mcp-utils';
import { pos } from '../../../gogcli-mcp/src/argv.js';

vi.mock('../../../gogcli-mcp/src/lib.js', async (importOriginal) => {
  const actual = await importOriginal<typeof lib>();
  return {
    ...actual,
    runOrDiagnose: vi.fn(),
  };
});

let harness: TestHarness;

beforeEach(async () => {
  vi.clearAllMocks();
  vi.mocked(lib.runOrDiagnose).mockResolvedValue(rawTextResult('{}'));
  // The gated tools (move with sendUpdates, out-of-office, delete-calendar) are
  // exercised prompt-by-prompt in calendar-extra-gates.test.ts; here the user accepts.
  harness = await createTestHarness(registerExtraCalendarTools, {
    elicitation: async () => ({ action: 'accept', content: { confirmed: true } }),
  });
});

describe('gog_meet_create', () => {
  it('calls runOrDiagnose with no flags', async () => {
    await harness.callTool('gog_meet_create', {});
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'create'], { account: undefined });
  });

  it('passes --access and --open when provided', async () => {
    await harness.callTool('gog_meet_create', { access: 'open', open: true });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'create', '--access=open', '--open'],
      { account: undefined },
    );
  });

  it('omits --open when false', async () => {
    await harness.callTool('gog_meet_create', { open: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'create'], { account: undefined });
  });

  it('passes each meeting setting as --flag / --no-flag, omitting unset ones', async () => {
    await harness.callTool('gog_meet_create', {
      recording: true, transcription: false, smartNotes: true, attendanceReport: false,
      moderation: true, restrictChat: true, restrictPresent: false, restrictReactions: true, joinAsViewer: false,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith([
      'meet', 'create',
      '--recording', '--no-transcription', '--smart-notes', '--no-attendance-report',
      '--moderation', '--restrict-chat', '--no-restrict-present', '--restrict-reactions', '--no-join-as-viewer',
    ], { account: undefined });
  });
});

describe('gog_meet_get', () => {
  it('calls runOrDiagnose with meetingCode', async () => {
    await harness.callTool('gog_meet_get', { meetingCode: 'abc-defg-hij' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'get', pos('abc-defg-hij')], { account: undefined });
  });
});

describe('gog_meet_update', () => {
  it('calls runOrDiagnose with meetingCode and --access', async () => {
    await harness.callTool('gog_meet_update', { meetingCode: 'abc-defg-hij', access: 'restricted' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'update', pos('abc-defg-hij'), '--access=restricted'],
      { account: undefined },
    );
  });

  it('omits --access when not provided', async () => {
    await harness.callTool('gog_meet_update', { meetingCode: 'abc-defg-hij' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'update', pos('abc-defg-hij')], { account: undefined });
  });

  it('sends only the settings supplied, so gog leaves the rest untouched', async () => {
    await harness.callTool('gog_meet_update', { meetingCode: 'abc-defg-hij', recording: false, restrictChat: true });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'update', pos('abc-defg-hij'), '--no-recording', '--restrict-chat'],
      { account: undefined },
    );
  });
});

describe('gog_meet_end', () => {
  it('calls runOrDiagnose with meetingCode', async () => {
    await harness.callTool('gog_meet_end', { meetingCode: 'abc-defg-hij' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'end', pos('abc-defg-hij'), '--force'], { account: undefined });
  });
});

describe('gog_meet_history', () => {
  it('calls runOrDiagnose with meetingCode', async () => {
    await harness.callTool('gog_meet_history', { meetingCode: 'abc-defg-hij' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'history', pos('abc-defg-hij')], { account: undefined });
  });

  it('passes pagination flags', async () => {
    await harness.callTool('gog_meet_history', {
      meetingCode: 'abc-defg-hij',
      max: 50,
      page: 'tok',
      all: true,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'history', pos('abc-defg-hij'), '--max=50', '--page=tok', '--all'],
      { account: undefined },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_meet_history', { meetingCode: 'abc-defg-hij', all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['meet', 'history', pos('abc-defg-hij')], { account: undefined });
  });
});

// --- gog 0.18.0 Zoom S2S OAuth (Zoom is calendar conferencing — lives here) ---

describe('gog_zoom_auth_setup', () => {
  it('passes credentials and uses default alias when omitted', async () => {
    await harness.callTool('gog_zoom_auth_setup', {
      accountId: 'acct',
      clientId: 'cid',
      clientSecret: 'csecret',
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      [
        'zoom', 'auth', 'setup',
        '--account-id=acct', '--client-id=cid', '--client-secret=csecret',
      ],
      { account: undefined },
    );
  });

  it('passes --alias and --skip-validate when provided', async () => {
    await harness.callTool('gog_zoom_auth_setup', {
      accountId: 'acct', clientId: 'cid', clientSecret: 'csecret',
      alias: 'work', skipValidate: true,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      [
        'zoom', 'auth', 'setup',
        '--alias=work',
        '--account-id=acct', '--client-id=cid', '--client-secret=csecret',
        '--skip-validate',
      ],
      { account: undefined },
    );
  });
});

describe('gog_zoom_auth_doctor', () => {
  it('validates default alias', async () => {
    await harness.callTool('gog_zoom_auth_doctor', {});
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['zoom', 'auth', 'doctor'], { account: undefined });
  });

  it('passes --alias when provided', async () => {
    await harness.callTool('gog_zoom_auth_doctor', { alias: 'work' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['zoom', 'auth', 'doctor', '--alias=work'],
      { account: undefined },
    );
  });
});

// --- gog 0.19.0 calendar reads & CRUD ---

describe('gog_calendar_calendars', () => {
  it('calls runOrDiagnose with no flags', async () => {
    await harness.callTool('gog_calendar_calendars', {});
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'calendars'], { account: undefined });
  });

  it('passes pagination flags', async () => {
    await harness.callTool('gog_calendar_calendars', { max: 50, page: 'tok', all: true });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'calendars', '--max=50', '--page=tok', '--all'],
      { account: undefined },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_calendar_calendars', { all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'calendars'], { account: undefined });
  });
});

describe('gog_calendar_search', () => {
  it('calls runOrDiagnose with just the query', async () => {
    await harness.callTool('gog_calendar_search', { query: 'standup' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'search', pos('standup')], { account: undefined });
  });

  // One case per LEGAL window, not one case passing every flag at once. gog
  // >= 0.36.0 (openclaw/gogcli#981) rejects a fixed preset alongside
  // from/to/days, and days alongside to, with exit 2 — so the all-flags array
  // this used to assert is one gog will not run, and a mocked test asserting
  // it would keep passing forever while the tool was broken in the field.
  it('passes an explicit from/to range with the non-window filters', async () => {
    await harness.callTool('gog_calendar_search', {
      query: 'standup',
      from: 'today',
      to: 'tomorrow',
      calendar: 'primary',
      max: 10,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      [
        'calendar', 'search', pos('standup'),
        '--from=today', '--to=tomorrow',
        '--calendar=primary', '--max=10',
      ],
      { account: undefined },
    );
  });

  it('anchors --days at --from when both are given', async () => {
    await harness.callTool('gog_calendar_search', { query: 'standup', from: '2026-09-25', days: 7 });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'search', pos('standup'), '--from=2026-09-25', '--days=7'],
      { account: undefined },
    );
  });

  it('passes each fixed preset on its own', async () => {
    for (const [param, flag] of [['today', '--today'], ['tomorrow', '--tomorrow'], ['week', '--week']] as const) {
      vi.mocked(lib.runOrDiagnose).mockClear();
      await harness.callTool('gog_calendar_search', { query: 'standup', [param]: true });
      expect(lib.runOrDiagnose).toHaveBeenCalledWith(
        ['calendar', 'search', pos('standup'), flag],
        { account: undefined },
      );
    }
  });

  it('passes --week-start alongside --week', async () => {
    await harness.callTool('gog_calendar_search', { query: 'standup', week: true, weekStart: 'sun' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'search', pos('standup'), '--week', '--week-start=sun'],
      { account: undefined },
    );
  });

  it('omits boolean flags when false', async () => {
    await harness.callTool('gog_calendar_search', {
      query: 'standup', today: false, tomorrow: false, week: false,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'search', pos('standup')], { account: undefined });
  });
});

describe('gog_calendar_changed', () => {
  it('calls runOrDiagnose with no flags by default', async () => {
    await harness.callTool('gog_calendar_changed', {});
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'changed'], { account: undefined });
  });

  it('passes calendarId positionally and all flags', async () => {
    await harness.callTool('gog_calendar_changed', {
      calendarId: 'primary',
      calendarIds: 'work,personal',
      since: '48h',
      max: 25,
      all: true,
      account: 'me@example.com',
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'changed', pos('primary'), '--calendars=work,personal', '--since=48h', '--max=25', '--all'],
      { account: 'me@example.com' },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_calendar_changed', { all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'changed'], { account: undefined });
  });
});

describe('gog_calendar_freebusy', () => {
  it('calls runOrDiagnose with required from/to only', async () => {
    await harness.callTool('gog_calendar_freebusy', { from: 'A', to: 'B' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'freebusy', '--from=A', '--to=B'],
      { account: undefined },
    );
  });

  it('passes calendarIds and --all when provided', async () => {
    await harness.callTool('gog_calendar_freebusy', {
      from: 'A', to: 'B', calendarIds: 'primary,team@x.com', all: true,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'freebusy', pos('primary,team@x.com'), '--from=A', '--to=B', '--all'],
      { account: undefined },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_calendar_freebusy', { from: 'A', to: 'B', all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'freebusy', '--from=A', '--to=B'],
      { account: undefined },
    );
  });
});

describe('gog_calendar_colors', () => {
  it('calls runOrDiagnose with the colors subcommand', async () => {
    await harness.callTool('gog_calendar_colors', {});
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'colors'], { account: undefined });
  });
});

describe('gog_calendar_acl', () => {
  it('calls runOrDiagnose with calendarId only', async () => {
    await harness.callTool('gog_calendar_acl', { calendarId: 'primary' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'acl', pos('primary')], { account: undefined });
  });

  it('passes pagination flags', async () => {
    await harness.callTool('gog_calendar_acl', { calendarId: 'primary', max: 25, page: 'tok', all: true });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'acl', pos('primary'), '--max=25', '--page=tok', '--all'],
      { account: undefined },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_calendar_acl', { calendarId: 'primary', all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(['calendar', 'acl', pos('primary')], { account: undefined });
  });
});

describe('gog_calendar_move', () => {
  it('calls runOrDiagnose with the three positionals', async () => {
    await harness.callTool('gog_calendar_move', {
      calendarId: 'primary', eventId: 'ev1', destinationCalendarId: 'team@x.com',
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'move', pos('primary'), pos('ev1'), pos('team@x.com')],
      { account: undefined },
    );
  });

  it('passes --send-updates when provided', async () => {
    await harness.callTool('gog_calendar_move', {
      calendarId: 'primary', eventId: 'ev1', destinationCalendarId: 'team@x.com',
      sendUpdates: 'all',
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'move', pos('primary'), pos('ev1'), pos('team@x.com'), '--send-updates=all'],
      { account: undefined },
    );
  });
});

describe('gog_calendar_out_of_office', () => {
  it('calls runOrDiagnose with required from/to only', async () => {
    await harness.callTool('gog_calendar_out_of_office', { from: '2026-06-01', to: '2026-06-05' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'out-of-office', '--from=2026-06-01', '--to=2026-06-05'],
      { account: undefined },
    );
  });

  it('passes calendarId and all optional flags when provided', async () => {
    await harness.callTool('gog_calendar_out_of_office', {
      from: '2026-06-01', to: '2026-06-05',
      calendarId: 'primary',
      summary: 'Vacation',
      autoDecline: 'new',
      declineMessage: 'Away',
      allDay: true,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      [
        'calendar', 'out-of-office', pos('primary'),
        '--from=2026-06-01', '--to=2026-06-05',
        '--summary=Vacation', '--auto-decline=new',
        '--decline-message=Away', '--all-day',
      ],
      { account: undefined },
    );
  });

  it('omits --all-day when false', async () => {
    await harness.callTool('gog_calendar_out_of_office', { from: '2026-06-01', to: '2026-06-05', allDay: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'out-of-office', '--from=2026-06-01', '--to=2026-06-05'],
      { account: undefined },
    );
  });
});

describe('gog_meet_participants', () => {
  it('calls runOrDiagnose with meetingCode', async () => {
    await harness.callTool('gog_meet_participants', { meetingCode: 'abc-defg-hij' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'participants', pos('abc-defg-hij')],
      { account: undefined },
    );
  });

  it('passes --conference and pagination flags', async () => {
    await harness.callTool('gog_meet_participants', {
      meetingCode: 'abc-defg-hij',
      conference: 'conf123',
      max: 100,
      page: 'tok',
      all: true,
    });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      [
        'meet', 'participants', pos('abc-defg-hij'),
        '--conference=conf123',
        '--max=100',
        '--page=tok',
        '--all',
      ],
      { account: undefined },
    );
  });

  it('omits --all when false', async () => {
    await harness.callTool('gog_meet_participants', { meetingCode: 'abc-defg-hij', all: false });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['meet', 'participants', pos('abc-defg-hij')],
      { account: undefined },
    );
  });
});

describe('gog_calendar_unsubscribe', () => {
  it('calls runOrDiagnose with calendarId', async () => {
    await harness.callTool('gog_calendar_unsubscribe', { calendarId: 'cal@group.calendar.google.com' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'unsubscribe', pos('cal@group.calendar.google.com')],
      { account: undefined },
    );
  });

  it('passes account through', async () => {
    await harness.callTool('gog_calendar_unsubscribe', { calendarId: 'cal', account: 'me@x.com' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'unsubscribe', pos('cal')],
      { account: 'me@x.com' },
    );
  });
});

describe('gog_calendar_delete_calendar', () => {
  it('calls runOrDiagnose with calendarId', async () => {
    await harness.callTool('gog_calendar_delete_calendar', { calendarId: 'cal' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'delete-calendar', pos('cal'), '--force'],
      { account: undefined },
    );
  });

  it('passes account through', async () => {
    await harness.callTool('gog_calendar_delete_calendar', { calendarId: 'cal', account: 'me@x.com' });
    expect(lib.runOrDiagnose).toHaveBeenCalledWith(
      ['calendar', 'delete-calendar', pos('cal'), '--force'],
      { account: 'me@x.com' },
    );
  });
});

// --- gog 0.48 calendar gaps ---

const last = () => vi.mocked(lib.runOrDiagnose).mock.calls.at(-1)!;
const toolNamed = async (name: string) => (await harness.client.listTools()).tools.find((t) => t.name === name)!;
const paramNames = (tool: { inputSchema: unknown }) =>
  Object.keys((tool.inputSchema as { properties?: object }).properties ?? {}).sort();

describe('gog_calendar_create_calendar', () => {
  it('creates with only a summary', async () => {
    await harness.callTool('gog_calendar_create_calendar', { summary: 'Team' });
    expect(last()).toEqual([['calendar', 'create-calendar', pos('Team')], { account: undefined }]);
  });

  it('passes description, location, timezone and account', async () => {
    await harness.callTool('gog_calendar_create_calendar', {
      summary: 'Team', description: 'Shared', location: 'HQ', timezone: 'America/New_York', account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'create-calendar', pos('Team'),
      '--description=Shared', '--location=HQ', '--timezone=America/New_York',
    ], { account: 'me@x.com' }]);
  });
});

describe('gog_calendar_update_calendar', () => {
  it('appends --force last, because gog gates the update', async () => {
    await harness.callTool('gog_calendar_update_calendar', { calendarId: 'cal', summary: 'New' });
    expect(last()).toEqual([['calendar', 'update-calendar', pos('cal'), '--summary=New', '--force'], { account: undefined }]);
  });

  it('sends empty description/location to clear them, and passes timezone', async () => {
    await harness.callTool('gog_calendar_update_calendar', {
      calendarId: 'cal', description: '', location: '', timezone: 'UTC', account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'update-calendar', pos('cal'), '--description=', '--location=', '--timezone=UTC', '--force',
    ], { account: 'me@x.com' }]);
  });

  it('with check runs the read-only report and adds no --force', async () => {
    await harness.callTool('gog_calendar_update_calendar', { calendarId: 'cal', check: true });
    expect(last()).toEqual([['calendar', 'update-calendar', pos('cal'), '--check'], { account: undefined }]);
  });

  it('warns that a timezone change shifts existing events', async () => {
    const tool = await toolNamed('gog_calendar_update_calendar');
    expect(tool.description).toMatch(/timezone/i);
    expect(tool.description).toMatch(/every existing event/i);
  });
});

describe('gog_calendar_subscribe', () => {
  it('subscribes with no flags', async () => {
    await harness.callTool('gog_calendar_subscribe', { calendarId: 'x@group.calendar.google.com' });
    expect(last()).toEqual([['calendar', 'subscribe', pos('x@group.calendar.google.com')], { account: undefined }]);
  });

  it('passes colorId, hidden and selected=false', async () => {
    await harness.callTool('gog_calendar_subscribe', { calendarId: 'c', colorId: '7', hidden: true, selected: false, account: 'me@x.com' });
    expect(last()).toEqual([['calendar', 'subscribe', pos('c'), '--color-id=7', '--hidden', '--selected=false'], { account: 'me@x.com' }]);
  });

  it('sends nothing for selected=true (the gog default) or hidden=false', async () => {
    await harness.callTool('gog_calendar_subscribe', { calendarId: 'c', hidden: false, selected: true });
    expect(last()).toEqual([['calendar', 'subscribe', pos('c')], { account: undefined }]);
  });
});

describe('gog_calendar_conflicts', () => {
  it('runs with no flags', async () => {
    await harness.callTool('gog_calendar_conflicts', {});
    expect(last()).toEqual([['calendar', 'conflicts'], { account: undefined }]);
  });

  it('passes every window flag, repeats --cal, and passes calendars and all', async () => {
    await harness.callTool('gog_calendar_conflicts', {
      from: 'today', to: 'friday', today: true, week: true, days: 3, weekStart: 'sun',
      cal: ['primary', 'Work'], calendars: '1,2', all: true, account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'conflicts', '--from=today', '--to=friday', '--today', '--week', '--days=3', '--week-start=sun',
      '--cal=primary', '--cal=Work', '--calendars=1,2', '--all',
    ], { account: 'me@x.com' }]);
  });
});

describe('gog_calendar_team', () => {
  it('runs with the group email only', async () => {
    await harness.callTool('gog_calendar_team', { groupEmail: 'eng@example.com' });
    expect(last()).toEqual([['calendar', 'team', pos('eng@example.com')], { account: undefined }]);
  });

  it('passes every flag', async () => {
    await harness.callTool('gog_calendar_team', {
      groupEmail: 'eng@example.com', from: 'today', to: 'friday', today: true, tomorrow: true, week: true, days: 2,
      weekStart: 'mon', query: 'standup', max: 5, freebusy: true, noDedup: true, account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'team', pos('eng@example.com'), '--from=today', '--to=friday', '--today', '--tomorrow', '--week',
      '--days=2', '--week-start=mon', '--query=standup', '--max=5', '--freebusy', '--no-dedup',
    ], { account: 'me@x.com' }]);
  });

  it('says it needs Workspace and the groups scope', async () => {
    const tool = await toolNamed('gog_calendar_team');
    expect(tool.description).toMatch(/Workspace/);
    expect(tool.description).toMatch(/groups/);
  });
});

describe('gog_calendar_users', () => {
  it('runs with no flags', async () => {
    await harness.callTool('gog_calendar_users', {});
    expect(last()).toEqual([['calendar', 'users'], { account: undefined }]);
  });

  it('passes pagination flags', async () => {
    await harness.callTool('gog_calendar_users', { max: 10, pageToken: 'tok', all: true, account: 'me@x.com' });
    expect(last()).toEqual([['calendar', 'users', '--max=10', '--page=tok', '--all'], { account: 'me@x.com' }]);
  });

  it('says it needs the directory scope from --services contacts', async () => {
    const tool = await toolNamed('gog_calendar_users');
    expect(tool.description).toMatch(/directory/i);
    expect(tool.description).toMatch(/contacts/);
  });
});

describe('gog_calendar_time', () => {
  it('runs with no flags', async () => {
    await harness.callTool('gog_calendar_time', {});
    expect(last()).toEqual([['calendar', 'time'], { account: undefined }]);
  });

  it('passes calendar and timezone', async () => {
    await harness.callTool('gog_calendar_time', { calendar: 'work', timezone: 'UTC', account: 'me@x.com' });
    expect(last()).toEqual([['calendar', 'time', '--calendar=work', '--timezone=UTC'], { account: 'me@x.com' }]);
  });
});

describe('calendar aliases (local config, no account)', () => {
  it('gog_calendar_alias_list', async () => {
    await harness.callTool('gog_calendar_alias_list', {});
    expect(last()).toEqual([['calendar', 'alias', 'list'], {}]);
  });

  it('gog_calendar_alias_set', async () => {
    await harness.callTool('gog_calendar_alias_set', { alias: 'work', calendarId: 'abc@group.calendar.google.com' });
    expect(last()).toEqual([['calendar', 'alias', 'set', pos('work'), pos('abc@group.calendar.google.com')], {}]);
  });

  it('gog_calendar_alias_unset', async () => {
    await harness.callTool('gog_calendar_alias_unset', { alias: 'work' });
    expect(last()).toEqual([['calendar', 'alias', 'unset', pos('work')], {}]);
  });

  it('declares no account param on any alias tool', async () => {
    const tools = (await harness.client.listTools()).tools.filter((t) => t.name.startsWith('gog_calendar_alias_'));
    expect(tools).toHaveLength(3);
    for (const t of tools) expect(paramNames(t)).not.toContain('account');
  });
});

describe('gog_calendar_focus_time (args)', () => {
  it('runs with from/to only (the default auto-decline is accepted by the harness)', async () => {
    await harness.callTool('gog_calendar_focus_time', { from: '2026-12-08T09:00:00Z', to: '2026-12-08T11:00:00Z' });
    expect(last()).toEqual([['calendar', 'focus-time', '--from=2026-12-08T09:00:00Z', '--to=2026-12-08T11:00:00Z'], { account: undefined }]);
  });

  it('passes every flag and repeats --rrule', async () => {
    await harness.callTool('gog_calendar_focus_time', {
      from: 'a', to: 'b', calendarId: 'work', summary: 'Deep work', autoDecline: 'none', declineMessage: 'Busy',
      chatStatus: 'available', rrule: ['RRULE:FREQ=DAILY', 'EXDATE:20261225'], account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'focus-time', pos('work'), '--from=a', '--to=b', '--summary=Deep work', '--auto-decline=none',
      '--decline-message=Busy', '--chat-status=available', '--rrule=RRULE:FREQ=DAILY', '--rrule=EXDATE:20261225',
    ], { account: 'me@x.com' }]);
  });
});

describe('gog_calendar_working_location', () => {
  it('runs with from, to and type', async () => {
    await harness.callTool('gog_calendar_working_location', { from: '2026-12-08', to: '2026-12-09', type: 'home' });
    expect(last()).toEqual([['calendar', 'working-location', '--from=2026-12-08', '--to=2026-12-09', '--type=home'], { account: undefined }]);
  });

  it('passes every flag', async () => {
    await harness.callTool('gog_calendar_working_location', {
      from: 'a', to: 'b', type: 'office', calendarId: 'primary', officeLabel: 'HQ', buildingId: 'B1', floorId: 'F2',
      deskId: 'D3', customLabel: 'Cafe', account: 'me@x.com',
    });
    expect(last()).toEqual([[
      'calendar', 'working-location', pos('primary'), '--from=a', '--to=b', '--type=office', '--office-label=HQ',
      '--building-id=B1', '--floor-id=F2', '--desk-id=D3', '--custom-label=Cafe',
    ], { account: 'me@x.com' }]);
  });
});

describe('gog_calendar_propose_time', () => {
  it('runs with calendarId and eventId only', async () => {
    await harness.callTool('gog_calendar_propose_time', { calendarId: 'primary', eventId: 'e1', account: 'me@x.com' });
    expect(last()).toEqual([['calendar', 'propose-time', pos('primary'), pos('e1')], { account: 'me@x.com' }]);
  });

  it('exposes no decline/comment/open and points declining at gog_calendar_respond', async () => {
    const tool = await toolNamed('gog_calendar_propose_time');
    expect(paramNames(tool)).toEqual(['account', 'calendarId', 'eventId']);
    expect(tool.description).toMatch(/gog_calendar_respond/);
  });
});

describe('gog_calendar_raw', () => {
  it('dumps the event losslessly', async () => {
    await harness.callTool('gog_calendar_raw', { calendarId: 'primary', eventId: 'e1' });
    expect(last()).toEqual([['calendar', 'raw', pos('primary'), pos('e1')], { account: undefined, lossless: true }]);
  });

  it('passes --pretty and account', async () => {
    await harness.callTool('gog_calendar_raw', { calendarId: 'primary', eventId: 'e1', pretty: true, account: 'me@x.com' });
    expect(last()).toEqual([['calendar', 'raw', pos('primary'), pos('e1'), '--pretty'], { account: 'me@x.com', lossless: true }]);
  });
});
