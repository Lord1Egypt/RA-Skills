# Ghost Publishing Pro — Execution Gates

These are the mandatory pre-execution gates for Ghost Publishing Pro, moved here unchanged from SKILL.md in v2.7.0 so the top of SKILL.md can lead with the Library Prompt and the 5-step walkthrough. They are still mandatory. SKILL.md keeps a plain-language summary of every gate under "Safety Rules (always apply)", and every gate id below is referenced by name from SKILL.md and the workflow files.

```xml
<skill_gates version="1.0" mode="mandatory_pre_execution" evaluation="sequential" on_violation="stop_and_report">

  <gate id="credentials_check" priority="1" severity="hard" scope="session_start">
    <condition>About to make any Ghost API call</condition>
    <question>Have I confirmed ~/.openclaw/credentials/ghost-admin.json exists and contains both `url` and `key` fields?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Read the credentials file first. If missing, run Credentials Setup. Do not attempt any API call without confirmed credentials.</fail_action>
  </gate>

  <gate id="fetch_before_put" priority="2" severity="hard" scope="pre_update">
    <condition>About to PUT (update) any post</condition>
    <question>Have I fetched the current post this session and captured its `updated_at` value?</question>
    <pass_action>Proceed with PUT including `updated_at`.</pass_action>
    <fail_action>Stop. Fetch the post first. A PUT without `updated_at` returns 409. No exceptions.</fail_action>
  </gate>

  <gate id="publish_email_atomic" priority="3" severity="hard" scope="pre_publish">
    <condition>About to publish a post that should go to subscribers</condition>
    <question>Does the publishing call carry `?newsletter={slug}&amp;email_segment={segment}` as URL query parameters, and has the user approved this send?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Put `newsletter` and `email_segment` on the query string of the call that sets `"status": "published"` (query params are the documented and production-verified route). Email fires only on the draft → published transition. If the post is already published and has never been emailed, use Workflow 18 (send newsletter for an already-published post). Never send without explicit approval. A send is irreversible and reaches every member in the segment.</fail_action>
  </gate>

  <gate id="youtube_native_embed" priority="3" severity="hard" scope="pre_publish">
    <condition>Post contains a YouTube (or any video) embed</condition>
    <question>Is the video a native Lexical `embed` card, not a raw iframe inside an HTML card?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Email clients strip iframes but keep their wrapper, leaving a blank 16:9 gap and NO link to the video (production failure 2026-10-13, repeated 2026-10-15). Replace with a Lexical embed node: {"type":"embed","version":1,"url":"https://www.youtube.com/watch?v={VIDEO_ID}","embedType":"video","html":<YouTube oEmbed html>,"metadata":<oEmbed JSON>,"caption":""}. Get html/metadata from https://www.youtube.com/oembed?url=...&amp;format=json. Ghost renders it responsive on web and as a linked thumbnail with play button in email. Never use the padding-top wrapper.</fail_action>
  </gate>

  <gate id="newsletter_send_confirmation" priority="3" severity="hard" scope="pre_publish">
    <condition>About to make any call that sends a newsletter email (publish with `newsletter`/`email_segment`, or Workflow 18)</condition>
    <question>Have I told the user which newsletter, which segment, and the approximate recipient count, and received an explicit yes for this specific send?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. State the post title, newsletter slug, segment, and approximate recipient count (from the members count for that segment), then wait for an explicit yes. A send cannot be recalled.</fail_action>
  </gate>

  <gate id="delete_confirmation" priority="3" severity="hard" scope="pre_delete">
    <condition>About to delete a post, page, or tag</condition>
    <question>Has the user confirmed the exact ID and title (or tag name) and explicitly approved deletion?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Show the ID and title, offer unpublishing (set status to draft) as the reversible alternative, and wait for an explicit yes. Deletion cannot be undone.</fail_action>
  </gate>

  <gate id="automation_opt_in" priority="4" severity="hard" scope="pre_automation">
    <condition>About to create a cron job, scheduled task, or webhook (Workflows 9 and 11)</condition>
    <question>Did the user explicitly ask for this automation and approve its schedule, target, and what it will do?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. Automations are opt-in. Describe exactly what would be created and wait for approval. Never create one on your own initiative.</fail_action>
  </gate>

  <gate id="bulk_write_approval" priority="4" severity="hard" scope="pre_bulk">
    <condition>About to run any bulk operation (batch update, batch tag, batch excerpt, migration import)</condition>
    <question>Has the user explicitly approved this bulk operation — scope, post count, and what will change?</question>
    <pass_action>Proceed.</pass_action>
    <fail_action>Stop. State the scope (how many posts, what changes), and wait for explicit approval. Bulk writes are irreversible without manual rollback.</fail_action>
  </gate>

  <gate id="settings_wall" priority="5" severity="soft" scope="pre_settings">
    <condition>About to write to Ghost site settings, code injection, redirects, or staff</condition>
    <question>Does the task require owner-level access that integration tokens cannot provide?</question>
    <pass_action>Stop. This operation is a Ghost platform limitation — outside the scope of this skill. Flag it to the user: this endpoint returns 403 for integration tokens by design and cannot be automated via the Admin API.</pass_action>
    <fail_action>Do not attempt. Do not suggest browser fallback. State the platform limitation clearly and stop.</fail_action>
  </gate>

  <gate id="image_upload_method" priority="6" severity="soft" scope="pre_image">
    <condition>About to upload an image to Ghost via the /images/upload/ endpoint</condition>
    <question>Am I using curl multipart or Python requests with multipart/form-data for this upload call?</question>
    <pass_action>Proceed. curl multipart (-F file=@... -F purpose=image) to /images/upload/ works correctly on current tooling (verified: macOS, curl 8.7.1, zsh, HTTP 201). All other API calls (posts, tags, analytics) use curl or Node.js as normal.</pass_action>
    <fail_action>Use curl multipart or Python requests for the image upload, whichever fits the rest of the workflow. The prior claim that curl "silently fails on macOS zsh" for this endpoint was wrong and is retracted. If a real failure is hit on a specific OS/curl version, log the exact version and error before treating it as a platform limitation. Browser fetch is blocked by CORS.</fail_action>
  </gate>

</skill_gates>
```
