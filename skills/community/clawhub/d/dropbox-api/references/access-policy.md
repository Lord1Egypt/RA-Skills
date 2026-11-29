# Dropbox access policy

An access policy limits which endpoints Dropbox connections may call through Maton. Change it only when the user asks; see the Connections section of SKILL.md. Also at https://docs.maton.ai/dropbox#permissions.

## Read-only access policy

The rules the Maton console saves when the user picks **Read** for Dropbox: its 64 read-only endpoints. Endpoints Maton has found to return credentials, start jobs, or spend credits are left out; a few reads that can change state or return a secret depending on their parameters stay in, and their descriptions say how. Save them as `policy.json` and pass `--access-policy-file policy.json` to `maton connection create` or `maton connection update`; trim or extend them when the user wants narrower or wider access.

```bash
maton connection create dropbox --access-policy-file policy.json
maton connection update {connection_id} --access-policy-file policy.json
```

```json
{
  "allow": [
    {"method": "POST", "path": "2/account/get_photo"},
    {"method": "POST", "path": "2/check/user"},
    {"method": "POST", "path": "2/file_properties/properties/search"},
    {"method": "POST", "path": "2/file_properties/properties/search/continue"},
    {"method": "POST", "path": "2/file_properties/templates/get_for_user"},
    {"method": "POST", "path": "2/file_properties/templates/list_for_user"},
    {"method": "POST", "path": "2/file_requests/count"},
    {"method": "POST", "path": "2/file_requests/get"},
    {"method": "POST", "path": "2/file_requests/list"},
    {"method": "POST", "path": "2/file_requests/list/continue"},
    {"method": "POST", "path": "2/file_requests/list_v2"},
    {"method": "POST", "path": "2/files/alpha/get_metadata"},
    {"method": "POST", "path": "2/files/download"},
    {"method": "POST", "path": "2/files/download_zip"},
    {"method": "POST", "path": "2/files/export"},
    {"method": "POST", "path": "2/files/get_file_lock_batch"},
    {"method": "POST", "path": "2/files/get_metadata"},
    {"method": "POST", "path": "2/files/get_preview"},
    {"method": "POST", "path": "2/files/get_temporary_link"},
    {"method": "POST", "path": "2/files/get_thumbnail"},
    {"method": "POST", "path": "2/files/get_thumbnail_batch"},
    {"method": "POST", "path": "2/files/get_thumbnail_v2"},
    {"method": "POST", "path": "2/files/list_folder"},
    {"method": "POST", "path": "2/files/list_folder/continue"},
    {"method": "POST", "path": "2/files/list_folder/get_latest_cursor"},
    {"method": "POST", "path": "2/files/list_revisions"},
    {"method": "POST", "path": "2/files/search"},
    {"method": "POST", "path": "2/files/search/continue_v2"},
    {"method": "POST", "path": "2/files/search_v2"},
    {"method": "POST", "path": "2/files/tags/get"},
    {"method": "POST", "path": "2/openid/userinfo"},
    {"method": "POST", "path": "2/paper/docs/download"},
    {"method": "POST", "path": "2/paper/docs/folder_users/list"},
    {"method": "POST", "path": "2/paper/docs/folder_users/list/continue"},
    {"method": "POST", "path": "2/paper/docs/get_folder_info"},
    {"method": "POST", "path": "2/paper/docs/get_metadata"},
    {"method": "POST", "path": "2/paper/docs/list"},
    {"method": "POST", "path": "2/paper/docs/list/continue"},
    {"method": "POST", "path": "2/paper/docs/sharing_policy/get"},
    {"method": "POST", "path": "2/paper/docs/users/list"},
    {"method": "POST", "path": "2/paper/docs/users/list/continue"},
    {"method": "POST", "path": "2/sharing/get_file_metadata"},
    {"method": "POST", "path": "2/sharing/get_file_metadata/batch"},
    {"method": "POST", "path": "2/sharing/get_folder_metadata"},
    {"method": "POST", "path": "2/sharing/get_shared_link_file"},
    {"method": "POST", "path": "2/sharing/get_shared_link_metadata"},
    {"method": "POST", "path": "2/sharing/get_shared_links"},
    {"method": "POST", "path": "2/sharing/list_file_members"},
    {"method": "POST", "path": "2/sharing/list_file_members/batch"},
    {"method": "POST", "path": "2/sharing/list_file_members/continue"},
    {"method": "POST", "path": "2/sharing/list_folder_members"},
    {"method": "POST", "path": "2/sharing/list_folder_members/continue"},
    {"method": "POST", "path": "2/sharing/list_folders"},
    {"method": "POST", "path": "2/sharing/list_folders/continue"},
    {"method": "POST", "path": "2/sharing/list_mountable_folders"},
    {"method": "POST", "path": "2/sharing/list_mountable_folders/continue"},
    {"method": "POST", "path": "2/sharing/list_received_files"},
    {"method": "POST", "path": "2/sharing/list_received_files/continue"},
    {"method": "POST", "path": "2/sharing/list_shared_links"},
    {"method": "POST", "path": "2/users/features/get_values"},
    {"method": "POST", "path": "2/users/get_account"},
    {"method": "POST", "path": "2/users/get_account_batch"},
    {"method": "POST", "path": "2/users/get_current_account"},
    {"method": "POST", "path": "2/users/get_space_usage"}
  ],
  "deny": []
}
```

## Endpoints

The read endpoints in this policy are listed with descriptions at https://docs.maton.ai/dropbox#permissions. To narrow or widen access, change the rules above; a path is relative to the app, and `{id}` matches one path segment.
