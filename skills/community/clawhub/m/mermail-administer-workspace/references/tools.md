# Workspace administration tool map

## Usage and discovery

- `get_ai_credit_usage`, `list_ai_credit_events`, `get_api_credit_usage`, `get_email_usage` — AI credit allowance, charged/reserved/remaining amounts, mode, renewal, and bounded event history are separate from API and provision credits. See [ai-credits.md](ai-credits.md).
- `list_workspaces`, `get_workspace`, `get_workspace_storage`
- `list_workspace_members`, `list_email_domains`
- `list_workspace_mailboxes`, `list_mailboxes`, `get_mailbox`, `get_mailbox_storage`
- `list_mailbox_aliases` — saved and blocked plus aliases for a hosted mailbox. Any valid unblocked tag receives mail without being saved; `enabled=false` means plus aliases are unavailable for that mailbox.
- `list_webhooks`, `get_webhook`, `list_webhook_deliveries` — workspace-admin reads for subscriptions and delivery attempts. Keep destination URLs, Authorization values, signing secrets, and selected email content out of summaries.

## Administrative writes

- `update_workspace`, `update_member_role`
- `invite_workspace_member`, `resend_workspace_invite` — require an exact-recipient preview and approval
- `add_email_domain`, `verify_email_domain` — require Developer-plan access
- `create_mailbox` — list first; `body` requires `email` and `name`, while `workspaceId` is optional for credential-bound MCP when the live schema permits omission. Pass the exact resolved workspace ID when CLI, REST, or another live transport requires it. Make one explicitly authorized provision with no blind write retry.
- `update_mailbox_settings` — mailbox-admin only. For email response behavior, inspect existing settings and modify only the intended `settings.agentAutoResponse.mode` (`draft_for_review` or `automatic_triage`), preserving the remaining policy and mailbox settings. Use the live input schema and verify with `get_mailbox`; this is separate from `set_default_task_triager`.
- `save_mailbox_alias`, `remove_mailbox_alias` — mailbox settings admin only. `save_mailbox_alias` takes `body` `{tag, label?}`; tags are 1–32 letters, numbers, dots, underscores, or hyphens, start and end with a letter or number, and are normalized to lowercase. Aliases share the mailbox's permissions and limits. `remove_mailbox_alias` removes only the saved shortcut: delivery continues and an existing block remains.
- `create_webhook`, `update_webhook` — workspace-admin only. The destination receives selected email content. Preview the destination host and exact events; destination URLs and Authorization values are write-only. `create_webhook` returns a signing secret only once and requires a stable `idempotencyKey`.
- `test_webhook`, `retry_webhook_delivery` — workspace-admin external effects. Use one exact webhook/delivery target. Preserve the same `idempotencyKey` and arguments after an uncertain response instead of generating a second delivery.
- `rotate_webhook_secret` — workspace-admin secret rotation. The replacement secret is returned only once and invalidates the prior secret; disclose this impact before execution without copying either secret into chat.

## Destructive

- `remove_workspace_member`, `delete_email_domain`, `update_mailbox_alias`, `create_webhook`, `update_webhook`, `delete_webhook`, `test_webhook`, `retry_webhook_delivery`, `rotate_webhook_secret`

`update_mailbox_alias` takes `body` `{label?, saved?, blocked?}` and is mailbox settings admin only. Blocking an alias discards future incoming mail to it and prevents sends from it, including pending scheduled sends; existing mail and routines remain. Set `blocked=false` explicitly to unblock.

Require explicit approval and a single-use token from `prepare_destructive_action`. The current MCP catalog does not expose `delete_workspace`; do not invent or call that removed tool.
