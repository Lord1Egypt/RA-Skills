import { authToolsFor, registerCalendarTools } from '../../gogcli-mcp/src/lib.js';
import { registerExtraCalendarTools } from '../src/tools/calendar-extra.js';
import { describeToolAnnotations, LOCAL_AUTH_TOOLS } from '../../gogcli-mcp/tests/support/tool-annotations.js';

// The same registrar list src/index.ts hands to runMcp.
describeToolAnnotations([authToolsFor('calendar'), registerCalendarTools, registerExtraCalendarTools] as never, {
  tools: 47,
  destructive: 14,
  local: [...LOCAL_AUTH_TOOLS, 'gog_calendar_alias_list', 'gog_calendar_alias_set', 'gog_calendar_alias_unset'],
});
