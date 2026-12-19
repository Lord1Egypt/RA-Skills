# The same steps as MCP tools

Read this only if you cannot run a shell. The CLI in [SKILL.md](SKILL.md) is the
default because it needs no config file, no restart, and adds nothing to your tool
list.

## Register the server

Registering a server changes the user's client configuration, so ask the user
first, and let them add it themselves if they prefer: give them the URL or the
block below. There are two servers with the same tools. Neither needs a key in the chat or in
a config file.

**Hosted.** Add `https://publishq.com/mcp` as a remote MCP server. On first use the
client opens PublishQ in the user's browser: they sign in, choose what it may do,
and click **Approve**. Nothing to install. Gemini CLI waits for the user to run
`/mcp auth publishq` before it opens the browser. Use this one unless the client
only runs local (stdio) servers.

**Local.** The command is `npx -y @publishq/mcp@1.4.0` over **stdio**. It uses the
CLI's login, so sign the user in first with step 1 of [SKILL.md](SKILL.md), running
the CLI through npx: `npx -y @publishq/cli@1.3.0 login --no-wait`, then the same
command without `--no-wait`. When `PUBLISHQ_API_KEY` is already in the environment
(a client's secret store or a CI job put it there), the server reads it and no
sign-in is needed. With no shell to run the login in, use the hosted server.

Most clients take this block, in a JSON file they name themselves:

```json
{
  "mcpServers": {
    "publishq": {
      "command": "npx",
      "args": ["-y", "@publishq/mcp@1.4.0"]
    }
  }
}
```

Some take an `mcp add` subcommand instead, and Codex wants the same values as
TOML. Whichever your client uses, it is three values: name, command, args.

Then ask the user to restart the client, or reload its MCP servers, or the tools do
not appear.

**Uploading on the hosted server.** It cannot read your disk, so
`publishq_upload_media` there takes a public `url` or a file the user attached in
the chat. For a file on the machine you run commands on, call
`publishq_create_media_upload`, then send the file with a `PUT` to the `uploadUrl`
it returns, with the same `Content-Type` and no `Authorization` header:

```bash
curl -X PUT -H "Content-Type: image/jpeg" --upload-file ./photo.jpg "<uploadUrl>"
```

Attach the media id it returned to the post. That file lands at the top level; move
it into a folder with `publishq_move_media` once a post uses it.

## Tool per step

Every tool takes the same arguments as the flag of the same name, and returns the
same JSON.

| Step                   | CLI                               | Tool                               |
| ---------------------- | --------------------------------- | ---------------------------------- |
| 1. Accounts and ids    | `pq accounts list`                | `publishq_list_accounts`           |
| 1. Sign in             | `pq login --no-wait`              | none (see above)                   |
| 2. Upload media        | `pq media upload --file <path>`   | `publishq_upload_media`            |
| 3. TikTok creator info | `pq accounts tiktok-creator-info` | `publishq_get_tiktok_creator_info` |
| 4. Create the post     | `pq posts create`                 | `publishq_create_post`             |
| Read one post          | `pq posts get <id>`               | `publishq_get_post`                |
| List posts             | `pq posts list`                   | `publishq_list_posts`              |
| Edit before it fires   | `pq posts update <id>`            | `publishq_update_post`             |
| Cancel a post          | `pq posts delete <id>`            | `publishq_delete_post`             |
| Drop one account       | `pq posts remove-account`         | `publishq_remove_post_account`     |
| Failed posts           | `pq posts list --status FAILED`   | `publishq_list_posts` with `status` |
| Retry a failed account | `pq posts retry`                  | `publishq_retry_post_account`      |
| Post analytics         | `pq posts analytics <id>`         | `publishq_get_post_analytics`      |
| Post analytics, one account | `pq posts analytics <id> <accountId>` | `publishq_get_post_account_analytics` |
| Account analytics      | `pq accounts analytics <id>`      | `publishq_get_account_analytics`   |
| List media             | `pq media list`                   | `publishq_list_media`              |
| Read one media item    | `pq media get <id>`               | `publishq_get_media`               |
| Delete one media item  | `pq media delete <id>`            | `publishq_delete_media`            |
| List media folders     | `pq media folders`                | `publishq_list_media_folders`      |
| Move media to a folder | `pq media move <ids..>`           | `publishq_move_media`              |
| Rename a folder        | `pq media folders rename`         | `publishq_rename_media_folder`     |
| Preview a folder delete | `pq media folders preview-delete` | `publishq_preview_media_folder_deletion` |
| Delete a folder        | `pq media folders delete`         | `publishq_delete_media_folder`     |
| Workspaces             | `pq workspaces list`              | `publishq_list_workspaces`         |
| Move accounts in       | `pq workspaces move-accounts`     | `publishq_move_accounts_to_workspace` |
| Take accounts out      | `pq workspaces remove-accounts`   | `publishq_remove_accounts_from_workspace` |
| Delete a workspace     | `pq workspaces delete <id>`       | `publishq_delete_workspace`        |
| Plan limits and usage  | `pq usage`                        | `publishq_get_usage`               |

`publishq_get_workspace` and `publishq_create_workspace` exist too, for a login
holding several sets of accounts.

`publishq_create_post` takes `mediaIds`, and takes every account in one call. The
fan-out rule in step 4 of [SKILL.md](SKILL.md) is the same here.
`publishq_upload_media` and `publishq_list_media` take a `folderPath`, see
[MEDIA.md](MEDIA.md).

`publishq_delete_post`, `publishq_delete_media`, `publishq_delete_media_folder` and
`publishq_delete_workspace` are destructive: ask the **human in the loop** first, and leave them out of your
allowlist if the user wants them unavailable. Before `publishq_delete_media_folder`,
call `publishq_preview_media_folder_deletion` and pass its `fileCount` as
`expectedFileCount`.
