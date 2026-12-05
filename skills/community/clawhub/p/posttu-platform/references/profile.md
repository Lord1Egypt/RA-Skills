# Profile Platform API Reference

Resolve creator profile overviews across supported platforms.

These tools act on a **connected Profile channel** in your Posttu workspace — unlike the public `posttu-scraper` skill, they operate on the authenticated account itself. Requirements:

- A connected Profile channel (connect it in the Posttu dashboard first).
- An API key or OAuth token granted the listed scopes (`profile:read` for reads, `profile:write` for mutations).

**Dual execution:** every MCP tool maps 1:1 to the public REST API — call `POST https://posttu.com/api/v1/<endpoint-path>` with the same JSON body and `Authorization: Bearer <token>`.
## Tools (1)

## Profile

### `profile_overview`

Resolve a cross-platform profile overview. Resolves a creator profile across supported platforms, returning identity, avatar, bio, external URL and platform-specific custom data.

- Scope: `profile:read`
- REST: `POST /api/v1/profile/overview`
- Params: `platform` (Required), `externalSenderId` (Optional), `username` (Optional), `channelId` (Optional)
