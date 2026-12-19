# Post to all my platforms

Publish one post to every connected account (or the ones the user picks), with text that fits each
platform. Check it with `--dry-run` before it is created.

## Steps

1. **Collect the post.** Text, an optional link, media (local files or public https URLs), and when:
   now, at a time, into the queue, or as a draft. Ask only for what is missing.
2. **Find the accounts.** `ampost accounts list --json`. Leave out accounts whose `health.canPost` is
   false, tell the user why (`health.issues[].message`), and offer
   [reconnect-accounts](reconnect-accounts.md). With more than one platform set
   (`ampost platform-sets list --json`), ask which ones to post to and add `--platform-set <id>`.
3. **Check the post.** Run it with `--dry-run --json`:

   ```sh
   ampost post "We just shipped dark mode. Try it today: https://example.com/changelog" \
     -p threads,bluesky,instagram,facebook -m ./dark-mode.png --alt-text "The app in dark mode" \
     --dry-run --json
   ```

   Exit code 6 means the post does not fit somewhere: show each error in `errors` and
   `targets[].errors` with its platform. Fix what you can (shorter text, media count) and check again.
   Show `warnings` and `mediaConversion` (what Ampost will convert); they do not block the post.
4. **Adapt per platform when needed.** If the text is too long for one platform, or a platform needs
   an option (YouTube `madeForKids`, an Instagram Reel, a Pinterest board), add
   `-o <platform>.text="..."` and `-o <platform>.<option>=<value>` to the command, e.g.
   `-o x.text="..." -o youtube.madeForKids=false`. Rewrite a shortened text, do not cut it mid-sentence.
   Platforms that need media (Instagram, Pinterest, YouTube) are left out of a text-only post: say so.
5. **Confirm.** Show a short preview per platform: account, text, media, and when it publishes.
6. **Create.** The same command without `--dry-run`, with `--idempotency-key <new UUID>`, and:
   nothing more to publish now (add `--wait` to wait for the links), `--schedule <ISO 8601 with an
   offset>`, `--queue` or `--draft`.
7. **Report.** For each `platformPosts` entry give the platform, the status and `publishedUrl`.
   `processing` means the platform is still processing a video: check with `ampost posts get <id>
   --json` in a minute. For `failed`, show `error.message`. Ampost retries retryable failures on its
   own (`pending` with `nextAttemptAt`); after the user fixes the cause,
   `ampost posts retry <id> --wait --json` publishes the failed accounts again.

## Edge cases

- **Two accounts on one platform** (two Instagram brands): they are in different platform sets. Pass
  `--platform-set` once per set.
- **Links:** `--link` is dropped where the platform has no link support. A URL in the text stays text.
- **First comment:** `--first-comment` posts a reply right after the post where the platform supports
  it (X, Threads, Bluesky and others; the dry run says where it does not).
- **Pinterest:** a Pin goes to the account's default board. Without one the post fails; the user
  picks it in the dashboard, or see [reconnect-accounts](reconnect-accounts.md).
- **X** is on every plan and metered in X units; on Free the user confirms their email first (until
  then the X result fails with `PLAN_REQUIRED`, and connecting X with `UPGRADE_REQUIRED`). Post to
  the other platforms and tell the user to confirm their email.
