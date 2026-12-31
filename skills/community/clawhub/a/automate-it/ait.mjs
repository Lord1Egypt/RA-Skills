#!/usr/bin/env node
// ait — Automate It CLI for AI agents.
//
// Zero-dependency ESM script (Node 18+ or Bun). Speaks the Model Context
// Protocol (StreamableHTTP, stateless) to Automate It's public MCP server,
// authenticating with an API key (ak_*) or with the sign-in `ait login` saved.
// Every command goes through MCP, except that `ait run` reads the event feed
// over REST (see readEventFeed), and `ait login` / `ait logout` talk to the
// API's OAuth server.
//
// The command surface is a closed set: every tool the workspace MCP server
// exposes has exactly one named command here, and there is no generic
// passthrough. Adding a tool to the server means adding its command here —
// that's deliberate, so the skill's capabilities can be read off its docs.
// `ait ask` is the one composite command: it uploads files through
// get_upload_url and creates the question task through create_task.
// Scopes and workspace role still bound what runs, enforced server-side, and
// tools that destroy data additionally require an explicit --yes.
//
// Tool output is printed verbatim on stdout; errors go to stderr as
// {"error": "..."} with exit code 1.
//
// `ait run` is the one long-running command: it reads the task event feed and
// starts a command of the user's choice for each event (see runRunner).

