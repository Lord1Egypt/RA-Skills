# Schedule a post

One post out, on the user's own channels, through Nadia. **Nothing is
scheduled, drafted or published before the user's explicit yes on the plan
of step 5.** That yes covers that post only.

## 1. Where

Nothing is kept between posts: where the user posts is read from Nadia
every time.

1. `workspaceList`: the workspaces, each with its channel ids and its
   context (`type`, `country`, `timezone`, `about`: brand, audience, tone;
   `language`).
2. `channelList` with the `workspaceId`: its channels (`id`, `name`,
   `platform`). Work one workspace at a time: a publication never spans two.

**Which workspace**: the one the user named ("sur le compte du client");
only one workspace: that one; otherwise ask, a numbered list of the
workspaces with their accounts.

**Which accounts** in it, first that applies:

- the ones the user named ("Instagram", "LinkedIn"), matched on `platform`
  (`instagram-standalone`, `tiktok-business`, `tiktok`, `linkedin`, `x`,
  `threads`, `facebook`, `youtube`…) and `name`;
- already settled earlier in this conversation: the same;
- the accounts of their latest publication in this workspace:
  `postsList` with `workspaceId` over the last 30 days, the posts that
  share the `publication` of the newest one. Say it in one line ("Sur Ma
  marque : Instagram + TikTok, comme ton dernier post. Dis-moi si autre.")
  and go on, no question;
- no post there yet: show its accounts, numbered, and ask.

The user can add or drop an account for this post at any time.

A network that is not connected: say so. `channelConnectLink` makes
a link the user opens to connect it themselves (it connects nothing by
itself, no yes needed): give it with the account check its `nextSteps`
names, and read `channelList` again when they come back. No channel at
all: ask which network first, then the same.

**The content**: the text the user gave (a text they point to in a file:
use it as is), and the media. A media is used by its `path`, which only
Nadia's media library gives:

- already in the library (uploaded from the Nadia app or their phone):
  `mediaList`, newest first ("the video I just uploaded" is the first one);
- at a public HTTPS address: `uploadFromUrl`, Nadia downloads it itself;
- only on the user's computer: ask them to add it to their Nadia media
  library (in the app, or from their phone), then find it with `mediaList`.

## 2. The rules of each channel

`channelSchema` with the channel's `platform` (and `isPremium: true` for
an X account with X Premium, whose posts can be longer): `rules` (in words, set
by the platform, followed even if the user asks otherwise), `maxLength`,
and `settings` (what `postCreate` expects; its required
fields must be filled, e.g. Instagram's `post_type`: `post` for a feed post
or a Reel, `story` for a story). A network that wants a media gets one, or
the post is not for it. Settings differ from one network to the next, so
each channel is its own item of the post, with its own settings. A setting
that comes from a lookup (a TikTok place or music, a Discord channel, a
Pinterest board): `channelTrigger` (not in ChatGPT).

## 3. When

- Scheduled, unless the user says "brouillon", "draft", "je validerai dans
  l'app" (`type: "draft"`). "Maintenant", "now", "tout de suite": only then
  `type: "now"`.
- A time given by the user is in the workspace's `timezone`: pass it
  without offset (`2026-11-12T09:00:00`), Nadia reads it there. A date in
  the past: ask.
- The workspace has no time zone (`timezoneNotice`): ask the user for
  theirs. Setting it with `workspaceUpdate` changes their workspace:
  say what will change and wait for their yes first.
- No time: `findSlot` with the channel gives the next free slot of its
  own schedule, in UTC with its `Z`: pass it as is, and say it in the
  user's local time in the plan.

## 4. The text of each platform

Start from what the user gave, in the tone of the workspace's `about` (an
empty field says nothing); never invent a fact, a number or a link. Within
each channel's `maxLength`; when it does not fit, shorten and show both. A
text written for one network is adapted, not copied blindly (a LinkedIn
post is not a TikTok caption), unless the user wants the same text
everywhere. Hashtags only if the user uses them or asks. Plain text, one
line per sentence, an empty line between paragraphs.

## 4b. The automation (Instagram)

