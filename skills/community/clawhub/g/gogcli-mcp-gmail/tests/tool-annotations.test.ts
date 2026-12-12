import { authToolsFor, registerGmailTools, registerUploadTools } from '../../gogcli-mcp/src/lib.js';
import { registerExtraGmailTools } from '../src/tools/gmail-extra.js';
import { describeToolAnnotations, LOCAL_AUTH_TOOLS } from '../../gogcli-mcp/tests/support/tool-annotations.js';

// The same registrar list src/index.ts hands to runMcp.
describeToolAnnotations([authToolsFor('gmail'), registerGmailTools, registerExtraGmailTools, registerUploadTools] as never, {
  tools: 81,
  destructive: 37, // + gog_gmail_drafts_copy_to, which sends mail; + 9 settings writes (forwarding/autoforward/delegates/filters export/watch/track setup)
  local: [...LOCAL_AUTH_TOOLS, 'gog_upload_slots', 'gog_gmail_url', 'gog_gmail_watch_status', 'gog_gmail_track_status', 'gog_gmail_track_setup'],
});