import { pathToFileURL } from "node:url";
import { chmodSync, mkdirSync, readFileSync, realpathSync, renameSync, statSync, unlinkSync, writeFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { spawn, spawnSync } from "node:child_process";
import { createHash, randomBytes, randomUUID } from "node:crypto";
import { createServer } from "node:http";
import { homedir, hostname } from "node:os";
import { basename, dirname, extname, join } from "node:path";

const DEFAULT_API_URL = "https://api.automate.it.com";
const REQUEST_TIMEOUT_MS = 120_000;
/**
 * The server downloads an imported file for up to 3 minutes, then processes it in the same request.
 * Node's fetch gives up waiting for response headers after 5 minutes whatever the signal says, so
 * that is the longest this can usefully wait.
 */
const IMPORT_TIMEOUT_MS = 5 * 60_000;
const PUBLISH_MODES = ["immediate", "scheduled", "manual"];

export const USAGE = `ait — Automate It CLI for AI agents

Environment:
  AUTOMATE_IT_API_KEY    API key (ak_*), created in Profile → API keys. When it
                         is set it is used, whether or not you are signed in.
  AUTOMATE_IT_API_URL    API base URL (default: ${DEFAULT_API_URL}). Must be
                         https:// — plain http:// is only allowed for
                         localhost, 127.0.0.1, or [::1] (local dev).
  AUTOMATE_IT_WORKSPACE  Default workspace id (else pass --workspace, else
                         auto-resolved when there is exactly one workspace)

Signing in (your own computer; for an agent that should reach only some
workspaces, use a limited API key instead):
  ait login [--no-browser] [--allow-approvals]
                                       Sign in through the browser, for every
                                       workspace you belong to. --no-browser
                                       signs in from another device (automatic
                                       over SSH). ait then acts for you, marked
                                       as an agent ("ait on MacBook Pro").
                                       task approve, reject, unapprove, publish
                                       and schedule, --no-review, and
                                       changing when a task publishes with
                                       task update, are refused unless you
                                       signed in with --allow-approvals.
  ait logout                           Revoke the sign-in and delete it from
                                       this computer
  Everything below that speaks of "this key" means this sign-in when signed in.

Destructive commands (task delete, task delete-content, task clear-content,
automation delete, folders delete, skills delete) permanently remove data and
refuse to run without --yes. Only pass it when the operator asked for that
deletion by name.

Discovery:
  ait workspaces                       List workspaces you can access,
                                       each with its memory entries, agent
                                       runner (agentRunner) and effort
                                       (agentEffort; null = default)
  ait whoami                           Show the user ait acts as, what it is
                                       using (credential: "api key" or "ait
                                       login"), and the key or sign-in its
                                       actions are marked with (apiKey: id and
                                       name)
  ait integrations                     Platforms connected for publishing

Asking a person (one command, returns at once):
  ait ask --title <t> --question <text> --pick <option> --why <text>
      --option <text> [--option <text> ...] [--on-yes <text>]
      [--media <file> ...] [--context '<json object>']
      Creates a review-only task in review holding one card. --title is its
      heading: a few words naming the decision (at most 120 characters).
      The body is the question, the options considered, your pick with its
      reason, and what you will do on a yes, in that order; background goes
      in --question or --why, which take Markdown. Each --media file (at most 10, no two
      with the same filename) is uploaded, attached to that card and
      embedded in its body.
      --context is stored on the task, so you can find your place again
      later with task get. Prints taskId, status and url; it does not
      wait for the answer. The person approves (yes), rejects with a
      comment (no), or just comments. Read it with:
      ait events --wait 25 --mine (task.published = yes, task.rejected =
      no, task.commented = a comment, still in review). Reply on the task
      with ait task comment — the reviewer is notified that you replied.
      Repeat --option for each option (at least two; --pick must be one).

Tasks (the review-gate loop):
  ait task create --title <t>          Create a task
      --platforms x,linkedin,...       Required: at least one destination
                                       (unless --review-only)
      [--instructions <text>]
      [--publish-mode manual|immediate|scheduled] [--publish-at <ISO date>]
      Omitted --publish-mode falls back to the workspace's default publish
      mode; scheduled without --publish-at auto-schedules at approval.
      [--no-review] [--claim] [--skills <names or ids>] [--assign <userId|me>]
      --claim creates the task already claimed (status "working") so the
      built-in worker never picks it up — use it when YOU will generate the
      content, then: task add-content → task complete.
      --skills accepts skill names or ids (see \`ait skills list\`). Omit it
      to attach the workspace's default skills; --skills "" attaches none.
      --assign gives the task to a workspace member; the built-in worker
      skips assigned tasks and the assignee works them.
      [--review-only]                  The task's output is the reviewer's
      decision (approve/reject + comment), not a post: it takes no
      --platforms and publishes to the workspace's decision feed. Make the
      decision one "card" (title + Markdown body) with its images/videos
      attached to it and embedded by filename: ![](frame.png) for an image,
      [label](clip.mp4) in its own paragraph for a video, which plays
      there. A "media" item (images/videos, each
      with an optional "caption") is for a pure gallery. Omit destinations.
      Approving publishes it within about a minute and it ends at "published";
      rejecting sends it back to "todo", assigned to you. Wait for the
      answer with: ait events --wait 60 --mine (task.published = yes,
      task.rejected = no, task.commented = a comment, still in review).
  ait task submit --title <t> --body <text>
      [--type <contentType>] [--media '<json array>'] [same flags as create]
      [--link-url <url>] [--link-action learn_more|book|order|buy|sign_up]
      [--topic <topic>] [--ai-disclosed] [--destinations x,...]
      One-shot: creates the task WITH finished content — it skips todo/working
      and lands directly in the human review queue. Without --assign it is
      assigned to you and owned by this API key: a rejection comes back to
      this key alone (events --mine, ait run), never to the built-in worker.
      --items '<json array>'           Several items instead of the single-post
                                       flags, each as in task add-content. A
                                       review-only submit is one card that
                                       embeds its media by filename:
                                       --review-only --items '[{"contentType":
                                       "card","title":"Claim","body":"...
                                       ![Frame 1](frame.png)","media":[{"type":
                                       "image","fileId":"<id>"}]}]'
  ait task list [--status <s>] [--mine] [--limit <n>] [--offset <n>]
      [--platform <p>] [--automation <automationId>]
      [--publish-after <ISO date>] [--publish-before <ISO date>]
      One compact row per task (id, title, status, publish timing, platforms,
      automationId, summary, url) — no instructions, content, or logs.
      --mine filters to tasks assigned to you (find your agent's work with
      --mine --status todo). --platform matches an entry of the task's
      platforms (x, linkedin, rss:news). --publish-after/--publish-before
      window on the scheduled publish time.
                                       Statuses: todo working review approved
                                       publishing published publish_failed
                                       deleted failed
  ait task find [same flags as task list]
      The same rows as task list. In a chat client, list_tasks also shows the
      list to the user and find_tasks shows nothing; from this CLI they match.
  ait task get <taskId>                Full task detail, incl. reviewer comments
      [--types x,article]              and the memory entries to apply (no run
      [--body-preview <n>]             logs). --types returns only those content
                                       types' items; --body-preview cuts each
                                       body to its first n characters.
  ait task logs <taskId> [--max-chars <n>]
                                       The end of the task's last agent run
                                       log (default 4000 characters, max 50000)
  ait task update <taskId>             Patch task fields (admin keys)
      [--title <t>] [--instructions <text>] [--platforms x,linkedin,...]
      [--publish-mode manual|immediate|scheduled] [--publish-at <ISO date>]
      [--clear-publish-at] [--review] [--no-review]
      [--skills <names or ids>]
                                       Only provided flags are changed.
                                       --skills replaces the task's own skills;
                                       --skills "" detaches them. A task made by
                                       an automation still gets the
                                       automation's skills.
                                       --review turns the gate back on;
                                       --clear-publish-at drops a scheduled time
                                       (the task does not need to be approved).
  ait task links <taskId>              Published post URLs for a task
  ait task claim-next                  Atomically claim the oldest todo task;
                                       returns it with its memory entries.
                                       Skips tasks another of your API keys
                                       owns (one key is one agent)
  ait task claim <taskId>              Claim a specific todo task (also moves
                                       one another of your keys owns)
  ait task add-content <taskId>        Add generated content to a claimed task
      [--body <text>] [--type <contentType>] [--title <t>]
      [--media '<json array>'] [--sort-order <n>]
      [--destinations rss:news,ghost]  Where this item publishes. Omitted,
                                       it comes from the task's platforms.
      [--link-url <url>] [--link-action learn_more|book|order|buy|sign_up]
      --link-url is where the post sends readers; Google Business Profile
      publishes it as the post's button, which --link-action names (default
      learn_more = "Learn more"). Set it to the page the post is about — the
      blog article it summarizes, a product, booking, or signup page.
      [--topic <topic>]                Threads only: the post's one topic.
                                       Threads has no hashtags — set the
                                       topic here (no #, 1-50 chars, no . or
                                       &), never as a #tag in the body.
                                       First post of a thread only.
      [--ai-disclosed]                 Declare this item's media as
                                       AI-generated even though the workspace
                                       didn't generate it (e.g. an upload from
                                       an outside tool). Media generated in
                                       this workspace is disclosed
                                       automatically — only needed for
                                       outside-generated uploads.
      --media items are [{"type":"image|video|audio|document","fileId":"<id>"}]
      — get a fileId from "ait upload-url"; URLs are not accepted.
      --items '<json array>'           Several posts in ONE call: each entry
                                       has the single-post fields (body, type
                                       as contentType, title, media, sortOrder,
                                       destinations, linkUrl, linkAction,
                                       topicTag, aiDisclosed). A
                                       thread is one call with
                                       sortOrder 0, 1, 2...; all-or-nothing —
                                       a bad item means nothing is added and
                                       the error names it by index. Items that
                                       omit sortOrder are numbered by position
                                       within their contentType. Not combined
                                       with the single-post flags.
      For --type youtube, an image in --media alongside the video becomes the
      video's custom thumbnail (match the video's shape: 16:9, or 9:16 for a
      Short). Any image format works; it is converted if YouTube won't take it.
  ait task update-content <taskId> <contentItemId>
      [--body <text>] [--title <t>] [--media '<json array>']
      [--replace <old text> --with <new text>] [--edits '<json array>']
      [--link-url <url>] [--link-action learn_more|book|order|buy|sign_up]
      [--clear-link] [--topic <topic>] [--clear-topic]
      [--ai-disclosed | --ai-disclosed=false] [--destinations x,...]
                                       Rewrite a content item in place.
                                       --replace/--with changes one passage of
                                       the body without resending the rest;
                                       --edits takes several as
                                       [{"oldText":"...","newText":"..."}],
                                       applied in order. Each old text must
                                       match the body exactly once, or nothing
                                       changes. Not combined with --body.
                                       Omit --media to leave attachments;
                                       --media '[]' clears them. --clear-link
                                       removes the item's link and button;
                                       --clear-topic removes a Threads topic.
                                       --ai-disclosed declares the item's
                                       media as AI-generated even though the
                                       workspace didn't generate it;
                                       --ai-disclosed=false retracts a wrong
                                       declaration (it never suppresses a
                                       disclosure provenance already found).
  ait task delete-content <taskId> <contentItemId> --yes
  ait task clear-content <taskId> --yes
                                       Remove every content item from a task
  ait task complete <taskId>           Finish work (status → review/approved)
  ait task comment <taskId> --comment <text> [--file-ids <csv>]
                                       Leave a note for the human reviewer.
                                       --file-ids attaches workspace files
                                       (ids must belong to this workspace).
  ait task next-review                 Next task waiting for human review
  ait task approve <taskId>            Approve (reviewer/admin keys)
      [--tiktok '<json>']              Required for TikTok tasks: the operator's Post to
                                       TikTok visibility and interaction choices. Ask for
                                       them; never pick a privacy level yourself.
  ait task reject <taskId> [--comment <text>]
  ait task unapprove <taskId> [--comment <text>]
                                       Undo an approval: back to review, work
                                       kept. Use reject to have it redone.
  ait task publish <taskId> [--platforms a,b]
  ait task schedule <taskId> [<taskId> ...] --at <ISO date> | --auto | --clear
                                       Schedule an approved task to publish
                                       later; --auto picks the next open slot
                                       per the workspace's scheduling rules;
                                       --clear returns it to manual. Several
                                       taskIds are scheduled in ONE call, in
                                       order (each --auto takes the next slot).
  ait task schedule --tasks '<json array>'
                                       Several tasks, each with its own time:
                                       [{"taskId":"<id>","publishAt":"<ISO date>"
                                       | "auto" | null}]. One row comes back per
                                       entry; a failed entry carries its error
                                       and never blocks the others.
  ait task delete <taskId> --yes

Calendar:
  ait calendar [--start <ISO date>] [--end <ISO date>]
                                       What is scheduled, going out, or was
                                       published: automation runs, pending,
                                       scheduled and published posts, in time
                                       order. Default range: now to 7 days
                                       out; at most 90 days. Use it for "what
                                       goes out this week"; use task list for
                                       everything else.

Events (what people did to your tasks):
  ait events [--after <cursor>] [--wait <seconds>] [--mine]
                                       Approvals, rejections, comments,
                                       unapprovals and assignments, oldest
                                       first. Pass the cursor from the last
                                       read as --after; with none, the feed
                                       starts from now. --wait holds the call
                                       until an event arrives (25 seconds at
                                       most). --mine keeps only tasks this
                                       API key created or claimed, or that
                                       are assigned to you; task.rejected
                                       only when this key owns the task
                                       (task.agent names the owner).

Runner (start your own agent when a person acts on its tasks):
  ait run [flags] -- <command> [args...]
                                       Long-running. Reads the event feed and
                                       starts <command> once per event: the
                                       event JSON on stdin; AIT_EVENT_TYPE,
                                       AIT_EVENT_ID, AIT_TASK_ID, AIT_TASK_URL,
                                       AIT_WORKSPACE and AIT_TASK_STATE_DIR (a
                                       folder kept per task between events) in
                                       its environment, with the API key (or
                                       sign-in) passed through. Events this key caused are
                                       skipped. Events for one task run one at
                                       a time, in order. An event is done when
                                       the command exits 0; a failing command
                                       is tried 3 times, then the runner
                                       comments on the task and moves on.
      [--all]                          Every event in the workspace (default:
                                       only this key's tasks, as --mine)
      [--concurrency <n>]              Tasks run at the same time (default 1)
      [--timeout <minutes>]            Stop a command that runs longer; counts
                                       as a failure (default: no limit)
      [--grace <seconds>]              How long a stopped command gets between
                                       SIGTERM and SIGKILL (default 30)
      [--state <path>]                 Progress file (default
                                       ~/.config/automate-it/run/<workspace>.json).
                                       Unfinished events run again after a
                                       restart; one runner per state file.

Skills (workspace voice, formatting rules, bundled reference files):
  ait skills list                      id, name, description, isDefault for
                                       each skill
  ait skills get <skillId>             Full instructions, memory entries,
                                       bundled file ids
  ait skills create --name <n>         [--description <text>]
      [--instructions <text>] [--file-ids <csv>] [--folder-ids <csv>]
      [--default]                      --default attaches the skill to every
                                       new task and automation created
                                       without --skills
                                       Instructions capped at 24,000 characters;
                                       name must be unique in the workspace
  ait skills update <skillId>          [--name <n>] [--description <text>]
      [--instructions <text>] [--file-ids <csv>] [--folder-ids <csv>]
      [--default | --default=false]    Existing tasks and automations keep
                                       their skills either way
                                       Only provided fields are changed
  ait skills delete <skillId> --yes    Fails if an automation or active task
                                       still references the skill

Automations:
  ait automation create --name <n>     [--instructions <text>]
      --platforms x,... [--schedule <json>] [--no-review]
      [--skills <names or ids>]        --platforms is required. Omit
                                       --skills for the workspace's default
                                       skills; --skills "" attaches none
  ait automation list                  pausedForReview is true while an
                                       automation has paused itself because
                                       pendingReviewCount posts await review;
                                       reviewing one resumes it
  ait automation get <automationId>    Full detail, including memory entries
  ait automation update <automationId> [--name <n>] [--instructions <text>]
      [--platforms x,...] [--schedule <json>]
  ait automation delete <automationId> --yes
                                       Also deletes its unfinished tasks (to
                                       do, in progress, in review); approved
                                       and published tasks are kept
  ait automation run <automationId>    Trigger now; returns the spawned task
  ait automation pause <automationId>  Stops new tasks from being created;
                                       existing tasks still publish, Run Now
                                       still works
  ait automation resume <automationId> Resumes at the next slot; missed runs
                                       are not backfilled

Files:
  ait upload-url --filename <f> --mime-type <m>
                                       Presigned upload URL for media
  ait files upload-status <fileId>     After the PUT: pending, ready, or
                                       rejected with the reason
  ait files import <url> [--filename <f>] [--folder <folderId>]
                                       Copy the file at a download link into
                                       the workspace; returns its fileId
  ait files list [--search <s>] [--mime-type <m>] [--limit <n>]
  ait files download-url <fileId> [--expires-in <seconds>]
                                       Presigned URL — download it yourself
  ait files move <fileId> [--folder <folderId>]
                                       Move into a folder; omit --folder for
                                       the workspace root
  ait files copy <fileId> [--folder <folderId>]
                                       Duplicate the file (new file + object)

Folders:
  ait folders list [--parent <folderId>] [--root]
                                       --root lists top-level folders only
  ait folders create --name <n> [--parent <folderId>]
  ait folders rename <folderId> --name <n>
  ait folders delete <folderId> --yes  Also deletes every file and nested
                                       folder inside it

Composing posts:
  ait limits [--platform <p>]          Text limits for every platform, or one.
       [--text <draft>]                With --text, returns the draft's length
                                       under that platform's counting rule and
                                       whether it fits. Platforms count
                                       differently: X counts a URL as 23 and
                                       emoji as 2, Threads counts emoji as
                                       UTF-8 bytes, Bluesky counts graphemes.
  ait shorten <url> [--title <t>]      Shorten a link for a post

Webhooks:
  ait webhooks create <url> [--name <n>] [--access-token <token>]
                                       Send every task event in the workspace
                                       to <url>. Only add an address the
                                       operator asked for. Prints the signing
                                       secret: store it in the receiver's
                                       configuration, never in a reply. Needs a
                                       workspace admin's key with full access
                                       (every scope, or *). --access-token is
                                       for a receiver that checks a token instead
                                       of the signature

All workspace commands accept --workspace <id>.

Output: tool results may include a human-readable status line before the
JSON. Pass --json to print only the JSON value, pipable to jq.`;

export class CliError extends Error {}

/** A request that got no usable answer: the network, a timeout, or a server error. Worth retrying. */
export class RequestError extends CliError {}

/** A request the server refused, carrying the HTTP status for a caller that acts on it. */
export class HttpStatusError extends CliError {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

const BOOLEAN_FLAGS = new Set(["all", "no-review", "review", "claim", "mine", "clear", "clear-publish-at", "auto", "help", "yes", "root", "json", "clear-link", "clear-topic", "ai-disclosed", "default", "review-only", "no-browser", "allow-approvals"]);

// MCP tools that permanently remove data, keyed to what they destroy. Keyed by
// tool rather than by command so the gate lives next to the thing that does
// the damage — a second command routing to one of these inherits it.
const DESTRUCTIVE_TOOLS = new Map([
  ["delete_task", "delete the task and everything attached to it"],
  ["delete_content_item", "delete the content item"],
  ["clear_task_content", "remove every content item from the task"],
  ["delete_automation", "delete the automation and its unfinished tasks (to do, in progress, in review); approved and published tasks are kept"],
  ["delete_folder", "delete the folder and every file and folder inside it"],
  ["delete_skill", "delete the skill"],
]);

/** Destructive tools need an explicit --yes; nothing else is affected. */
function requireConfirmation(flags, toolName) {
  const effect = DESTRUCTIVE_TOOLS.get(toolName);
  if (!effect || flags.yes === true) return;
  throw new CliError(
    `Refusing to run without --yes: this would ${effect}. It cannot be undone — confirm with the operator, then re-run with --yes.`
  );
}

/**
 * Flags are last-one-wins; `lists` keeps every value of a flag in order, for
 * the flags a command takes more than once (ait ask --option/--media).
 */
export function parseArgs(argv) {
  const positional = [];
  const flags = {};
  const lists = {};
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (!arg.startsWith("--")) {
      positional.push(arg);
      continue;
    }
    let key = arg.slice(2);
    let value;
    const eq = key.indexOf("=");
    if (eq !== -1) {
      value = key.slice(eq + 1);
      key = key.slice(0, eq);
      if (BOOLEAN_FLAGS.has(key)) value = value !== "false";
    } else if (BOOLEAN_FLAGS.has(key)) {
      value = true;
    } else {
      value = argv[++i];
      if (value === undefined) throw new CliError(`Missing value for --${key}`);
    }
    flags[key] = value;
    (lists[key] ??= []).push(value);
  }
  return { positional, flags, lists };
}

function csv(value) {
  if (!value) return [];
  return String(value)
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

/** --topic as the Threads topicTag field it sets, when given. */
function topicArgs(flags) {
  return flags.topic !== undefined ? { topicTag: flags.topic } : {};
}

/** --link-url / --link-action as the content fields they set, when given. */
function linkArgs(flags) {
  return {
    ...(flags["link-url"] !== undefined ? { linkUrl: flags["link-url"] } : {}),
    ...(flags["link-action"] !== undefined ? { linkAction: flags["link-action"] } : {}),
  };
}

/** --ai-disclosed as the content field it sets, when given. */
function aiDisclosedArgs(flags) {
  return flags["ai-disclosed"] !== undefined ? { aiDisclosed: flags["ai-disclosed"] } : {};
}

function parseJsonFlag(value, flagName) {
  try {
    return JSON.parse(value);
  } catch {
    throw new CliError(`--${flagName} must be valid JSON`);
  }
}

// Tool results are text designed for agent consumption; some prefix JSON
// with a status line ("Successfully created task:\n{...}"). This pulls the
// first JSON value out of such text.
export function extractJson(text) {
  try {
    return JSON.parse(text);
  } catch {
    // fall through to bracket scan
  }
  const candidates = ["{", "["]
    .map((ch) => text.indexOf(ch))
    .filter((i) => i !== -1);
  if (candidates.length === 0) return null;
  try {
    return JSON.parse(text.slice(Math.min(...candidates)));
  } catch {
    return null;
  }
}

export function formatOutput(result, jsonOnly) {
  let output = typeof result === "string" ? result : JSON.stringify(result, null, 2);
  if (jsonOnly) {
    const extracted = extractJson(output);
    if (extracted !== null) output = JSON.stringify(extracted, null, 2);
  }
  return output;
}

function parseRpcResponse(contentType, text) {
  if (contentType.includes("text/event-stream")) {
    for (const line of text.split("\n")) {
      if (!line.startsWith("data:")) continue;
      let message;
      try {
        message = JSON.parse(line.slice(5).trim());
      } catch {
        continue;
      }
      if (message.result !== undefined || message.error !== undefined) return message;
    }
    throw new CliError("No JSON-RPC response found in MCP event stream");
  }
  try {
    return JSON.parse(text);
  } catch {
    throw new CliError(`Unparseable MCP response: ${text.slice(0, 200)}`);
  }
}

const LOCAL_HOSTNAMES = new Set(["localhost", "127.0.0.1", "[::1]"]);

function baseUrl(ctx) {
  const raw = (ctx.env.AUTOMATE_IT_API_URL || DEFAULT_API_URL).replace(/\/+$/, "");
  let url;
  try {
    url = new URL(raw);
  } catch {
    throw new CliError(`AUTOMATE_IT_API_URL is not a valid URL: "${raw}"`);
  }
  const isLocalHttp = url.protocol === "http:" && LOCAL_HOSTNAMES.has(url.hostname);
  if (url.protocol !== "https:" && !isLocalHttp) {
    throw new CliError(
      `AUTOMATE_IT_API_URL must use https:// (plain http:// is only allowed for localhost, ` +
        `127.0.0.1, or [::1]) to avoid sending the API key to a plaintext endpoint: "${raw}"`
    );
  }
  return raw;
}

/**
 * An abort signal for one request: the timeout, plus the caller's signal when
 * there is one. Built by hand because AbortSignal.any needs Node 20.
 */
function requestSignal(timeoutMs, signal) {
  const timeout = AbortSignal.timeout(timeoutMs);
  if (!signal) return { signal: timeout, done: () => {} };
  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal.aborted) abort();
  signal.addEventListener("abort", abort);
  timeout.addEventListener("abort", abort);
  return {
    signal: controller.signal,
    done: () => {
      signal.removeEventListener("abort", abort);
      timeout.removeEventListener("abort", abort);
    },
  };
}

// --- Signing in --------------------------------------------------------------
//
// `ait login` signs a person in through the API's own OAuth server, as a
// public client: there is no secret in this file. The sign-in is kept in one
// file per API URL. An API key in the environment always wins over it.

/**
 * The OAuth application named "ait" in each of Automate It's Clerk instances,
 * by sign-in server. The ids are public. The API knows them too
 * (AIT_CLIENT_IDS in backend/src/shared/services/cli-sign-ins.ts).
 */
const CLIENT_IDS = {
  "https://clerk.automate.it.com": "P3SzAGqP7ohuV3NF",
  "https://striking-seal-6.clerk.accounts.dev": "tElmHrxUmtW7RL4m",
};
/** Tells the API which computer a sign-in is on, since every computer uses the same application. */
const COMPUTER_HEADER = "X-Ait-Computer";

const LOGIN_SCOPES = "openid profile email offline_access";
const DEVICE_GRANT = "urn:ietf:params:oauth:grant-type:device_code";
const AUTH_TIMEOUT_MS = 30_000;
/** Refresh an access token this long before it runs out. */
const REFRESH_EARLY_MS = 5 * 60_000;

/** Defaults for the delays in signing in; tests pass shorter ones. */
const LOGIN_TIMING = {
  /** How long to wait for the browser to come back. */
  callbackMs: 5 * 60_000,
  /** Length of one second of the server's device polling interval. */
  secondMs: 1_000,
};

function configDir(env) {
  return join(env.XDG_CONFIG_HOME || join(env.HOME || homedir(), ".config"), "automate-it");
}

/** The sign-in file for the API URL in use. The hash keeps two URLs on one host apart. */
function signInPath(ctx) {
  const url = new URL(baseUrl(ctx));
  const hash = createHash("sha256").update(url.href.replace(/\/+$/, "")).digest("hex").slice(0, 12);
  return join(configDir(ctx.env), "auth", `${url.host.replace(/[^\w.-]/g, "_")}-${hash}.json`);
}

/** The saved sign-in, or null. One without a refreshToken has ended; its computerId is kept for the next login. */
function readSignIn(path) {
  let text;
  try {
    text = readFileSync(path, "utf8");
  } catch (err) {
    if (err?.code === "ENOENT") return null;
    throw new CliError(`Could not read the saved sign-in ${path}: ${err?.message || err}`);
  }
  try {
    const signIn = JSON.parse(text);
    if (signIn && typeof signIn === "object") return signIn;
  } catch (err) {
    if (!(err instanceof SyntaxError)) throw err; // Reported below, without the content.
  }
  throw new CliError(`The saved sign-in ${path} is damaged. Delete it, then run: ait login`);
}

/** Create the folder only the user can open. chmod as well, since an existing folder keeps its mode. */
function makePrivateDir(dir) {
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  chmodSync(dir, 0o700);
}

/** Write the sign-in whole, through a rename, readable by the user alone from its first byte. */
function writeSignIn(path, signIn) {
  makePrivateDir(dirname(path));
  const tmp = `${path}.${randomBytes(6).toString("hex")}.tmp`;
  writeFileSync(tmp, `${JSON.stringify(signIn, null, 2)}\n`, { mode: 0o600, flag: "wx" });
  renameSync(tmp, path);
}

function removeFile(path) {
  try {
    unlinkSync(path);
  } catch (err) {
    unlessMissing(err);
  }
}

/** For a file another process may have removed first: that is fine, and any other failure is not. */
function unlessMissing(err) {
  if (err?.code !== "ENOENT") throw err;
}

/** Locks this process holds now, to tell them from one an earlier process with the same pid left behind. */
const heldLocks = new Set();
const LOCK_WAIT_MS = 60_000;
const LOCK_MAX_AGE_MS = 10 * 60_000;

/** Whether the process that wrote a lock is gone. A pid only means something on the computer it is from. */
function lockIsStale(lockPath, text) {
  let age;
  try {
    age = Date.now() - statSync(lockPath).mtimeMs;
  } catch (err) {
    unlessMissing(err);
    return false; // Released in the meantime.
  }
  if (age > LOCK_MAX_AGE_MS) return true;
  const [pid, host] = text.split(" ");
  if (host !== hostname()) return false;
  if (Number(pid) === process.pid) return !heldLocks.has(text);
  return Number(pid) > 0 && !pidAlive(Number(pid));
}

/**
 * Remove a stale lock. Only the holder of `<lock>.break` may, after reading the
 * lock again: otherwise a process that saw the stale lock a moment ago could
 * remove the fresh one another process has just taken.
 */
function breakStaleLock(lockPath, staleText) {
  const breaker = `${lockPath}.break`;
  try {
    writeFileSync(breaker, "", { flag: "wx" });
  } catch (err) {
    if (err?.code !== "EEXIST") throw err;
    try {
      if (Date.now() - statSync(breaker).mtimeMs > 10_000) unlinkSync(breaker);
    } catch (err) {
      unlessMissing(err);
    }
    return;
  }
  try {
    if (readFileSync(lockPath, "utf8") === staleText) unlinkSync(lockPath);
  } catch (err) {
    unlessMissing(err);
  } finally {
    removeFile(breaker);
  }
}

/**
 * Run `fn` as the only `ait`, in any process, working on this sign-in file. A
 * refresh token works once, and using one twice ends the sign-in, so every
 * refresh reads the file again in here first.
 */
async function withSignInLock(path, fn) {
  const lockPath = `${path}.lock`;
  const mine = `${process.pid} ${hostname()} ${randomBytes(8).toString("hex")}`;
  makePrivateDir(dirname(path));
  const deadline = Date.now() + LOCK_WAIT_MS;
  heldLocks.add(mine);
  try {
    for (;;) {
      try {
        writeFileSync(lockPath, mine, { flag: "wx", mode: 0o600 });
        break;
      } catch (err) {
        if (err?.code !== "EEXIST") throw err;
      }
      let holder = null;
      try {
        holder = readFileSync(lockPath, "utf8");
      } catch (err) {
        unlessMissing(err);
        continue; // Released between the two calls; try again.
      }
      if (lockIsStale(lockPath, holder)) breakStaleLock(lockPath, holder);
      if (Date.now() > deadline) {
        throw new RequestError(`Another ait has been using the saved sign-in for too long. If none is running, delete ${lockPath}`);
      }
      await sleep(25 + Math.random() * 50);
    }
    try {
      return await fn();
    } finally {
      try {
        if (readFileSync(lockPath, "utf8") === mine) unlinkSync(lockPath);
      } catch (err) {
        unlessMissing(err);
      }
    }
  } finally {
    heldLocks.delete(mine);
  }
}

/** An OAuth endpoint's refusal, with its error code. Never carries what was sent. */
class OAuthError extends CliError {
  constructor(what, status, body) {
    const code = typeof body?.error === "string" ? body.error : body?.errors?.[0]?.code;
    const detail = body?.error_description ?? body?.errors?.[0]?.long_message ?? body?.errors?.[0]?.message;
    super(`${what} was refused (HTTP ${status}${code ? `, ${code}` : ""})${typeof detail === "string" ? `: ${detail}` : ""}`);
    this.code = code;
  }
}

/** One JSON request to the API or its sign-in server. A failure worth retrying is a RequestError. */
async function authRequest(ctx, what, url, init = {}) {
  let res;
  let text;
  try {
    res = await ctx.fetchFn(url, { ...init, signal: AbortSignal.timeout(AUTH_TIMEOUT_MS) });
    text = await res.text();
  } catch (err) {
    throw new RequestError(`${what} failed: ${err?.message || err}`);
  }
  if (res.status >= 500 || res.status === 429) throw new RequestError(`${what} failed: HTTP ${res.status}`);
  let body = null;
  try {
    body = JSON.parse(text);
  } catch (err) {
    // Some answers have no body; a missing field is reported by the caller.
    if (!(err instanceof SyntaxError)) throw err;
  }
  if (!res.ok) throw new OAuthError(what, res.status, body);
  return body;
}

function postForm(ctx, what, url, fields) {
  return authRequest(ctx, what, url, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "application/json" },
    body: new URLSearchParams(fields).toString(),
  });
}

