---
name: x-api-scraper-cli
description: Read-only. Use this skill to fetch public Twitter/X data (profiles, tweet search, timelines, followers, following, lists, articles lookup, trending tweets) through the x-api-scraper command-line client with a TwexAPI API key, including installing the CLI, configuring the key and previewing requests with --dry-run.
allowed-tools: Bash(x-api-scraper:*) Bash(node ./bin/x-api-scraper.js:*) Bash(npm install -g @twexapi-dev/x-api-scraper-cli)
---

# x-api-scraper-cli

Use this skill when the task should be completed by running `x-api-scraper` commands instead of re-implementing request logic by hand.

This skill is read-only: it fetches public X (Twitter) data with a TwexAPI API key and never changes anything on an X account. Follow the read-only rule below.

## Use this skill when

- the user wants to install or run the `x-api-scraper` CLI
- the user wants to configure an API key / app config
- the user wants to test or inspect requests with `--dry-run`
- the user wants to call supported Twitter/X read commands for users, tweets, articles lookup, profile, timeline, global trending tweets, search, followers, following, or lists
- the user knows an endpoint path and wants to call it through the generic `x-api-scraper <path>` form

Do not treat this skill as the main interface when the task is to edit the CLI source code itself.

## Default approach

1. Confirm the CLI is available.
2. Make sure an app config or API key is available.
3. Prefer convenience read commands first.
4. Fall back to `x-api-scraper <path>` only when no convenience command fits.
5. Use `--dry-run` to preview request construction when helpful.

## Install and run

For normal users, prefer the published npm package:

```bash
npm install -g @twexapi-dev/x-api-scraper-cli
x-api-scraper --help
```

When working from this repository:

```bash
node ./bin/x-api-scraper.js --help
```

If a local executable is needed while developing:

```bash
npm link
x-api-scraper --help
```

Requires Node.js 18 or newer.

## Auth rules

- API keys come from `https://twexapi.io/dashboard`.
- For one-off commands, `X_API_SCRAPER_KEY` or `--api-key` is acceptable.
- The CLI also respects `X_API_SCRAPER_BASE_URL` and `X_API_SCRAPER_CONFIG_DIR`.
- For repeated usage, prefer saved app configs with `auth apps add`.
- By default the CLI reads and writes persistent config in `~/.x-api-scraper/config.json`.
- Saved app configs may include API keys in plain JSON.
- On shared machines or CI, prefer `--config-dir` or `X_API_SCRAPER_CONFIG_DIR` to isolate credentials.

App setup:

```bash
x-api-scraper auth apps add --name prod --api-key "twitterx_..."
x-api-scraper auth apps use prod
```

Inspect config:

```bash
x-api-scraper config show
x-api-scraper config path
```

## Command selection

Prefer convenience read commands such as:

```bash
x-api-scraper --app prod about elonmusk
x-api-scraper --app prod users elonmusk sama
x-api-scraper --app prod search users "openai" --count 20
x-api-scraper --app prod trending tweets --country "United States" --topic "Sports" --count 50
x-api-scraper --app prod timeline user elonmusk
x-api-scraper --app prod tweet lookup 1900000000000000000 --summary
```

Use the generic path form when the endpoint is known but not wrapped:

```bash
x-api-scraper /twitter/elonmusk/about
x-api-scraper -X POST -d '["elonmusk","sama"]' /twitter/users
```

## Read-only rule

- Only run these read commands: `users`, `about`, `search tweets|users|hashtags|cashtags`, `followers` (including `followers verified`), `following`, `timeline user`, `tweet lookup|thread|replies`, `community search|get|members|tweets|search-tweets`, `list search|members|subscribers`, `article markdown|lookup` and `trending tweets`, plus `auth apps`, `config` and `--help`.
- Never run `tweet create|quote|like|bookmark|retweet`, `user follow|unfollow`, `list create`, `profile update`, `article publish-md` or any `dm` command. If the user asks for one, say that this skill is read-only and stop.
- Never create, use or ask for cookies, `auth_token`, `ct0` or `auth profiles`. The only credential this skill handles is the TwexAPI API key.
- With the generic path form, only call read endpoints and never use `-X DELETE`, `PUT` or `PATCH`. `-X POST` is allowed only for these read endpoints, which take a JSON body: `/twitter/users`, `/twitter/tweets/lookup`, `/twitter/advanced_search/page`, `/twitter/community/search`, `/twitter/community/search-tweets`, `/twitter/list/search`, `/x/article` and `/v3/twitter/users/followers|following|verified-followers`.
- Never call these write or private paths: `/twitter/tweets/create`, `/twitter/tweets/quote`, `/twitter/tweets/<id>/like|retweet|bookmark`, `/twitter/user/follow`, `/twitter/list/create`, `/twitter/profile`, `/twitter/<auth_token>/cookie`, `/x/articles/draft`, `/x/article/<id>/title|cover|content|publish`, or any DM path (`/v2/dm/...`, `/v3/twitter/conversations`, `/v3/twitter/dm-history`, `/v3/twitter/dm-media`, `/v3/twitter/send-dm`).
- Only send requests to the configured TwexAPI base URL (`https://api.twexapi.io` by default). Since 0.1.4 the CLI refuses to attach the API key to any other origin; do not work around that.

## Execution rules

- Put global options such as `--app`, `--api-key`, and `--dry-run` before the command.
- The CLI masks secrets in config output and dry-run previews, but still avoid echoing raw credentials back to the user.

## Recommended test flow

Use an isolated config directory for local testing:

```bash
x-api-scraper --config-dir ./.x-api-scraper-local config show
```

Recommended order:

1. Verify the CLI starts with `x-api-scraper --help` or `node ./bin/x-api-scraper.js --help`.
2. Verify a read command such as `about` or `users`.
3. Verify a raw-path request if needed.
