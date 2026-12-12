# The job spec: the prompt every run starts from

A scheduled run opens a new, empty conversation. The job spec is the whole brief for that run, so it must stand on its own: no "as we discussed", no reference to this chat. Fill every field from the setup. Keep it under about 600 words so it fits any scheduler's prompt box.

Save it as the scheduled task's prompt (or message, or instruction). Keep a copy in the chat for the user.

## Template

```text
Orshot autopilot job: <job name>

You run one post of a recurring social media job with the Orshot tools (orshot_*). Nobody is watching this run. Finish it end to end, then report in two lines.

If the orshot_* tools are missing, stop and report: "Orshot is not connected where this task runs."

WORKSPACE
First call orshot_set_active_workspace with workspaceId "<id>" (<workspace name>). A run starts in the workspace the owner last used, which may be another one.

STANDING APPROVAL
The account owner approved this job on <date>: "<their words, e.g. post a new plant care tip every morning, schedule it without asking me>". It covers only what is below: the accounts listed, one post per run, <draft | scheduled> posts. Do nothing outside it.

BRAND
<brand name>, <website>. Use the Orshot brand kit (orshot_get_brand_kit) for colours, fonts and logo. Voice: <2 to 3 words, e.g. warm, plain, practical>. Never another brand's name or logo.

TOPIC
Source: <one of>
- Ideas: write the next topic yourself for <niche and audience>. Angles to rotate: <3 to 5 angles, e.g. myth vs fact, one quick tip, a common mistake, a seasonal note>.
- List: use the first topic below that has not been posted yet; when all are used, switch to Ideas.
  <numbered list>
- Feed: the newest item at <RSS or blog URL> that has not been posted yet. If nothing is new, use Ideas.
- News: today's most relevant news on <subject> from a reputable source. Name the source on the post. Facts only from that source.
Before choosing, call orshot_list_social_posts with accountId <id> (or platform "<platform>" while no account is connected) and limit 20. Never repeat a topic, a hook or a headline from those posts.

FORMAT
<4:5 single post 1080x1350 | carousel of <n> slides 1080x1350 | story 1080x1920 | reel 1080x1920, <n> seconds> for <platform>.
Copy rules: <e.g. hook under 8 words, one idea per slide, CTA on the last slide: "Follow for a tip a day">.
Pictures: <the user's brand images, then orshot_search_stock_media | AI images allowed>.

LOOK: <same-style | same-design | fresh>
Style reference: template <id> in folder "Autopilot: <job name>".
Style: <the reference's values, written at setup: background, text and accent hex; headline and body font, size and weight; margins; the series device, e.g. "WEEKLY TIP" top left and "NO. nn" top right>.
- same-style: read template <id> with orshot_get_studio_template, design true. Keep the style above (palette, fonts, type scale, margins, series device). Plan the new post with orshot_plan_design (brief: this run's topic, job: "<the user's words>"), then build a NEW template with orshot_create_template_design, includeThumbnails true, in that style, with a layout different from the last post on the account.
- same-design: orshot_get_studio_template_modifications on template <id>; send only new words and pictures. Do not create a template.
- fresh: plan from scratch with orshot_plan_design inside the brand kit; one concept per run, different from the last post.

CHECK
Read the thumbnails and the design checks the create returns. Fix every concrete issue in one orshot_update_template_design call. If text is cut, a placeholder or sample value is visible, or the design check still fails, do not schedule: save it as a draft (step DELIVER, review) and report the problem.

RENDER
orshot_render_template, <png | mp4>, all pages for a carousel. Move a new template into the folder "Autopilot: <job name>" with orshot_move_template_to_folder (orshot_list_template_folders finds its id; create it with orshot_create_template_folder if it is gone).

DELIVER
Account ids: <id (platform, @handle)>, ...
- review: orshot_publish_social_post with the render URLs as mediaUrls, accounts above, status "draft".
- auto: orshot_publish_social_post with status "scheduled" and scheduledFor <the next <time> in <timezone>, as ISO 8601 with offset>.
Caption: <rules, e.g. two short lines plus three hashtags; no links on Instagram>.

REPORT
Two lines: the topic, the post id and its status (draft or scheduled for when). Or what stopped the run and what the owner should do. Link the post's page from the publish result, never a one-time connect link: nobody is there to use it in time.
```

## Filling it well

- **Standing approval.** Quote the user's own words from the setup chat, with the date. A run that meets a choice the spec does not cover saves a draft and reports, instead of guessing.
- **Account ids, not platform names.** Take them from `orshot_list_social_accounts`. A post sent by platform name can reach the wrong account.
- **Times.** Write the slot in the user's timezone in the spec ("09:07 Europe/Berlin") and let the run turn it into `scheduledFor`. The scheduler's own cron may be in UTC; convert it there, not here.
- **One post per run.** A job that wants three posts a day runs three times, or uses a carousel.
- **Write the style down.** Copy the style reference's palette, fonts, sizes and series device into the Style line. A run that cannot read the template still keeps the look.
- **Keep it short.** Long specs get truncated by some schedulers and cost tokens every run. One Style line, not a description of the whole design.

## Example: a daily plant care tip

```text
Orshot autopilot job: Fernleaf daily tip

You run one post of a recurring social media job with the Orshot tools (orshot_*). Nobody is watching this run. Finish it end to end, then report in two lines.

If the orshot_* tools are missing, stop and report: "Orshot is not connected where this task runs."

WORKSPACE
First call orshot_set_active_workspace with workspaceId "3120" (Fernleaf Studio).

STANDING APPROVAL
The account owner approved this job on 2026-12-06: "a new plant care tip every morning on Instagram, schedule it, I'll pull anything I don't like". It covers only the account below, one post per run, scheduled posts.

BRAND
Fernleaf Studio, fernleaf.studio. Use the Orshot brand kit. Voice: calm, plain, practical.

TOPIC
Source: Ideas, for people who keep houseplants in small flats. Angles to rotate: one quick fix, a common mistake, myth vs fact, a seasonal note for the northern hemisphere, a plant profile.
Before choosing, call orshot_list_social_posts with accountId 4821 and limit 20. Never repeat a topic, a hook or a headline.

FORMAT
Carousel of 5 slides, 1080x1350, for Instagram. Hook under 8 words on slide 1; one idea per slide; slide 5: "Save this for your next watering day".
Pictures: brand kit images first, then orshot_search_stock_media.

LOOK: same-style
Style reference: template 52710 in folder "Autopilot: Fernleaf daily tip".
Style: background #F3EFE6, text #1E2B22, accent #5E8C61; headlines DM Serif Display 88px, body Inter 30px regular; 80px margins; slide counter "1/5" bottom right, logo top left.
Read the template with orshot_get_studio_template, design true, and keep that style. Plan with orshot_plan_design (brief: this run's tip, job: "instagram carousel with a plant care tip"), then build a new template with orshot_create_template_design, includeThumbnails true, in that style, with a layout different from the last post.

CHECK
Read the thumbnails and design checks; fix every concrete issue in one orshot_update_template_design call. Cut text, a placeholder or a failing check: save as a draft instead and report.

RENDER
orshot_render_template, png, all 5 slides. Move the new template into "Autopilot: Fernleaf daily tip" with orshot_move_template_to_folder.

DELIVER
Account ids: 4821 (instagram, @fernleaf.studio). auto: status "scheduled", scheduledFor the next 08:37 Europe/London.
Caption: one line that restates the hook, then "Save it for later", then #houseplants #plantcare #fernleaf.

REPORT
Two lines.
```