/** The parts of a token response to save. */
function tokenFields(tokens) {
  if (typeof tokens?.access_token !== "string" || typeof tokens?.refresh_token !== "string") {
    throw new RequestError("The sign-in server's answer had no tokens in it");
  }
  const lifetime = Number(tokens.expires_in) > 0 ? Number(tokens.expires_in) : 3600;
  return {
    accessToken: tokens.access_token,
    refreshToken: tokens.refresh_token,
    expiresAt: Date.now() + lifetime * 1000,
  };
}

function signInEnded(ctx) {
  return new CliError(`Your sign-in to ${baseUrl(ctx)} has ended. Run: ait login`);
}

/**
 * Refresh the saved sign-in unless another process already has. `isStale`
 * looks at the file as it is once the lock is held. Only the server refusing
 * the refresh token ends a sign-in; any other failure leaves the file alone.
 */
async function refreshSignIn(ctx, isStale) {
  const path = signInPath(ctx);
  return withSignInLock(path, async () => {
    const signIn = readSignIn(path);
    if (!signIn?.refreshToken) throw signInEnded(ctx);
    if (!isStale(signIn)) return signIn;
    let tokens;
    try {
      tokens = await postForm(ctx, "Refreshing your sign-in", signIn.tokenEndpoint, {
        grant_type: "refresh_token",
        refresh_token: signIn.refreshToken,
        client_id: signIn.clientId,
      });
    } catch (err) {
      if (err instanceof OAuthError && ["invalid_grant", "invalid_client"].includes(err.code)) {
        const { accessToken, refreshToken, expiresAt, ...ended } = signIn;
        writeSignIn(path, ended);
        throw signInEnded(ctx);
      }
      throw err;
    }
    // A server that doesn't replace the refresh token leaves the old one valid.
    const renewed = { ...signIn, ...tokenFields({ refresh_token: signIn.refreshToken, ...tokens }) };
    writeSignIn(path, renewed);
    return renewed;
  });
}

/** What a request made with this sign-in carries. */
function signInHeaders(signIn) {
  return { Authorization: `Bearer ${signIn.accessToken}`, [COMPUTER_HEADER]: signIn.computerId };
}

/** The sign-in, with time left on its access token. */
async function currentSignIn(ctx) {
  const signIn = readSignIn(signInPath(ctx));
  if (!signIn?.refreshToken) throw signInEnded(ctx);
  const runningOut = (s) => s.expiresAt - Date.now() < REFRESH_EARLY_MS;
  if (!runningOut(signIn)) return signIn;
  try {
    return await refreshSignIn(ctx, runningOut);
  } catch (err) {
    // The token still works for a few minutes, and the next command tries again.
    if (err instanceof RequestError && signIn.expiresAt > Date.now()) return signIn;
    throw err;
  }
}

/**
 * What this command acts with: `{ apiKey }`, or `{ signIn }` when there is no
 * key. Throws when there is neither.
 */
function requireCredential(ctx) {
  const key = ctx.env.AUTOMATE_IT_API_KEY;
  if (key) return { apiKey: key };
  const signIn = readSignIn(signInPath(ctx));
  if (signIn?.refreshToken) return { signIn };
  if (signIn) throw signInEnded(ctx);
  throw new CliError(
    `Not signed in to ${baseUrl(ctx)}, and AUTOMATE_IT_API_KEY is not set. On your own computer, run: ait login. ` +
      "For an agent that should reach only some workspaces, ask the operator to create an API key in Automate It " +
      "(Profile → API keys) and load it from their runtime's secret store or a mode-600 env file — not an interactive shell export."
  );
}

/**
 * Send a request with the credential in use. `send(headers)` returns the status
 * and body. A signed-in request answered 401 was not carried out, so it is
 * sent once more with a refreshed token.
 */
async function withCredential(ctx, send) {
  const { apiKey } = requireCredential(ctx);
  if (apiKey) return send({ Authorization: `Bearer ${apiKey}` });
  const current = await currentSignIn(ctx);
  const first = await send(signInHeaders(current));
  if (first.res.status !== 401) return first;
  const renewed = await refreshSignIn(ctx, (signIn) => signIn.accessToken === current.accessToken);
  const second = await send(signInHeaders(renewed));
  if (second.res.status === 401) {
    throw new CliError(`${baseUrl(ctx)} did not accept your sign-in. Run: ait login`);
  }
  return second;
}

/** Commands that decide what goes out, which a person who signed in may not have meant to hand over. */
const APPROVAL_COMMANDS = new Set(["task approve", "task reject", "task unapprove", "task publish", "task schedule"]);

/** On an approved task, changing one of these publishes or schedules it with no further review. */
const PUBLISH_TIMING_FLAGS = ["publish-mode", "publish-at", "clear-publish-at"];

/** What in this command needs approvals allowed, or null. */
function approvalNeeded(command, flags) {
  if (APPROVAL_COMMANDS.has(command)) return `ait ${command}`;
  if (flags["no-review"] === true) return "--no-review";
  const timing = command === "task update" && PUBLISH_TIMING_FLAGS.find((flag) => flags[flag]);
  return timing ? `ait task update --${timing}` : null;
}

/** Signed in, these need `ait login --allow-approvals`. A key's own permissions decide instead. */
function requireApprovalsAllowed(ctx, command, flags) {
  const refused = approvalNeeded(command, flags);
  if (!refused) return;
  const { signIn } = requireCredential(ctx);
  if (!signIn || signIn.allowApprovals === true) return;
  throw new CliError(
    `Refusing ${refused}: this computer is signed in without permission to approve, reject, schedule or publish, or to skip review. ` +
      "A person does that in the app. To allow it here, the operator can run: ait login --allow-approvals"
  );
}

/** What people call this computer: its name on a Mac ("MacBook Pro"), else its host name. */
function computerName() {
  if (process.platform === "darwin") {
    const name = spawnSync("scutil", ["--get", "ComputerName"], { encoding: "utf8" }).stdout?.trim();
    if (name) return name;
  }
  return hostname().replace(/\.(local|lan|home)$/i, "") || "a computer";
}

/** Whether a browser opened here would be in front of the person. */
function hasBrowser(env) {
  if (env.SSH_CONNECTION || env.SSH_TTY) return false;
  return process.platform !== "linux" || Boolean(env.DISPLAY || env.WAYLAND_DISPLAY);
}

function openInBrowser(url) {
  const [command, ...args] =
    process.platform === "darwin"
      ? ["open", url]
      : process.platform === "win32"
        ? ["rundll32", "url.dll,FileProtocolHandler", url]
        : ["xdg-open", url];
  const child = spawn(command, args, { stdio: "ignore", detached: true });
  child.on("error", () => {}); // The address is printed too.
  child.unref();
}

/** An address the server named, checked to be one that tokens may be sent to. */
function secureUrl(value, name) {
  let url;
  try {
    url = new URL(value);
  } catch (err) {
    if (!(err instanceof TypeError)) throw err;
    throw new CliError(`The sign-in server's metadata has no usable ${name}`);
  }
  if (url.protocol !== "https:" && !(url.protocol === "http:" && LOCAL_HOSTNAMES.has(url.hostname))) {
    throw new CliError(`The sign-in server's ${name} is not https: ${value}`);
  }
  return value;
}

/** Find the sign-in server through the API's own metadata. */
async function discoverSignInServer(ctx) {
  const resource = await authRequest(ctx, "Finding the sign-in server", `${baseUrl(ctx)}/.well-known/oauth-protected-resource`);
  const issuer = secureUrl(resource?.authorization_servers?.[0], "address").replace(/\/+$/, "");
  const server = await authRequest(ctx, "Reading the sign-in server's metadata", `${issuer}/.well-known/oauth-authorization-server`);
  if (String(server?.issuer).replace(/\/+$/, "") !== issuer) {
    throw new CliError(`The sign-in server ${issuer} calls itself something else, so ait won't use it`);
  }
  for (const name of ["authorization_endpoint", "token_endpoint"]) secureUrl(server[name], name);
  for (const name of ["revocation_endpoint", "device_authorization_endpoint"]) {
    if (server[name] !== undefined) secureUrl(server[name], name);
  }
  return server;
}

