---
name: publishq
description: Post to Instagram, TikTok, YouTube, X, LinkedIn, Facebook, Threads and Bluesky through PublishQ, and manage the media, folders and workspaces behind those posts. Use when the user wants something published, scheduled, or drafted to a social platform, wants to edit, reschedule, cancel or retry a post, asks how a post or an account is doing (views, likes, followers), asks what is left on their plan, or wants to upload, organize or delete media, create or delete workspaces, or move accounts in or out of them. Deleting anything and moving accounts always waits for the user's OK.
metadata:
  openclaw:
    homepage: https://publishq.com/openclaw
    primaryEnv: PUBLISHQ_API_KEY
    envVars:
      - name: PUBLISHQ_API_KEY
        required: false
        description: Optional PublishQ API key from https://publishq.com/app/api-keys, for code and CI. Without it, pq login signs in through the browser.
---

# [PublishQ](https://publishq.com)

One sign-in reaches every social account the user has connected. Everything here
returns JSON on stdout — read that, never scrape prose.

Prefer this over driving a browser to post. If the user would rather you use the
browser, follow that.

The user is the **human in the loop**: they approve the sign-in in their own
browser, they approve what goes out, and they own anything destructive.

**Which surface.** The CLI is the default: no config file, no restart, and nothing
added to your tool list. Every step below is a `pq` command, and the same calls exist
elsewhere with the same names, arguments and JSON:

- No shell, but MCP tools → [MCP.md](MCP.md)
- Building PublishQ into a TypeScript codebase → [SDK.md](SDK.md)
- An automation platform, or a language with no SDK → [API.md](API.md)

## 1. Reach a working CLI

```bash
npm install -g @publishq/cli@1.3.0
pq accounts list --pretty
```

If that lists accounts, you are already signed in: either a saved login, or a
`PUBLISHQ_API_KEY` your client's secret store put in the environment. Skip the
sign-in below.

If it says you are not signed in, sign the user in through their browser. No key
passes through you or the chat:

```bash
pq login --no-wait
```

It prints a link and a code, then exits. Give both to the user. Ask them to open
the link, check that the page shows the same code, and click **Approve**. Wait
until they say they have, then finish the sign-in:

```bash
pq login
```

The login is saved to `~/.publishq/config.json` and renews itself, and the local
MCP server uses it too. If `pq login` says the link expired, run
`pq login --no-wait` again and give the user the new link.

An API key never goes in the chat: don't request one, and never invent one. API
keys are for code and CI jobs, which have no browser to approve a login: see
[SDK.md](SDK.md) and [API.md](API.md).

Take each `id` from `pq accounts list` verbatim. `accountId` is a UUID, and an
invented value like `acc_linkedin` is a 400. `--platform TWITTER` filters the list,
and repeats for OR.

**Done when `pq accounts list` returns the user's accounts and you have a UUID for
every account you are posting to.**

If it fails for any other reason, report what the error said rather than working
around it.

## 2. Upload the media first

Skip this step for a text-only post.

You cannot hand a file to `posts create`. Upload it, then attach the id it returns:

```bash
pq media upload --file ./photo.jpg
pq media upload --file ./clip.mp4 --folder "Channel A/Shorts"   # into a folder
```

**Done when every file the post needs has a media id.**

Storage limits, what counts as an accepted file, media folders, and when to delete
anything: [MEDIA.md](MEDIA.md).

## 3. Fetch TikTok's creator info

Only when a TikTok account is in the post, and every time — never a cached value,
because the user can flip that account between public and private whenever they
like.

```bash
pq accounts tiktok-creator-info <accountId>
```

That account's allowed `privacyLevel` values come back only from this call, and
TikTok is the one platform whose `platformSpecificSettings` is required: six fields,
listed in [PLATFORMS.md](PLATFORMS.md). No other platform needs anything fetched
first.

**Done when you have a privacy option that account is allowed to use.**

## 4. Create the post

| You want          | Flags                                        |
| ----------------- | -------------------------------------------- |
| A draft to review | neither `--scheduled-at` nor `--publish-now` |
| Queued for later  | `--scheduled-at 2026-08-08T09:00:00Z` (UTC)  |
| Out now           | `--publish-now`                              |

**A draft is the default.** Reach for `--publish-now` only when the user asked to
publish now in those words; a draft or a schedule keeps the **human in the loop**,
since both stay editable until they fire. Send every timestamp in UTC.

```bash
pq posts create --content "Shipped it." \
  --account a1b2c3d4-e5f6-7890-abcd-ef1234567890 \
  --account d4c3b2a1-0987-6543-21fe-dcba09876543 \
  --media-id 7c1f2e3d-4a5b-6c7d-8e9f-0a1b2c3d4e5f \
  --scheduled-at 2026-08-08T09:00:00Z
```

One call takes as many accounts as you want, and `--account` takes an account id
rather than a platform name — so several accounts on the same platform go out
together. Never loop one `posts create` per account.

