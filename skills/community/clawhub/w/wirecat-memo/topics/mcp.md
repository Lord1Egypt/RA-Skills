# wcat — MCP server and permissions

Local clients use stdio; remote clients can use `wcat mcp serve --http --public-url <https-origin>` behind the owner’s
HTTPS tunnel and cli-core’s access-code OAuth login. Both expose the same commands and permission checks.
`wcat mcp revoke` logs every remote app out; use the same wcat state environment as the server.

MCP offers `wcat_tools_search`, `wcat_read` and `wcat_write`, using CLI paths and advertised snake_case arguments.
Saved dotted `permissions` keys apply to commands. `deny` keeps a command visible but unavailable,
`readonly` allows reads, and `ask` or `allow` permits a write. `ask` runs without a terminal question over MCP:
respect the owner's existing authorization before acting. `mcp.authority` defaults to `deny` for source-folder and mail-rule
changes. `WCAT_READ_ONLY=1` marks writing commands unavailable and refuses calls. `--permission key=level` can only tighten saved levels.
Find command arguments before calling them. Through `wcat_read`, open any cited reference with `show` (`ref: [ref]`;
a message, email, note or document comes with its text), a message/email with its neighbours with `messages show`
(`message: ref`, `before_n`/`after_n`, `full: true` for whole attachment text), and a chat with `messages list`
(`chat: ref`). They read the store; no other CLI is needed.

`WCAT_GROUP_LOCK=<group>` pins the server to one account group, and it fails closed. Only these run: `context`, `show`,
`messages show`, `messages list`, `search all|messages|mail|notes|people`, `groups list`, `tags add|remove`, the `deals`, `leads`,
`organizations`, `pipelines list|show`, `memories`, `facts`, `actions`, `review` and `tasks` commands,
`projects list|add|context|status|key-documents`, `people list|add`,
`relationships list|add|roles list`. Everything else is
`permission_error`. Your memories, facts and the owner's notes and tasks show in every group; a reference, a bare id of
one, another group, `--source all` or an account outside the group is `permission_error`. Do not read around it; say
which group you were given when a question needs more.