/** Listen on any free port of 127.0.0.1, which the application allows for its callback. */
async function listenForCallback() {
  const server = createServer();
  await new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      server.off("error", reject);
      resolve();
    });
  });
  return server;
}

/** The authorization code in the address the browser was sent back to, or the reason there is none. */
function codeFromCallback(url, { state, issuer }) {
  const params = url.searchParams;
  if (params.get("state") !== state) {
    throw new CliError("Sign-in refused: the answer doesn't belong to this sign-in (its state doesn't match). Run ait login again.");
  }
  const iss = params.get("iss");
  if (iss && iss.replace(/\/+$/, "") !== issuer.replace(/\/+$/, "")) {
    throw new CliError("Sign-in refused: the answer came from a different sign-in server.");
  }
  if (params.get("error") === "access_denied") throw new CliError("Sign-in was refused in the browser.");
  if (params.get("error")) throw new CliError(`Sign-in failed: ${params.get("error_description") || params.get("error")}`);
  const code = params.get("code");
  if (!code) throw new CliError("Sign-in failed: the sign-in server sent no code. Run ait login again.");
  return code;
}

/** The Automate It logo: frontend/public/favicon.svg. */
const LOGO = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="40" height="40" aria-hidden="true"><defs><linearGradient id="brand" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#6D28D9"/><stop offset="0.55" stop-color="#A21CAF"/><stop offset="1" stop-color="#EC4899"/></linearGradient></defs><rect width="48" height="48" rx="10" ry="10" fill="url(#brand)"/><polygon points="30,6 16,27 23,27 18,42 34,21 26,21" fill="#ffffff"/></svg>`;

/**
 * The page the browser ends on: a headline over what to do next, beside the logo's bolt, which is
 * lit only when sign-in worked. Everything is inline, since the server stops once this is sent.
 * Colors and type come from frontend/theme (tokens.ts, marketing.ts).
 */