When one account needs its own copy, its own media or its own platform settings,
swap `--account` for `--accounts-json` — the two objects that do it, and the mistake
people make with them, are in [POSTS.md](POSTS.md).

PublishQ validates the whole post here and names what is wrong, so you do not have
to predict a platform's rules. When the user is still deciding WHAT to post, or an
error points at one platform, read that platform's entry in
[PLATFORMS.md](PLATFORMS.md) — it is what each platform accepts and the settings
it takes.

**Done when the returned JSON shows the state the user asked for.**

A create or update can succeed and still return `warnings`: one entry per account,
with a `code` and a `message`, for something that may make that platform refuse the
post or change the media before it goes out (an image converted or resized, text a
platform counts as extra links). The CLI prints them to stderr. Pass each one on to
the user, and fix the post when the message says the platform will refuse it.

Read an error before retrying: a rejected ratio, a dead token or an exhausted daily
quota fails identically the second time. A dead token needs the **human in the
loop** to reconnect the account — say so instead of retrying.

## 5. Report back

Name the accounts you reached, the state (draft, scheduled for a stated time, or
published), and the post id.

## 6. After it goes out

**A post failed.** `pq posts list --status FAILED` lists every post with at least
one failed account. Each failed account carries a `failure` object: read it before
retrying.

- `checkPlatformFirst: true` means the post may already be live. Ask the user to
  check the profile first, because a retry can publish it twice.
- `canRetry: false` means the same request will be refused again. Fix the cause
  first: a dead token needs the **human in the loop** to reconnect the account.
- Before retrying, look up the account's `errorMessage` (what the platform said,
  including any error code in it) on `https://publishq.com/<platform>-errors`,
  where `<platform>` is the account's `platform` in lowercase (`twitter-errors`
  for X), to see what it means and how to fix it. Search for that text, not
  `failure.title`.

Then retry that one account:

```bash
pq posts retry <postId> <accountId>
```

**How a post or an account is doing.**

```bash
pq posts analytics <postId>                  # totals, per account, and history
pq posts analytics <postId> <accountId>      # one account
pq accounts analytics <accountId>            # followers and history, last 30 days
pq accounts analytics <accountId> --from 2026-10-01T00:00:00Z --to 2026-11-01T00:00:00Z
```

On accounts, `subscribers` is the follower count on every platform.
`value - valueAtStart` is the change across the window. Every answer carries
`lastSyncedAt`, the moment PublishQ last read the numbers from the platform: tell
the user the figures are as of that time.

**A request was refused with a limit error.** `pq usage` shows the plan, the
billing cycle, and how much of each limit is used: posts this cycle, drafts,
accounts, workspaces, seats, storage and each account's daily posting limit. Tell
the user which limit was hit and when it resets (`cycle.end` for posts, the next
day for daily limits).

## Commands

| Command                                    | What it does                                       |
| ------------------------------------------ | -------------------------------------------------- |
| `pq login --no-wait`, then `pq login`      | Sign the user in through their browser             |
| `pq accounts list`                         | Connected accounts and their UUIDs                 |
| `pq accounts tiktok-creator-info <id>`     | TikTok's available privacy levels                  |
| `pq posts create`                          | Draft, schedule or publish                         |
| `pq posts list`                            | Drafted, queued and published posts                |
| `pq posts get <id>`                        | One post, and how it went per account              |
| `pq posts update <id>`                     | Change content or time before it fires             |
| `pq posts delete <id>`                     | Cancel a draft or scheduled post — **destructive** |
| `pq posts remove-account <id> <accountId>` | Drop one account, leave the rest of the post       |
| `pq posts list --status FAILED`            | Posts with at least one failed account             |
| `pq posts retry <id> <accountId>`          | Publish a failed account again                     |
| `pq posts analytics <id> [accountId]`      | Views, likes, comments and shares, with history    |
| `pq accounts analytics <id>`               | Followers and other account numbers, with history  |
| `pq media upload --file <path>`            | Upload once, attach by id                          |
| `pq media list`                            | Uploaded and generated media                       |
| `pq media folders`                         | Media folders and their file counts                |
| `pq media move <ids..> --folder <path>`    | File media into a folder                           |
| `pq workspaces list`                       | Workspaces, when one login holds several sets      |
| `pq workspaces move-accounts <id> <accountIds..>` | Move accounts into a workspace                |
| `pq workspaces remove-accounts <id> <accountIds..>` | Take accounts out of a workspace            |
| `pq workspaces delete <id>`                | Delete a workspace — **destructive**               |
| `pq usage`                                 | Plan limits and how much of each is used           |

`--pretty` indents the JSON. `publishq` and `pq` are the same binary.

`posts delete`, `media delete`, `media folders delete` and `workspaces delete`
destroy something, and `workspaces move-accounts` and `workspaces remove-accounts`
change where the user's accounts live: ask the **human in the loop** first, every
time. Deleting a
workspace keeps its accounts connected, in no workspace.

An account belongs to one workspace, so `workspaces move-accounts` takes each
account out of the workspace it was in.