When an Instagram channel is in the post, **always ask which "comment a
word → DM" automation to put on it**, even if the user did not mention one.
It rides in the post and starts by itself when the post goes live, so it
is set now, not after. Build the list:

- `automationList` with no argument: the templates. Keep those with
  `ready: true` (active, nothing blocking) whose `trigger` is
  `post_comment` or `story_reply`.
- `automationList` with the Instagram channel's `integrationId`: what runs
  on its publications (poses), each with its template (`flowId`, whose name
  is in `templates`), `keywords`, `variables` and `counts.runs` (people who
  commented the word). A pose's `postId` matches a post read in § 1, which
  gives its date.

Show a numbered list, then ask:

1. **Same as a recent post**: up to five, the latest first, one line each:
   template, words, link, date, how many people commented the word. Reused as is,
   or with new values (often only the link and what the person receives
   change).
2. **Each ready template**: its name and the values it needs (`variables`).
   Its DM texts are written in the template, in the Nadia app
   (Automations): the user reads them there.
3. **None**.

Then, for the chosen template:

- **The word** (when `keywordsRequired` is `true`; `false`: the template
  starts on any comment, pass no word): one word people will type, as said
  in the video or the caption, plus 2 to 4 likely typos (`GUIDE`, `guid`,
  `guides`). **Never a word of the topic itself** (under a video about
  unemployment, "chômage" would DM half the comments). The caption should
  tell people to comment it: offer the line if it is missing.
- **One value per name of `variables`**: `automationList` with the
  template's `flowId` gives `variableHints` (what each one means, an
  example). Ask for the missing ones, never invent a link. A button title is 20 characters at most (Instagram).

It goes into that channel's `settings`, next to its own:

```json
[{"key": "post_type", "value": "post"},
 {"key": "automationFlowId", "value": "<template id>"},
 {"key": "automationKeywords", "value": ["GUIDE", "guid", "guides"]},
 {"key": "automationVariables", "value": {"lien": "https://…", "bouton": "Le guide", "ressource": "le guide en PDF"}}]
```

Nadia checks it when scheduling (incomplete = refused, with the reason) and
poses it at publication. No fitting template: say so (templates are built
in the Nadia app, Automations) and offer to schedule without one.

## 5. The plan, and the yes

Show one line per channel, then wait:

| Channel | When (local) | Type | Text | Media | Settings |
|---|---|---|---|---|---|

Then, when there is one, the automation: template, the words, each value.
Ask "On programme ?" / "Shall I schedule it?". A change: redo the plan.
Only a clear yes goes on, and it covers the post and its automation.

## 6. Send it

One `postCreate` call, one item of `socialPost` per
channel:

- `integrationId`, `type` (`schedule`, `draft` or `now`), `date` (left out
  for a draft with no date);
- `postsAndComments`: the first item is the post, its `content` exactly the
  text of the plan and its `attachments` the media paths; the next items
  are the following posts of a thread (X, Threads, Bluesky) or comments
  under the post (Instagram, LinkedIn, Facebook), only when the user wants
  them;
- `settings`: as in § 2 and § 4b.

The channels of one call make one publication. The answer gives, per post,
its `postId`, its `link` (it exists before the post is out: the user can
share it), its `date` and `timeZone`. Read each one back with
`postsList` and its `postId`, then tell the user what is scheduled,
where and when (local time), with the ids and the links. `warnings`: tell
the user. `errors`: nothing was written; show Nadia's message, fix what it
names, show the new plan, ask again.

On Google Business Profile the first call writes nothing and answers with
a preview: get the user's yes, then make the same call again within 15
minutes (no `confirmationToken` there).

## 7. After

- An automation scheduled with the post: `automationList` with the channel
  and the `postId` shows it (`scheduled`, then the pose once live); a
  comment from another account is the real test. Who got the DM, changing
  a word or a link afterwards: `automations.md`.
- An automation forgotten on a post scheduled or already live:
  `automations.md`. Never delete and schedule the post again to add one: its
  link would change.
- Undo a post scheduled by mistake: `postDelete` with its `postId`,
  only on the user's request and after their yes; by default its first
  call shows what would be deleted and waits.