function callbackPage(headline, next, worked) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ait login · Automate It</title>
<link rel="icon" href="data:image/svg+xml,${encodeURIComponent(LOGO)}">
<style>
:root { color-scheme: light dark; --bg: #ffffff; --text: #111827; --unlit: #e5e7eb; --error: #dc2626; --next: linear-gradient(135deg, #6D28D9, #A21CAF 60%, #EC4899 130%); }
@media (prefers-color-scheme: dark) {
  :root { --bg: #0f0f0f; --text: #f9fafb; --unlit: #262626; --error: #f87171; --next: linear-gradient(135deg, #a78bfa, #EC4899); }
}
* { box-sizing: border-box; margin: 0; }
body { display: flex; flex-direction: column; min-height: 100vh; padding: 32px 64px; overflow-x: hidden; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
header { display: flex; align-items: center; gap: 12px; font-size: 20px; font-weight: 700; }
main { flex: 1; display: flex; align-items: center; justify-content: space-between; gap: 64px; width: 100%; max-width: 1200px; margin: 0 auto; padding: 48px 0; }
h1, main p { font-size: 48px; line-height: 58px; font-weight: 800; letter-spacing: -0.5px; text-wrap: balance; }
main p { background: var(--next); -webkit-background-clip: text; background-clip: text; color: transparent; }
.failed h1 { color: var(--error); }
.failed main p { background: none; color: inherit; }
.bolt { flex: none; height: min(60vh, 520px); fill: url(#brand); }
.failed .bolt { fill: var(--unlit); }
@media (max-width: 800px) {
  body { padding: 24px; }
  main { flex-direction: column-reverse; align-items: flex-start; justify-content: center; gap: 40px; }
  h1, main p { font-size: 36px; line-height: 44px; }
  .bolt { height: 160px; }
}
</style>
</head>
<body${worked ? "" : ' class="failed"'}>
<header>${LOGO}<span>Automate It</span></header>
<main>
<div><h1>${headline}</h1><p>${next}</p></div>
<svg class="bolt" viewBox="16 6 18 36" aria-hidden="true"><polygon points="30,6 16,27 23,27 18,42 34,21 26,21"/></svg>
</main>
</body>
</html>
`;
}

/** Wait for the browser to come back to the callback, and answer it with a page. */
function waitForCallback(server, expected, timeoutMs) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new CliError("Sign-in timed out: the browser never came back. Run ait login again, or ait login --no-browser to use another device.")),
      timeoutMs
    );
    server.on("request", (req, res) => {
      const url = new URL(req.url, "http://127.0.0.1");
      const answer = (status, html, done) => {
        // Once the page is delivered, or the browser has gone.
        if (done) res.once("close", done);
        res.writeHead(status, { "Content-Type": "text/html; charset=utf-8", Connection: "close" });
        res.end(html);
      };
      if (req.method !== "GET" || url.pathname !== "/callback") return answer(404, "Not found");
      clearTimeout(timer);
      try {
        const code = codeFromCallback(url, expected);
        answer(200, callbackPage("You can close this tab.", "Go back to the terminal.", true), () => resolve(code));
      } catch (err) {
        answer(400, callbackPage("Sign-in did not work.", "Go back to the terminal to see why.", false), () => reject(err));
      }
    });
  });
}

/** Sign in with the browser on this computer: the authorization code flow, with PKCE. */
async function browserLogin(ctx, server, clientId, io) {
  const callbackServer = await listenForCallback();
  try {
    const redirectUri = `http://127.0.0.1:${callbackServer.address().port}/callback`;
    const verifier = randomBytes(32).toString("base64url");
    const state = randomBytes(24).toString("base64url");
    const url = new URL(server.authorization_endpoint);
    for (const [name, value] of Object.entries({
      response_type: "code",
      client_id: clientId,
      redirect_uri: redirectUri,
      scope: LOGIN_SCOPES,
      state,
      code_challenge: createHash("sha256").update(verifier).digest("base64url"),
      code_challenge_method: "S256",
    })) {
      url.searchParams.set(name, value);
    }
    io.log(`Opening your browser to sign in. If it doesn't open, go to:\n\n${url.href}\n`);
    const answered = waitForCallback(callbackServer, { state, issuer: server.issuer }, io.timing.callbackMs);
    await Promise.all([answered, io.openBrowser(url.href)]);
    return await postForm(ctx, "Signing in", server.token_endpoint, {
      grant_type: "authorization_code",
      code: await answered,
      redirect_uri: redirectUri,
      client_id: clientId,
      code_verifier: verifier,
    });
  } finally {
    callbackServer.close();
    callbackServer.closeAllConnections?.();
  }
}

/** Sign in from another device: the person enters a short code there while this computer polls. */
async function deviceLogin(ctx, server, clientId, io) {
  if (!server.device_authorization_endpoint) {
    throw new CliError(`${server.issuer} has no way to sign in from another device. Run ait login on a computer with a browser, or use an API key.`);
  }
  const device = await postForm(ctx, "Starting the sign-in", server.device_authorization_endpoint, {
    client_id: clientId,
    scope: LOGIN_SCOPES,
  });
  if (!device?.device_code || !device.user_code || !device.verification_uri) {
    throw new CliError("The sign-in server's answer had no code to enter");
  }
  io.log(`On any device, open ${device.verification_uri} and enter the code ${device.user_code}`);
  if (device.verification_uri_complete) io.log(`Or open ${device.verification_uri_complete}`);
  let interval = Number(device.interval) || 5;
  const deadline = Date.now() + (Number(device.expires_in) || 600) * io.timing.secondMs;
  while (Date.now() < deadline) {
    await sleep(interval * io.timing.secondMs);
    try {
      return await postForm(ctx, "Signing in", server.token_endpoint, {
        grant_type: DEVICE_GRANT,
        device_code: device.device_code,
        client_id: clientId,
      });
    } catch (err) {
      if (err instanceof RequestError || err.code === "slow_down") interval += 5;
      else if (err.code === "access_denied") throw new CliError("Sign-in was refused on the other device.");
      else if (err.code === "expired_token") break;
      else if (err.code !== "authorization_pending") throw err;
    }
  }
  throw new CliError("Sign-in timed out: the code was not entered in time. Run ait login again.");
}

/** Ask the sign-in server to revoke tokens. Returns what went wrong, or null. */
async function revokeTokens(ctx, signIn) {
  if (!signIn.revocationEndpoint) return "the sign-in server has no way to revoke it";
  let problem = null;
  for (const [hint, token] of [["refresh_token", signIn.refreshToken], ["access_token", signIn.accessToken]]) {
    try {
      await postForm(ctx, "Revoking the sign-in", signIn.revocationEndpoint, {
        token,
        token_type_hint: hint,
        client_id: signIn.clientId,
      });
    } catch (err) {
      // Some access tokens can't be revoked and only run out. This one stops working here once the computer is removed.
      if (hint === "access_token" && err.code === "unsupported_token_type") continue;
      problem ??= err.message;
    }
  }
  return problem;
}

/** Tell the API which agent this token is, so its comments and tasks carry this computer's name. */
function registerAgent(ctx, signIn, computer) {
  return authRequest(ctx, "Naming this computer in Automate It", `${baseUrl(ctx)}/api/cli/sign-in`, {
    method: "POST",
    headers: { ...signInHeaders(signIn), "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify({ computer }),
  });
}

/** Make the API forget the agent this sign-in is. Returns what went wrong, or null. */
async function removeAgent(ctx, signIn) {
  try {
    await authRequest(ctx, "Removing this computer from Automate It", `${baseUrl(ctx)}/api/cli/sign-in`, {
      method: "DELETE",
      headers: signInHeaders(signIn),
    });
    return null;
  } catch (err) {
    return err.message;
  }
}

/** Renew the saved sign-in where that is possible. The caller goes on, and reports what an ended one stops it from doing. */
async function renewIfPossible(ctx) {
  try {
    await currentSignIn(ctx);
  } catch (err) {
    if (!(err instanceof CliError)) throw err;
  }
}

/** The name of the person signed in, or "your account" when the API can't say. */
async function signedInName(ctx) {
  let user;
  try {
    user = extractJson(await callTool(ctx, "get_clerk_user_data", {}));
  } catch (err) {
    if (!(err instanceof CliError)) throw err; // The sign-in is saved by now, so this is no reason to fail.
  }
  const name = [user?.firstName, user?.lastName].filter(Boolean).join(" ");
  return name && user?.email ? `${name} (${user.email})` : name || user?.email || "your account";
}

async function login(ctx, flags, opts) {
  const io = {
    log: opts.log ?? ((line) => process.stderr.write(`${line}\n`)),
    openBrowser: opts.openBrowser ?? openInBrowser,
    timing: { ...LOGIN_TIMING, ...opts.timing },
  };
  const computer = opts.computerName ?? computerName();
  const path = signInPath(ctx);
  const server = await discoverSignInServer(ctx);
  const saved = readSignIn(path);
  const clientId = opts.clientId ?? CLIENT_IDS[server.issuer.replace(/\/+$/, "")];
  if (!clientId) throw new CliError(`ait login isn't set up for ${server.issuer}. Use an API key instead: set AUTOMATE_IT_API_KEY.`);
  const elsewhere = flags["no-browser"] === true || !(opts.hasBrowser ?? hasBrowser(ctx.env));
  const tokens = await (elsewhere ? deviceLogin : browserLogin)(ctx, server, clientId, io);

  const signIn = {
    apiUrl: baseUrl(ctx),
    issuer: server.issuer,
    tokenEndpoint: server.token_endpoint,
    revocationEndpoint: server.revocation_endpoint ?? null,
    clientId,
    // Keeping the id keeps this computer the same agent, with the tasks it already has.
    computerId: saved?.computerId ?? randomUUID(),
    allowApprovals: flags["allow-approvals"] === true,
    ...tokenFields(tokens),
  };
  let agent;
  try {
    agent = await registerAgent(ctx, signIn, computer);
    if (typeof agent?.name !== "string" || typeof agent.id !== "string") {
      throw new CliError(`${signIn.apiUrl} doesn't support ait login yet. Use an API key instead.`);
    }
  } catch (err) {
    // Unnamed, its comments would look like the person's own, so it is not kept.
    await revokeTokens(ctx, signIn);
    throw err;
  }
  signIn.agentId = agent.id;
  // Another person is another agent, so the old one is removed below. That
  // takes a token that still works.
  if (saved?.refreshToken && saved.agentId !== agent.id) await renewIfPossible(ctx);
  const replaced = await withSignInLock(path, async () => {
    const before = readSignIn(path);
    writeSignIn(path, signIn);
    return before;
  });
  let removalProblem = null;
  if (replaced && replaced.agentId !== agent.id) {
    removalProblem = replaced.refreshToken ? await removeAgent(ctx, replaced) : "it had already ended, so ait can't remove it";
  }
  if (replaced?.refreshToken) await revokeTokens(ctx, replaced);

  const signedInCtx = { ...ctx, env: { ...ctx.env, AUTOMATE_IT_API_KEY: "" } };
  const who = await signedInName(signedInCtx);
  return [
    `Signed in to ${signIn.apiUrl} as ${who}.`,
    `What ait does here is marked "${agent.name}".`,
    signIn.allowApprovals
      ? "It may approve, reject, schedule and publish for you."
      : "It can't approve, reject, schedule, publish or skip review. To allow that: ait login --allow-approvals",
    ...(ctx.env.AUTOMATE_IT_API_KEY ? ["AUTOMATE_IT_API_KEY is set, so commands use that key, not this sign-in."] : []),
    ...(removalProblem ? [`Warning: this computer's earlier sign-in is still registered and still owns its tasks (${removalProblem})`] : []),
  ].join("\n");
}

async function logout(ctx) {
  const path = signInPath(ctx);
  if (!readSignIn(path)) return `Not signed in to ${baseUrl(ctx)}.`;
  // An expired token can't remove this computer from the API, so renew it if possible.
  await renewIfPossible(ctx);
  return withSignInLock(path, async () => {
    const signIn = readSignIn(path);
    if (signIn && !signIn.refreshToken) {
      // The file holds no token now, only the computer's id, which a new sign-in needs to be the same agent.
      return (
        `Your sign-in to ${baseUrl(ctx)} had already ended, so ait can't use it.\n` +
        "Warning: this computer is still registered in Automate It and still owns its tasks. " +
        `To remove it, run ait login and then ait logout. To leave it registered, delete ${path}`
      );
    }
    const problems = [];
    try {
      if (signIn) {
        const removalProblem = await removeAgent(ctx, signIn);
        if (removalProblem) problems.push(removalProblem);
        const problem = await revokeTokens(ctx, signIn);
        if (problem) problems.push(`The sign-in could not be revoked (${problem}), so a copy of it made elsewhere would still work`);
      }
    } finally {
      removeFile(path);
    }
    return [`Signed out of ${baseUrl(ctx)}: the sign-in is deleted from this computer.`, ...problems.map((p) => `Warning: ${p}`)].join("\n");
  });
}

/** One request to the API with the credential in use; returns the response and its text. */
async function sendAuthorized(ctx, url, init, timeoutMs, signal) {
  return withCredential(ctx, async (credential) => {
    const request = requestSignal(timeoutMs, signal);
    try {
      const res = await ctx.fetchFn(url, {
        ...init,
        headers: { ...credential, ...init.headers },
        signal: request.signal,
      });
      return { res, text: await res.text() };
    } catch (err) {
      throw new RequestError(`Request to ${url.split("?")[0]} failed: ${err?.message || err}`);
    } finally {
      request.done();
    }
  });
}

async function mcpRequest(ctx, method, params, timeoutMs = REQUEST_TIMEOUT_MS, signal) {
  const { res, text } = await sendAuthorized(
    ctx,
    `${baseUrl(ctx)}/mcp`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "application/json, text/event-stream" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
    },
    timeoutMs,
    signal
  );
  if (!res.ok) {
    const detail = extractJson(text)?.error ?? text.slice(0, 200) ?? res.statusText;
    const Failure = res.status >= 500 || res.status === 429 ? RequestError : CliError;
    throw new Failure(`MCP HTTP ${res.status}: ${typeof detail === "string" ? detail : JSON.stringify(detail)}`);
  }
  const message = parseRpcResponse(res.headers.get("content-type") || "", text);
  if (message.error) {
    throw new CliError(`MCP error ${message.error.code}: ${message.error.message}`);
  }
  return message.result;
}

/**
 * One read of the task event feed over REST (GET /api/workspaces/:id/events).
 * `ait run` reads here and not through the list_task_events tool because the
 * HTTP status says what kind of failure it was: a RequestError (the network,
 * 5xx, 429) is worth retrying, and an HttpStatusError carries the refusal's
 * status, 410 for a cursor past the feed's retention.
 */
async function readEventFeed(ctx, workspaceId, { after, mine }, timeoutMs, signal) {
  const query = new URLSearchParams({ wait: String(FEED_WAIT_SECONDS) });
  if (after) query.set("after", after);
  if (mine) query.set("mine", "true");
  const url = `${baseUrl(ctx)}/api/workspaces/${encodeURIComponent(workspaceId)}/events`;
  const { res, text } = await sendAuthorized(ctx, `${url}?${query}`, { headers: { Accept: "application/json" } }, timeoutMs, signal);
  if (!res.ok) {
    const detail = extractJson(text)?.error ?? text.slice(0, 200) ?? res.statusText;
    const message = `HTTP ${res.status}: ${typeof detail === "string" ? detail : JSON.stringify(detail)}`;
    if (res.status >= 500 || res.status === 429) throw new RequestError(message);
    throw new HttpStatusError(message, res.status);
  }
  const page = extractJson(text);
  if (!page || !Array.isArray(page.events) || typeof page.cursor !== "string") {
    throw new RequestError(`unexpected event feed response: ${text.slice(0, 200)}`);
  }
  return page;
}

async function callTool(ctx, name, args, timeoutMs, signal) {
  const result = await mcpRequest(ctx, "tools/call", { name, arguments: args }, timeoutMs, signal);
  const text = (result?.content ?? [])
    .filter((c) => c.type === "text")
    .map((c) => c.text)
    .join("\n");
  if (result?.isError) throw new CliError(text || `Tool ${name} failed`);
  return text;
}

async function resolveWorkspace(ctx, flags) {
  if (flags.workspace) return flags.workspace;
  if (ctx.env.AUTOMATE_IT_WORKSPACE) return ctx.env.AUTOMATE_IT_WORKSPACE;
  const workspaces = extractJson(await callTool(ctx, "list_workspaces", {}));
  if (!Array.isArray(workspaces) || workspaces.length === 0) {
    throw new CliError(ctx.env.AUTOMATE_IT_API_KEY ? "This API key has no workspaces." : "You don't belong to any workspace.");
  }
  if (workspaces.length === 1) return workspaces[0].id;
  const options = workspaces.map((w) => `${w.id} (${w.name})`).join(", ");
  throw new CliError(
    `Multiple workspaces available — pass --workspace <id> or set AUTOMATE_IT_WORKSPACE. Options: ${options}`
  );
}

export function shapeLinks(task) {
  const results = Array.isArray(task?.publishResults) ? task.publishResults : [];
  return {
    taskId: task?.id ?? null,
    status: task?.status ?? null,
    links: results.map((r) => ({
      platform: r.platform ?? null,
      postUrl: r.postUrl ?? null,
      postId: r.postId ?? null,
    })),
  };
}

/** Fields shared by `task create` and `task submit`. */
function buildCreateTaskArgs(flags) {
  if (!flags.title) throw new CliError("--title is required for task create");
  const publishMode = flags["publish-mode"];
  if (publishMode && !PUBLISH_MODES.includes(publishMode)) {
    throw new CliError(`--publish-mode must be one of: ${PUBLISH_MODES.join(", ")}`);
  }
  const reviewOnly = flags["review-only"] === true;
  return {
    title: flags.title,
    ...(flags.instructions ? { instructions: flags.instructions } : {}),
    ...(reviewOnly ? { reviewOnly: true } : {}),
    // A review-only task names no platforms; the server refuses any it is sent.
    ...(reviewOnly && flags.platforms === undefined ? {} : { platforms: csv(flags["platforms"]) }),
    ...(publishMode ? { publishMode } : {}),
    ...(flags["publish-at"] ? { publishAt: flags["publish-at"] } : {}),
    requiresReview: flags["no-review"] !== true,
  };
}

/** A date flag as the ISO string the server's datetime inputs take. */
function isoDateFlag(value, name) {
  const date = new Date(value);
  if (isNaN(date.getTime())) throw new CliError(`--${name} is not a valid date: ${value}`);
  return date.toISOString();
}

function requirePositional(rest, name, usage) {
  const value = rest[0];
  if (!value) throw new CliError(`Usage: ${usage} — missing <${name}>`);
  return value;
}

function requirePositionalAt(rest, index, name, usage) {
  const value = rest[index];
  if (!value) throw new CliError(`Usage: ${usage} — missing <${name}>`);
  return value;
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/**
 * Turn `--skills "brand-voice,<uuid>"` into skill ids. Agents know skills by
 * name, so anything that isn't already a uuid is looked up via list_skills.
 */
async function resolveSkillIds(ctx, workspaceId, value) {
  const entries = csv(value);
  if (entries.length === 0) return [];

  const needsLookup = entries.some((entry) => !UUID_RE.test(entry));
  if (!needsLookup) return entries;

  const text = await callTool(ctx, "list_skills", { workspaceId });
  const skills = extractJson(text);
  if (!Array.isArray(skills)) {
    throw new CliError(`No skills in this workspace to match ${entries.filter((e) => !UUID_RE.test(e)).join(", ")}`);
  }

  return entries.map((entry) => {
    if (UUID_RE.test(entry)) return entry;
    const match = skills.find((skill) => skill.name?.toLowerCase() === entry.toLowerCase());
    if (!match) {
      throw new CliError(`Unknown skill "${entry}". Available: ${skills.map((s) => s.name).join(", ") || "(none)"}`);
    }
    return match.id;
  });
}

/** Upload types `ait ask --media` recognizes, by file extension. */
const MEDIA_MIME_TYPES = {
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".gif": "image/gif",
  ".webp": "image/webp",
  ".mp4": "video/mp4",
  ".mov": "video/quicktime",
  ".webm": "video/webm",
};

/**
 * The card `ait ask` puts in front of the reviewer: the short title, then a
 * body with the question, the options considered, the pick with its reason, and
 * what happens on a yes — always in that order, so every question reads the same.
 */
export function buildAskCard({ title, question, options, pick, why, onYes, media = [] }) {
  const sections = [
    question,
    `**Options considered**\n${options.map((o) => `- ${o}`).join("\n")}`,
    `**My pick: ${pick}**\n${why}`,
    ...(onYes ? [`**If you say yes**\n${onYes}`] : []),
    ...(media.length > 0 ? [`**Media**\n\n${media.map(markdownMediaRef).join("\n\n")}`] : []),
  ];
  return {
    contentType: "card",
    title,
    body: sections.join("\n\n"),
    ...(media.length > 0 ? { media } : {}),
  };
}

/**
 * How a card body embeds one of its attached files by filename: an image
 * inline, a video as a link, which the card replaces with a player.
 */
function markdownMediaRef({ type, filename }) {
  const dest = /[\s()<>]/.test(filename) ? `<${filename}>` : filename;
  return type === "video" ? `[${filename}](${dest})` : `![${filename}](${dest})`;
}

/** A card title is a heading; the server refuses one longer than this. */
const ASK_MAX_TITLE_LENGTH = 120;

/** Validates the ask flags and returns the card's fields; throws on a bad combination. */
function askCardFields(flags, lists) {
  for (const name of ["title", "question", "pick", "why"]) {
    if (typeof flags[name] !== "string" || !flags[name].trim()) {
      throw new CliError(`--${name} is required for ask`);
    }
  }
  // The server enforces the same cap (contentTypeRules.ts); checking here
  // refuses a long title before any --media file is uploaded.
  if (flags.title.trim().length > ASK_MAX_TITLE_LENGTH) {
    throw new CliError(`--title must be at most ${ASK_MAX_TITLE_LENGTH} characters: it is shown as a heading. Put the detail in --question`);
  }
  const options = (lists.option ?? []).map((o) => String(o).trim()).filter(Boolean);
  if (options.length < 2) {
    throw new CliError("ask needs at least two --option flags: the options you considered");
  }
  const pick = flags.pick.trim();
  if (!options.includes(pick)) {
    throw new CliError(`--pick must be one of the --option values (${options.join(", ")})`);
  }
  // The card body references each file by filename, so two files sharing one
  // would both render as whichever was attached last.
  const seen = new Set();
  for (const path of lists.media ?? []) {
    const name = basename(path);
    if (seen.has(name)) {
      throw new CliError(`--media files must have different filenames; "${name}" is given more than once`);
    }
    seen.add(name);
  }
  const onYes = typeof flags["on-yes"] === "string" && flags["on-yes"].trim() ? flags["on-yes"].trim() : undefined;
  return { title: flags.title.trim(), question: flags.question.trim(), options, pick, why: flags.why.trim(), onYes };
}

/** Uploads one local file through get_upload_url and returns its media entry. */
async function uploadMediaFile(ctx, workspaceId, path) {
  const mimeType = MEDIA_MIME_TYPES[extname(path).toLowerCase()];
  if (!mimeType) {
    throw new CliError(`--media ${path}: unsupported file type. Use one of ${Object.keys(MEDIA_MIME_TYPES).join(", ")}`);
  }
  let bytes;
  try {
    bytes = await ctx.readFileFn(path);
  } catch (err) {
    throw new CliError(`--media ${path}: ${err?.message || err}`);
  }
  const filename = basename(path);
  const started = extractJson(await callTool(ctx, "get_upload_url", { workspaceId, filename, mimeType }));
  if (!started?.uploadUrl || !started?.fileId) {
    throw new CliError(`--media ${path}: the server returned no upload URL`);
  }
  let res;
  try {
    res = await ctx.fetchFn(started.uploadUrl, {
      method: "PUT",
      headers: { "Content-Type": mimeType },
      body: bytes,
      signal: AbortSignal.timeout(IMPORT_TIMEOUT_MS),
    });
  } catch (err) {
    throw new CliError(`--media ${path}: upload failed: ${err?.message || err}`);
  }
  if (!res.ok) throw new CliError(`--media ${path}: upload failed with HTTP ${res.status}`);
  return { type: mimeType.startsWith("video/") ? "video" : "image", fileId: started.fileId, filename };
}

export async function runCommand(argv, opts = {}) {
  const ctx = {
    fetchFn: opts.fetchFn || globalThis.fetch,
    env: opts.env || process.env,
    readFileFn: opts.readFileFn || readFile,
  };
  const { positional, flags, lists } = parseArgs(argv);
  const [resource, action, ...rest] = positional;

  if (!resource || resource === "help" || flags.help === true) {
    return USAGE;
  }

  const SINGLE_WORD_COMMANDS = new Set([
    "workspaces",
    "whoami",
    "upload-url",
    "integrations",
    "limits",
    "shorten",
    "calendar",
    "events",
    "ask",
    "login",
    "logout",
  ]);
  const command = SINGLE_WORD_COMMANDS.has(resource)
    ? resource
    : [resource, action].filter(Boolean).join(" ");

  requireApprovalsAllowed(ctx, command, flags);

  switch (command) {
    case "login":
      return login(ctx, flags, opts);

    case "logout":
      return logout(ctx);

    case "workspaces":
      return callTool(ctx, "list_workspaces", {});

    case "whoami": {
      const text = await callTool(ctx, "get_clerk_user_data", {});
      const user = extractJson(text);
      if (!user) return text;
      return { ...user, credential: ctx.env.AUTOMATE_IT_API_KEY ? "api key" : "ait login" };
    }

    case "upload-url": {
      if (!flags.filename || !flags["mime-type"]) {
        throw new CliError("--filename and --mime-type are required for upload-url");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_upload_url", {
        workspaceId,
        filename: flags.filename,
        mimeType: flags["mime-type"],
      });
    }

    case "ask": {
      const fields = askCardFields(flags, lists);
      const context = flags.context !== undefined ? parseJsonFlag(flags.context, "context") : undefined;
      if (context !== undefined && (context === null || typeof context !== "object" || Array.isArray(context))) {
        throw new CliError("--context must be a JSON object");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      const media = [];
      for (const path of lists.media ?? []) {
        media.push(await uploadMediaFile(ctx, workspaceId, path));
      }
      const text = await callTool(ctx, "create_task", {
        workspaceId,
        title: fields.title,
        reviewOnly: true,
        requiresReview: true,
        ...(context !== undefined ? { context } : {}),
        content: [buildAskCard({ ...fields, media })],
      });
      const task = extractJson(text);
      if (!task?.id) return text;
      return { taskId: task.id, status: task.status ?? null, url: task.url ?? null };
    }

    case "task create": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      const skillIds = await resolveSkillIds(ctx, workspaceId, flags.skills);
      return callTool(ctx, "create_task", {
        workspaceId,
        ...buildCreateTaskArgs(flags),
        ...(flags.claim === true ? { claim: true } : {}),
        ...(flags.assign ? { assignToUserId: flags.assign } : {}),
        ...(flags.skills !== undefined ? { skillIds } : {}),
      });
    }

    case "task submit": {
      if (flags.items !== undefined) {
        const singleFlags = ["body", "media", "type", "link-url", "link-action", "topic", "ai-disclosed", "destinations"].filter((f) => flags[f] !== undefined);
        if (singleFlags.length > 0) {
          throw new CliError(
            `task submit takes either --items or the single-post flags (${singleFlags.map((f) => `--${f}`).join(", ")}), not both`
          );
        }
        const items = parseJsonFlag(flags.items, "items");
        if (!Array.isArray(items) || items.length === 0) {
          throw new CliError("--items must be a non-empty JSON array of content items");
        }
        const workspaceId = await resolveWorkspace(ctx, flags);
        const skillIds = await resolveSkillIds(ctx, workspaceId, flags.skills);
        return callTool(ctx, "create_task", {
          workspaceId,
          ...buildCreateTaskArgs(flags),
          ...(flags.assign ? { assignToUserId: flags.assign } : {}),
          ...(flags.skills !== undefined ? { skillIds } : {}),
          content: items,
        });
      }
      if (!flags.body && !flags.media) {
        throw new CliError("task submit requires --body and/or --media, or --items (finished content)");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      const skillIds = await resolveSkillIds(ctx, workspaceId, flags.skills);
      return callTool(ctx, "create_task", {
        workspaceId,
        ...buildCreateTaskArgs(flags),
        ...(flags.assign ? { assignToUserId: flags.assign } : {}),
        ...(flags.skills !== undefined ? { skillIds } : {}),
        content: [
          {
            ...(flags.body ? { body: flags.body } : {}),
            ...(flags.type ? { contentType: flags.type } : {}),
            ...(flags.media ? { media: parseJsonFlag(flags.media, "media") } : {}),
            ...linkArgs(flags),
            ...topicArgs(flags),
            ...aiDisclosedArgs(flags),
            ...(flags.destinations !== undefined ? { destinations: csv(flags.destinations) } : {}),
          },
        ],
      });
    }

    case "task list":
    case "task find": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, command === "task find" ? "find_tasks" : "list_tasks", {
        workspaceId,
        ...(flags.status ? { status: flags.status } : {}),
        ...(flags.mine === true ? { assignedTo: "me" } : {}),
        ...(flags.platform ? { platform: flags.platform } : {}),
        ...(flags.automation ? { automationId: flags.automation } : {}),
        ...(flags["publish-after"] ? { publishAfter: isoDateFlag(flags["publish-after"], "publish-after") } : {}),
        ...(flags["publish-before"] ? { publishBefore: isoDateFlag(flags["publish-before"], "publish-before") } : {}),
        ...(flags.limit !== undefined ? { limit: Number(flags.limit) } : {}),
        ...(flags.offset !== undefined ? { offset: Number(flags.offset) } : {}),
      });
    }

    case "calendar": {
      const start = flags.start !== undefined ? isoDateFlag(flags.start, "start") : new Date().toISOString();
      const end = flags.end !== undefined
        ? isoDateFlag(flags.end, "end")
        : new Date(new Date(start).getTime() + 7 * 24 * 60 * 60 * 1000).toISOString();
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_calendar", { workspaceId, startDate: start, endDate: end });
    }

    case "events": {
      const wait = flags.wait === undefined ? undefined : Number(flags.wait);
      if (wait !== undefined && (!Number.isFinite(wait) || wait < 0)) {
        throw new CliError("--wait must be a number of seconds, 0 or more");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_task_events", {
        workspaceId,
        ...(flags.after ? { after: flags.after } : {}),
        ...(wait !== undefined ? { wait } : {}),
        ...(flags.mine === true ? { mine: true } : {}),
      });
    }

    case "task update": {
      const taskId = requirePositional(rest, "taskId", "ait task update <taskId> [flags]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      const publishMode = flags["publish-mode"];
      if (publishMode && !PUBLISH_MODES.includes(publishMode)) {
        throw new CliError(`--publish-mode must be one of: ${PUBLISH_MODES.join(", ")}`);
      }
      if (flags.review === true && flags["no-review"] === true) {
        throw new CliError("Use only one of --review, --no-review");
      }
      if (flags["publish-at"] && flags["clear-publish-at"] === true) {
        throw new CliError("Use only one of --publish-at, --clear-publish-at");
      }
      let requiresReview;
      if (flags.review === true) requiresReview = true;
      else if (flags["no-review"] === true) requiresReview = false;
      let publishAt;
      if (flags["clear-publish-at"] === true) publishAt = null;
      else if (flags["publish-at"]) publishAt = flags["publish-at"];
      const skillIds = flags.skills !== undefined ? await resolveSkillIds(ctx, workspaceId, flags.skills) : undefined;
      return callTool(ctx, "update_task", {
        workspaceId,
        taskId,
        ...(flags.title ? { title: flags.title } : {}),
        ...(flags.instructions !== undefined ? { instructions: flags.instructions } : {}),
        ...(flags["platforms"] ? { platforms: csv(flags["platforms"]) } : {}),
        ...(publishMode ? { publishMode } : {}),
        ...(publishAt !== undefined ? { publishAt } : {}),
        ...(requiresReview !== undefined ? { requiresReview } : {}),
        ...(skillIds !== undefined ? { skillIds } : {}),
      });
    }

    case "task get":
    case "task links": {
      const taskId = requirePositional(rest, "taskId", `ait task ${action} <taskId>`);
      const workspaceId = await resolveWorkspace(ctx, flags);
      if (action === "get") {
        return callTool(ctx, "get_task", {
          workspaceId,
          taskId,
          ...(flags.types ? { contentTypes: csv(flags.types) } : {}),
          ...(flags["body-preview"] !== undefined ? { bodyPreview: Number(flags["body-preview"]) } : {}),
        });
      }
      // Links come from the task's publish results, so the bodies are left out.
      const text = await callTool(ctx, "get_task", { workspaceId, taskId, bodyPreview: 0 });
      const task = extractJson(text);
      if (!task) throw new CliError(`Could not parse task detail from MCP response: ${text.slice(0, 200)}`);
      return shapeLinks(task);
    }

    case "task logs": {
      const taskId = requirePositional(rest, "taskId", "ait task logs <taskId> [--max-chars <n>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_task_logs", {
        workspaceId,
        taskId,
        ...(flags["max-chars"] !== undefined ? { maxChars: Number(flags["max-chars"]) } : {}),
      });
    }

    case "task approve": {
      const taskId = requirePositional(rest, "taskId", "ait task approve <taskId> [--tiktok '<json>']");
      requireConfirmation(flags, "approve_task");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "approve_task", {
        workspaceId,
        taskId,
        ...(flags.tiktok ? { tiktok: parseJsonFlag(flags.tiktok, "tiktok") } : {}),
      });
    }

    case "task claim":
    case "task complete":
    case "task delete": {
      const toolByAction = {
        claim: "claim_task",
        complete: "complete_task",
        delete: "delete_task",
      };
      const taskId = requirePositional(rest, "taskId", `ait task ${action} <taskId>`);
      requireConfirmation(flags, toolByAction[action]);
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, toolByAction[action], { workspaceId, taskId });
    }

    case "task reject": {
      const taskId = requirePositional(rest, "taskId", "ait task reject <taskId> [--comment <text>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "reject_task", {
        workspaceId,
        taskId,
        ...(flags.comment ? { comment: flags.comment } : {}),
      });
    }

    case "task unapprove": {
      const taskId = requirePositional(rest, "taskId", "ait task unapprove <taskId> [--comment <text>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "unapprove_task", {
        workspaceId,
        taskId,
        ...(flags.comment ? { comment: flags.comment } : {}),
      });
    }

    case "task publish": {
      const taskId = requirePositional(rest, "taskId", "ait task publish <taskId> [--platforms a,b]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "publish_task", {
        workspaceId,
        taskId,
        ...(flags.platforms ? { platforms: csv(flags.platforms) } : {}),
      });
    }

    case "task schedule": {
      const usage = "ait task schedule <taskId> [<taskId> ...] --at <ISO date> | --auto | --clear, or --tasks '<json array>'";
      if (flags.tasks !== undefined) {
        const conflicting = [rest.length > 0 ? "<taskId>" : null, flags.at ? "--at" : null, flags.auto === true ? "--auto" : null, flags.clear === true ? "--clear" : null].filter(Boolean);
        if (conflicting.length > 0) {
          throw new CliError(`task schedule takes either --tasks or task ids with --at/--auto/--clear, not both (got ${conflicting.join(", ")})`);
        }
        const tasks = parseJsonFlag(flags.tasks, "tasks");
        if (!Array.isArray(tasks) || tasks.length === 0) {
          throw new CliError("--tasks must be a non-empty JSON array of { taskId, publishAt }");
        }
        // Clock times go out in UTC, the same as --at, since the tool's schema takes only a Z suffix.
        const normalized = tasks.map((entry, index) => {
          if (!entry || typeof entry !== "object" || entry.publishAt === "auto" || entry.publishAt == null) return entry;
          const at = new Date(entry.publishAt);
          if (isNaN(at.getTime())) throw new CliError(`--tasks[${index}].publishAt is not a valid date: ${entry.publishAt}`);
          return { ...entry, publishAt: at.toISOString() };
        });
        const workspaceId = await resolveWorkspace(ctx, flags);
        return callTool(ctx, "schedule_task", { workspaceId, tasks: normalized });
      }
      const taskId = requirePositional(rest, "taskId", usage);
      const modes = [flags.at ? "--at" : null, flags.auto === true ? "--auto" : null, flags.clear === true ? "--clear" : null].filter(Boolean);
      if (modes.length > 1) {
        throw new CliError(`Use only one of --at, --auto, --clear (got ${modes.join(" and ")})`);
      }
      let publishAt = null;
      if (flags.auto === true) {
        publishAt = "auto";
      } else if (flags.clear !== true) {
        if (!flags.at) {
          throw new CliError("task schedule requires --at <ISO date>, --auto, or --clear");
        }
        const at = new Date(flags.at);
        if (isNaN(at.getTime())) throw new CliError(`--at is not a valid date: ${flags.at}`);
        publishAt = at.toISOString();
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      if (rest.length > 1) {
        return callTool(ctx, "schedule_task", { workspaceId, tasks: rest.map((id) => ({ taskId: id, publishAt })) });
      }
      return callTool(ctx, "schedule_task", { workspaceId, taskId, publishAt });
    }

    case "task add-content": {
      const taskId = requirePositional(rest, "taskId", "ait task add-content <taskId> --body <text> | --items '<json array>'");
      if (flags.items !== undefined) {
        // One call for every post; the server validates the batch together
        // and inserts it as one transaction.
        const singleFlags = ["body", "media", "type", "title", "sort-order", "destinations", "link-url", "link-action", "topic", "ai-disclosed"].filter((f) => flags[f] !== undefined);
        if (singleFlags.length > 0) {
          throw new CliError(
            `task add-content takes either --items or the single-post flags (${singleFlags.map((f) => `--${f}`).join(", ")}), not both`
          );
        }
        const items = parseJsonFlag(flags.items, "items");
        if (!Array.isArray(items) || items.length === 0) {
          throw new CliError("--items must be a non-empty JSON array of posts");
        }
        const workspaceId = await resolveWorkspace(ctx, flags);
        return callTool(ctx, "add_content_to_task", { workspaceId, taskId, items });
      }
      if (!flags.body && !flags.media) {
        throw new CliError("task add-content requires --body and/or --media (or --items for several posts)");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "add_content_to_task", {
        workspaceId,
        taskId,
        ...(flags.title ? { title: flags.title } : {}),
        ...(flags.body ? { body: flags.body } : {}),
        ...(flags.type ? { contentType: flags.type } : {}),
        ...(flags.media ? { media: parseJsonFlag(flags.media, "media") } : {}),
        ...(flags["sort-order"] !== undefined ? { sortOrder: Number(flags["sort-order"]) } : {}),
        ...(flags.destinations !== undefined ? { destinations: csv(flags.destinations) } : {}),
        ...linkArgs(flags),
        ...topicArgs(flags),
        ...aiDisclosedArgs(flags),
      });
    }

    case "task next-review": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_next_review_task", { workspaceId });
    }

    case "automation create": {
      if (!flags.name) throw new CliError("--name is required for automation create");
      const workspaceId = await resolveWorkspace(ctx, flags);
      const skillIds = await resolveSkillIds(ctx, workspaceId, flags.skills);
      return callTool(ctx, "create_automation", {
        workspaceId,
        name: flags.name,
        ...(flags.instructions ? { instructions: flags.instructions } : {}),
        platforms: csv(flags["platforms"]),
        ...(flags.schedule ? { schedule: parseJsonFlag(flags.schedule, "schedule") } : {}),
        requiresReview: flags["no-review"] !== true,
        ...(flags.skills !== undefined ? { skillIds } : {}),
      });
    }

    case "automation list": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_automations", { workspaceId });
    }

    case "automation get":
    case "automation delete": {
      const automationId = requirePositional(rest, "automationId", `ait automation ${action} <automationId>`);
      const tool = action === "get" ? "get_automation" : "delete_automation";
      requireConfirmation(flags, tool);
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, tool, { workspaceId, automationId });
    }

    case "automation update": {
      const automationId = requirePositional(rest, "automationId", "ait automation update <automationId> [flags]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "update_automation", {
        workspaceId,
        automationId,
        ...(flags.name ? { name: flags.name } : {}),
        ...(flags.instructions ? { instructions: flags.instructions } : {}),
        ...(flags["platforms"] ? { platforms: csv(flags["platforms"]) } : {}),
        ...(flags.schedule ? { schedule: parseJsonFlag(flags.schedule, "schedule") } : {}),
      });
    }

    case "automation run": {
      const automationId = requirePositional(rest, "automationId", "ait automation run <automationId>");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "run_automation", { workspaceId, automationId });
    }

    case "automation pause":
    case "automation resume": {
      const automationId = requirePositional(rest, "automationId", `ait automation ${action} <automationId>`);
      const tool = action === "pause" ? "pause_automation" : "resume_automation";
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, tool, { workspaceId, automationId });
    }

    case "task claim-next": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "claim_next_task", { workspaceId });
    }

    case "task comment": {
      const taskId = requirePositional(rest, "taskId", 'ait task comment <taskId> --comment "..." [--file-ids <csv>]');
      if (!flags.comment) throw new CliError("--comment is required for task comment");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "add_task_comment", {
        workspaceId,
        taskId,
        comment: flags.comment,
        ...(flags["file-ids"] ? { fileIds: csv(flags["file-ids"]) } : {}),
      });
    }

    case "task update-content": {
      const usage = "ait task update-content <taskId> <contentItemId>";
      const taskId = requirePositionalAt(rest, 0, "taskId", usage);
      const contentItemId = requirePositionalAt(rest, 1, "contentItemId", usage);
      const fieldFlags = ["link-url", "link-action", "clear-link", "topic", "clear-topic", "ai-disclosed", "destinations"].filter((f) => flags[f] !== undefined);
      if ((flags.replace !== undefined) !== (flags.with !== undefined)) {
        throw new CliError("--replace and --with go together: --replace <old text> --with <new text>");
      }
      const editSources = [flags.body !== undefined ? "--body" : null, flags.replace !== undefined ? "--replace" : null, flags.edits !== undefined ? "--edits" : null].filter(Boolean);
      if (editSources.length > 1) {
        throw new CliError(`Use only one of --body, --replace/--with, --edits (got ${editSources.join(" and ")})`);
      }
      let bodyEdits;
      if (flags.replace !== undefined) {
        bodyEdits = [{ oldText: flags.replace, newText: flags.with }];
      } else if (flags.edits !== undefined) {
        bodyEdits = parseJsonFlag(flags.edits, "edits");
        if (!Array.isArray(bodyEdits) || bodyEdits.length === 0) {
          throw new CliError('--edits must be a non-empty JSON array of { "oldText", "newText" }');
        }
      }
      if (flags.body === undefined && bodyEdits === undefined && flags.title === undefined && flags.media === undefined && fieldFlags.length === 0) {
        throw new CliError(
          "at least one of --body, --replace/--with, --edits, --title, --media, --link-url, --link-action, --clear-link, --topic, --clear-topic, --ai-disclosed, or --destinations is required for task update-content"
        );
      }
      if (flags["clear-topic"] === true && flags.topic !== undefined) {
        throw new CliError("--clear-topic removes the topic; don't combine it with --topic");
      }
      if (flags["clear-link"] === true && (flags["link-url"] !== undefined || flags["link-action"] !== undefined)) {
        throw new CliError("--clear-link removes the link; don't combine it with --link-url or --link-action");
      }
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "update_content_item", {
        workspaceId,
        taskId,
        contentItemId,
        ...(flags.body !== undefined ? { body: flags.body } : {}),
        ...(bodyEdits !== undefined ? { bodyEdits } : {}),
        ...(flags.title !== undefined ? { title: flags.title } : {}),
        ...(flags.media !== undefined ? { media: parseJsonFlag(flags.media, "media") } : {}),
        ...(flags["clear-link"] === true ? { linkUrl: null } : linkArgs(flags)),
        ...(flags["clear-topic"] === true ? { topicTag: null } : topicArgs(flags)),
        ...aiDisclosedArgs(flags),
        ...(flags.destinations !== undefined ? { destinations: csv(flags.destinations) } : {}),
      });
    }

    case "task delete-content": {
      const usage = "ait task delete-content <taskId> <contentItemId> --yes";
      const taskId = requirePositionalAt(rest, 0, "taskId", usage);
      const contentItemId = requirePositionalAt(rest, 1, "contentItemId", usage);
      requireConfirmation(flags, "delete_content_item");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "delete_content_item", { workspaceId, taskId, contentItemId });
    }

    case "task clear-content": {
      const taskId = requirePositional(rest, "taskId", "ait task clear-content <taskId> --yes");
      requireConfirmation(flags, "clear_task_content");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "clear_task_content", { workspaceId, taskId });
    }

    case "skills list": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_skills", { workspaceId });
    }

    case "skills get": {
      const skillId = requirePositional(rest, "skillId", "ait skills get <skillId>");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_skill", { workspaceId, skillId });
    }

    case "skills create": {
      if (!flags.name) throw new CliError("--name is required for skills create");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "create_skill", {
        workspaceId,
        name: flags.name,
        ...(flags.description !== undefined ? { description: flags.description } : {}),
        ...(flags.instructions !== undefined ? { instructions: flags.instructions } : {}),
        ...(flags["file-ids"] ? { fileIds: csv(flags["file-ids"]) } : {}),
        ...(flags["folder-ids"] ? { folderIds: csv(flags["folder-ids"]) } : {}),
        ...(flags.default !== undefined ? { isDefault: flags.default } : {}),
      });
    }

    case "skills update": {
      const skillId = requirePositional(rest, "skillId", "ait skills update <skillId> [flags]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "update_skill", {
        workspaceId,
        skillId,
        ...(flags.name !== undefined ? { name: flags.name } : {}),
        ...(flags.description !== undefined ? { description: flags.description } : {}),
        ...(flags.instructions !== undefined ? { instructions: flags.instructions } : {}),
        ...(flags["file-ids"] !== undefined ? { fileIds: csv(flags["file-ids"]) } : {}),
        ...(flags["folder-ids"] !== undefined ? { folderIds: csv(flags["folder-ids"]) } : {}),
        ...(flags.default !== undefined ? { isDefault: flags.default } : {}),
      });
    }

    case "skills delete": {
      const skillId = requirePositional(rest, "skillId", "ait skills delete <skillId> --yes");
      requireConfirmation(flags, "delete_skill");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "delete_skill", { workspaceId, skillId });
    }

    case "files download-url": {
      const fileId = requirePositional(rest, "fileId", "ait files download-url <fileId>");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_download_url", {
        workspaceId,
        fileId,
        ...(flags["expires-in"] !== undefined ? { expiresIn: Number(flags["expires-in"]) } : {}),
      });
    }

    case "files import": {
      const url = requirePositional(rest, "url", "ait files import <url> [--filename <f>] [--folder <folderId>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "import_file_from_url", {
        workspaceId,
        url,
        ...(flags.filename ? { filename: flags.filename } : {}),
        ...(flags.folder ? { folderId: flags.folder } : {}),
      }, IMPORT_TIMEOUT_MS);
    }

    case "files upload-status": {
      const fileId = requirePositional(rest, "fileId", "ait files upload-status <fileId>");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_upload_status", { workspaceId, fileId });
    }

    case "files list": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_workspace_files", {
        workspaceId,
        ...(flags.search ? { search: flags.search } : {}),
        ...(flags["mime-type"] ? { mimeType: flags["mime-type"] } : {}),
        ...(flags.limit !== undefined ? { limit: Number(flags.limit) } : {}),
      });
    }

    case "files move":
    case "files copy": {
      const usage = `ait files ${action} <fileId> [--folder <folderId>]`;
      const fileId = requirePositional(rest, "fileId", usage);
      const workspaceId = await resolveWorkspace(ctx, flags);
      // Omitting --folder targets the workspace root, matching the tools'
      // own default — for `move` that relocates the file, it isn't a no-op.
      return callTool(ctx, action === "move" ? "move_file" : "copy_file", {
        workspaceId,
        fileId,
        folderId: flags.folder ?? null,
      });
    }

    case "folders list": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_folders", {
        workspaceId,
        ...(flags.parent ? { parentId: flags.parent } : {}),
        ...(flags.root === true ? { root: true } : {}),
      });
    }

    case "folders create": {
      if (!flags.name) throw new CliError("--name is required for folders create");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "create_folder", {
        workspaceId,
        name: flags.name,
        ...(flags.parent ? { parentId: flags.parent } : {}),
      });
    }

    case "folders rename": {
      const folderId = requirePositional(rest, "folderId", "ait folders rename <folderId> --name <n>");
      if (!flags.name) throw new CliError("--name is required for folders rename");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "rename_folder", { workspaceId, folderId, name: flags.name });
    }

    case "folders delete": {
      const folderId = requirePositional(rest, "folderId", "ait folders delete <folderId> --yes");
      requireConfirmation(flags, "delete_folder");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "delete_folder", { workspaceId, folderId });
    }

    case "integrations": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "list_integrations", { workspaceId });
    }

    case "limits": {
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "get_platform_limit", {
        workspaceId,
        ...(flags.platform !== undefined ? { platform: flags.platform } : {}),
        ...(flags.text !== undefined ? { text: flags.text } : {}),
      });
    }

    case "shorten": {
      const url = requirePositional([action, ...rest].filter(Boolean), "url", "ait shorten <url> [--title <t>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "shorten_url", {
        workspaceId,
        url,
        ...(flags.title ? { title: flags.title } : {}),
      });
    }

    case "webhooks create": {
      const url = requirePositional(rest, "url", "ait webhooks create <url> [--name <n>] [--access-token <token>]");
      const workspaceId = await resolveWorkspace(ctx, flags);
      return callTool(ctx, "create_webhook", {
        workspaceId,
        url,
        ...(flags.name !== undefined ? { name: flags.name } : {}),
        ...(flags["access-token"] !== undefined ? { accessToken: flags["access-token"] } : {}),
      });
    }

    default:
      throw new CliError(`Unknown command "${command}". Run "ait help" for the full command list.`);
  }
}

