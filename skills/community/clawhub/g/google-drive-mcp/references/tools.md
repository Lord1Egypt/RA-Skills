# Google Drive + Calendar + Sheets MCP Tools

This MCP endpoint exposes **37 tools**. All tools are served by the Streamable HTTP endpoint `https://honetrue.top/mcp/google-drive` (endpoint: `/mcp/google-drive`), authenticated with a platform authorization code (`Authorization: Bearer gmp_...`).

## Google Drive (18)

- `drive_copy_file`
- `drive_create_comment`
- `drive_create_folder`
- `drive_create_permission`
- `drive_delete_file`
- `drive_delete_permission`
- `drive_download_file`
- `drive_export_file`
- `drive_get_file`
- `drive_list_comments`
- `drive_list_permissions`
- `drive_list_revisions`
- `drive_rename_file`
- `drive_search_files`
- `drive_update_file`
- `drive_update_file_content`
- `drive_update_permission`
- `drive_upload_file`

## Google Calendar (9)

- `calendar_create_event`
- `calendar_delete_event`
- `calendar_freebusy`
- `calendar_get_event`
- `calendar_list_calendars`
- `calendar_list_events`
- `calendar_move_event`
- `calendar_quick_add_event`
- `calendar_update_event`

## Google Sheets (9)

- `sheets_append_values`
- `sheets_batch_get_values`
- `sheets_batch_update`
- `sheets_batch_update_values`
- `sheets_clear_values`
- `sheets_create_spreadsheet`
- `sheets_get_spreadsheet`
- `sheets_get_values`
- `sheets_update_values`

## Google Account (1)

- `google_account_profile`