// --- ait run -----------------------------------------------------------------

const RUN_USAGE = "Usage: ait run [--all] [--concurrency <n>] [--timeout <minutes>] [--grace <seconds>] [--state <path>] -- <command> [args...]";
/** How long one feed read holds the request open: the server's cap. */
const FEED_WAIT_SECONDS = 25;
const RUN_ATTEMPTS = 3;
/** Events whose instructions have the agent claim the task. */
const CLAIMING_EVENTS = new Set(["task.rejected", "task.assigned"]);
const RERUN_INSTRUCTIONS =
  "This event is being run again because an earlier run of it ended early. " +
  "If the task is already working and its claimedByApiKeyId is your own key's id, that earlier run claimed it: " +
  "do not stop, check what it changed and carry on from there.";

/** Defaults for the runner's delays; tests pass shorter ones. */
const RUN_TIMING = {
  /** Wait before the second and third attempt of a failing command. */
  retryDelaysMs: [10_000, 30_000],
  /** First wait after a failed feed read; doubles up to the cap. */
  backoffMs: 1_000,
  backoffCapMs: 60_000,
};

function positiveNumberFlag(flags, name, { integer = false, min = 0, exclusive = true } = {}) {
  if (flags[name] === undefined) return undefined;
  const value = Number(flags[name]);
  const ok = Number.isFinite(value) && (exclusive ? value > min : value >= min) && (!integer || Number.isInteger(value));
  if (!ok) {
    const kind = integer ? "a whole number" : "a number";
    throw new CliError(`--${name} must be ${kind} ${exclusive ? "above" : "of at least"} ${min}`);
  }
  return value;
}

/** Abortable sleep: resolves early when the signal fires. */
function sleep(ms, signal) {
  return new Promise((resolve) => {
    if (signal?.aborted) return resolve();
    const done = () => {
      clearTimeout(timer);
      signal?.removeEventListener("abort", done);
      resolve();
    };
    const timer = setTimeout(done, ms);
    signal?.addEventListener("abort", done);
  });
}

function defaultStatePath(env, workspaceId) {
  return join(configDir(env), "run", `${workspaceId}.json`);
}

function pidAlive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (err) {
    return err?.code === "EPERM";
  }
}

/**
 * Take `<state>.lock` for this process, or refuse when a live runner holds it.
 * A lock left by a runner that died without cleaning up names a dead pid and
 * is taken over. Returns the release function.
 */
function acquireStateLock(statePath) {
  const lockPath = `${statePath}.lock`;
  for (let tries = 0; tries < 3; tries++) {
    try {
      writeFileSync(lockPath, String(process.pid), { flag: "wx" });
      return () => {
        try {
          if (readFileSync(lockPath, "utf8") === String(process.pid)) unlinkSync(lockPath);
        } catch {
          // Already gone.
        }
      };
    } catch (err) {
      if (err?.code !== "EEXIST") throw err;
    }
    let holder = NaN;
    try {
      holder = Number(readFileSync(lockPath, "utf8").trim());
    } catch {
      continue; // Released between the two calls; try again.
    }
    // A lock naming this very pid was left by an earlier runner that got the
    // same pid (pid 1 in a container, or a reboot), so it is stale too.
    if (Number.isSafeInteger(holder) && holder > 0 && holder !== process.pid && pidAlive(holder)) {
      throw new CliError(
        `Another ait run (pid ${holder}) is already using the state file ${statePath}. ` +
          `Stop that runner first, or give this one its own file with --state <path>. ` +
          `If no runner is running, delete ${lockPath}.`
      );
    }
    try {
      unlinkSync(lockPath);
    } catch {
      // Someone else removed it first.
    }
  }
  throw new CliError(`Could not lock the state file ${statePath}: ${lockPath} keeps reappearing.`);
}

function loadRunState(statePath) {
  let text;
  try {
    text = readFileSync(statePath, "utf8");
  } catch (err) {
    if (err?.code === "ENOENT") return { cursor: null, pending: [] };
    throw err;
  }
  let state;
  try {
    state = JSON.parse(text);
  } catch {
    throw new CliError(`The state file ${statePath} is not valid JSON. Move it aside to start again from now.`);
  }
  return {
    cursor: typeof state?.cursor === "string" ? state.cursor : null,
    pending: Array.isArray(state?.pending) ? state.pending : [],
  };
}

/** Write the state file whole, through a rename, so a crash never leaves half of one. */
function saveRunState(statePath, state) {
  const tmp = `${statePath}.${process.pid}.tmp`;
  writeFileSync(tmp, `${JSON.stringify(state, null, 2)}\n`, { mode: 0o600 });
  renameSync(tmp, statePath);
}

/** Signal a command and everything it started (it leads its own process group). */
function signalCommand(child, sig) {
  try {
    process.kill(-child.pid, sig);
  } catch {
    try {
      child.kill(sig);
    } catch {
      // Already gone.
    }
  }
}

function seconds(ms) {
  return `${(ms / 1000).toFixed(1)}s`;
}

/**
 * `ait run`: read the task event feed and start a command once per event.
 *
 * Progress lives in a state file: the feed cursor, and the events read but not
 * yet finished. Events are saved before anything runs and removed only when
 * their command exits 0 (or has failed every attempt and been reported), so a
 * crash or restart runs unfinished events again and never a finished one.
 *
 * Resolves when `opts.signal` fires and the running commands have ended or
 * been killed. Network and server errors are retried forever.
 */
export async function runRunner(argv, opts = {}) {
  const ctx = {
    fetchFn: opts.fetchFn || globalThis.fetch,
    env: opts.env || process.env,
  };
  const timing = { ...RUN_TIMING, ...opts.timing };
  const stop = opts.signal ?? new AbortController().signal;
  const log = opts.log ?? ((line) => process.stderr.write(`${line}\n`));
  const say = (message) => log(`${new Date().toISOString()} ${message}`);

  const split = argv.indexOf("--");
  const { positional, flags } = parseArgs(split === -1 ? argv : argv.slice(0, split));
  const command = split === -1 ? [] : argv.slice(split + 1);
  if (command.length === 0) throw new CliError(`${RUN_USAGE} — missing <command>`);
  if (positional.length > 0) throw new CliError(`${RUN_USAGE} — unexpected "${positional[0]}" before --`);
  const concurrency = positiveNumberFlag(flags, "concurrency", { integer: true }) ?? 1;
  const timeoutMinutes = positiveNumberFlag(flags, "timeout");
  const graceSeconds = positiveNumberFlag(flags, "grace", { exclusive: false }) ?? 30;
  const graceMs = graceSeconds * 1000;
  const all = flags.all === true;
  const commandText = command.join(" ");
  // Fail now, not inside the retry loop, when the credential or URL is missing or wrong.
  requireCredential(ctx);
  baseUrl(ctx);

  /** Retry a startup request until it answers; anything but a RequestError is fatal. */
  async function untilAnswered(what, fn) {
    let backoff = timing.backoffMs;
    for (;;) {
      try {
        return await fn();
      } catch (err) {
        if (!(err instanceof RequestError) || stop.aborted) throw err;
        say(`${what} failed: ${err.message}; retrying in ${seconds(backoff)}`);
        await sleep(backoff, stop);
        if (stop.aborted) throw err;
        backoff = Math.min(backoff * 2, timing.backoffCapMs);
      }
    }
  }

  const workspaceId = await untilAnswered("finding the workspace", () => resolveWorkspace(ctx, flags));
  const statePath = flags.state || defaultStatePath(ctx.env, workspaceId);
  const taskDirRoot = `${statePath.replace(/\.json$/, "")}.tasks`;
  mkdirSync(dirname(statePath), { recursive: true });
  const releaseLock = acquireStateLock(statePath);

  const running = new Map(); // task id → the job working through its events
  const children = new Set();
  let stopping = false;
  const onStop = () => {
    stopping = true;
    say(`stopping: sending SIGTERM to ${children.size} running command(s), waiting up to ${graceSeconds}s`);
    for (const child of children) signalCommand(child, "SIGTERM");
  };

  try {
    const state = loadRunState(statePath);
    const save = () => saveRunState(statePath, state);
    save();

    const me = extractJson(await untilAnswered("identifying this agent", () => callTool(ctx, "get_clerk_user_data", {}, REQUEST_TIMEOUT_MS, stop)));
    const ownKeyId = me?.apiKey?.id ?? null;
    if (!ownKeyId) say("warning: the server did not name this API key or sign-in, so events it caused are not skipped");

    stop.addEventListener("abort", onStop);
    say(
      `ait run: workspace ${workspaceId}, ${all ? "every event" : "events on this agent's tasks"}, ` +
        `concurrency ${concurrency}, state ${statePath}, command: ${commandText}` +
        (state.pending.length > 0 ? ` — ${state.pending.length} unfinished event(s) from the last run` : "")
    );

    const taskKey = (event) => event?.task?.id ?? `event-${event?.id}`;
    const label = (event) => `${event?.type ?? "event"} task ${event?.task?.id ?? "?"} (event ${event?.id ?? "?"})`;

    function finish(event) {
      const index = state.pending.findIndex((e) => e.id === event.id);
      if (index !== -1) state.pending.splice(index, 1);
      save();
    }

    // Events the last runner left unfinished: it may have died with their command running.
    const resumed = new Set(state.pending.map((event) => event.id));

    /** The event as the command gets it: a rerun is told how to pick up what the earlier run claimed. */
    function eventForRun(event, attempt) {
      const rerun = attempt > 1 || resumed.has(event.id);
      if (!rerun || !event.instructions || !CLAIMING_EVENTS.has(event.type)) return event;
      return { ...event, instructions: `${event.instructions} ${RERUN_INSTRUCTIONS}` };
    }

    /** One run of the command for one event. */
    function execute(event, attempt) {
      return new Promise((resolve) => {
        const started = Date.now();
        const taskDir = join(taskDirRoot, String(taskKey(event)).replace(/[^\w.-]/g, "_"));
        mkdirSync(taskDir, { recursive: true });
        const child = spawn(command[0], command.slice(1), {
          env: {
            ...ctx.env,
            AUTOMATE_IT_WORKSPACE: event.workspace?.id ?? workspaceId,
            AIT_EVENT_TYPE: String(event.type ?? ""),
            AIT_EVENT_ID: String(event.id ?? ""),
            AIT_TASK_ID: String(event.task?.id ?? ""),
            AIT_TASK_URL: String(event.task?.url ?? ""),
            AIT_WORKSPACE: event.workspace?.id ?? workspaceId,
            AIT_TASK_STATE_DIR: taskDir,
          },
          stdio: ["pipe", "inherit", "inherit"],
          detached: process.platform !== "win32",
        });
        children.add(child);
        say(`${label(event)} started: ${commandText}${attempt > 1 ? ` (attempt ${attempt} of ${RUN_ATTEMPTS})` : ""}`);

        let timedOut = false;
        let killTimer;
        const terminate = () => {
          signalCommand(child, "SIGTERM");
          killTimer = setTimeout(() => signalCommand(child, "SIGKILL"), graceMs);
        };
        const timeoutTimer = timeoutMinutes
          ? setTimeout(() => {
              timedOut = true;
              say(`${label(event)} ran past --timeout ${timeoutMinutes}m; sending SIGTERM`);
              terminate();
            }, timeoutMinutes * 60_000)
          : undefined;

        const describeEnd = (result) => {
          if (result.error) return `could not start (${result.error})`;
          if (result.timedOut) return `timed out after ${timeoutMinutes} minute(s)`;
          if (result.signal) return `killed by ${result.signal}`;
          return `exit code ${result.code}`;
        };
        let settled = false;
        const settle = (result) => {
          if (settled) return;
          settled = true;
          clearTimeout(timeoutTimer);
          clearTimeout(killTimer);
          children.delete(child);
          const took = seconds(Date.now() - started);
          const how = describeEnd(result);
          say(`${label(event)} ${result.ok ? "finished" : stopping ? "stopped" : "failed"}: ${how} after ${took}`);
          resolve({ ...result, how });
        };

        child.on("error", (err) => settle({ ok: false, code: null, signal: null, error: err.message }));
        child.on("exit", (code, signal) => settle({ ok: code === 0 && !timedOut, code, signal, timedOut }));
        child.stdin.on("error", () => {}); // A command that ignores stdin closes it early.
        child.stdin.end(`${JSON.stringify(eventForRun(event, attempt))}\n`);
      });
    }

    /** Work one event to its end: success, or every attempt failed and reported. */
    async function handle(event) {
      for (let attempt = 1; ; attempt++) {
        const result = await execute(event, attempt);
        if (result.ok) return finish(event);
        // Stopped mid-run: the event stays unfinished for the next start.
        if (stopping) return;
        if (attempt >= RUN_ATTEMPTS) {
          await report(event, result);
          return finish(event);
        }
        const delay = timing.retryDelaysMs[Math.min(attempt - 1, timing.retryDelaysMs.length - 1)];
        say(`${label(event)} retrying in ${seconds(delay)}`);
        await sleep(delay, stop);
        if (stopping) return;
      }
    }

    async function report(event, result) {
      const comment =
        `The ait run command on this task's machine failed ${RUN_ATTEMPTS} times on the ${event.type} event ` +
        `(${result.how} on the last attempt). Command: ${commandText}. The runner moved on to the next event.`;
      say(`${label(event)} gave up after ${RUN_ATTEMPTS} attempts; commenting on the task`);
      if (!event.task?.id) return;
      try {
        await callTool(ctx, "add_task_comment", { workspaceId: event.workspace?.id ?? workspaceId, taskId: event.task.id, comment }, REQUEST_TIMEOUT_MS, stop);
      } catch (err) {
        say(`${label(event)} could not comment on the task: ${err.message}`);
      }
    }

    /** Start every event that may run now: the first unfinished one of each idle task, up to the concurrency. */
    function pump() {
      if (stopping) return;
      const seen = new Set();
      for (const event of state.pending) {
        const key = taskKey(event);
        if (seen.has(key)) continue;
        seen.add(key);
        if (running.has(key)) continue;
        if (running.size >= concurrency) break;
        const job = handle(event)
          .catch((err) => say(`${label(event)} runner error: ${err?.message || err}`))
          .finally(() => {
            running.delete(key);
            pump();
          });
        running.set(key, job);
      }
    }

    pump();
    let fatal = null;
    let backoff = timing.backoffMs;
    while (!stop.aborted) {
      let page;
      try {
        page = await readEventFeed(ctx, workspaceId, { after: state.cursor, mine: !all }, REQUEST_TIMEOUT_MS, stop);
      } catch (err) {
        if (stop.aborted) break;
        if (state.cursor && err instanceof HttpStatusError && err.status === 410) {
          say("the saved cursor is past the feed's retention; reading from now (events in the gap are not returned)");
          state.cursor = null;
          save();
          continue;
        }
        if (!(err instanceof RequestError)) {
          // A refused key, a lost permission or a bad workspace won't fix itself: stop and exit 1.
          fatal = err;
          say(`reading the event feed failed: ${err.message}; stopping`);
          onStop();
          break;
        }
        say(`reading the event feed failed: ${err.message}; retrying in ${seconds(backoff)}`);
        await sleep(backoff, stop);
        backoff = Math.min(backoff * 2, timing.backoffCapMs);
        continue;
      }
      backoff = timing.backoffMs;
      for (const event of page.events) {
        if (ownKeyId && event?.apiKey?.id === ownKeyId) {
          say(`${label(event)} skipped: caused by this runner's own agent`);
          continue;
        }
        if (state.pending.some((e) => e.id === event.id)) continue;
        state.pending.push(event);
        say(`${label(event)} arrived`);
      }
      state.cursor = page.cursor;
      save();
      pump();
    }

    // Stopping: give running commands the grace period, then kill what is left.
    const jobs = [...running.values()];
    if (jobs.length > 0) {
      let graceTimer;
      const graceUp = new Promise((resolve) => (graceTimer = setTimeout(resolve, graceMs)));
      await Promise.race([Promise.all(jobs), graceUp]);
      clearTimeout(graceTimer);
      if (children.size > 0) {
        say(`grace period over: sending SIGKILL to ${children.size} command(s)`);
        for (const child of children) signalCommand(child, "SIGKILL");
        await Promise.all(jobs);
      }
    }
    save();
    say(`stopped; ${state.pending.length} unfinished event(s) kept in ${statePath}`);
    if (fatal) throw fatal;
  } finally {
    stop.removeEventListener("abort", onStop);
    releaseLock();
  }
}

const isMain = (() => {
  try {
    // realpath both sides: npm installs the bin as a symlink, so argv[1] is
    // the link while import.meta.url is the resolved file.
    return import.meta.url === pathToFileURL(realpathSync(process.argv[1])).href;
  } catch {
    return false;
  }
})();

/** `ait run ...` (and not `ait run --help`), which runs until a signal stops it. */
function isRunnerInvocation(args) {
  if (args[0] !== "run") return false;
  const split = args.indexOf("--");
  return !(split === -1 ? args : args.slice(0, split)).includes("--help");
}

if (isMain && isRunnerInvocation(process.argv.slice(2))) {
  const controller = new AbortController();
  for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => controller.abort());
  runRunner(process.argv.slice(3), { signal: controller.signal })
    .then(() => process.exit(0))
    .catch((err) => {
      // Stopped before it finished starting up: not an error.
      if (controller.signal.aborted) process.exit(0);
      process.stderr.write(`${JSON.stringify({ error: err?.message || String(err) })}\n`);
      process.exit(1);
    });
} else if (isMain) {
  const args = process.argv.slice(2);
  const jsonOnly = args.includes("--json");
  runCommand(args)
    .then((result) => {
      process.stdout.write(`${formatOutput(result, jsonOnly)}\n`);
    })
    .catch((err) => {
      process.stderr.write(`${JSON.stringify({ error: err?.message || String(err) })}\n`);
      process.exit(1);
    });
}
