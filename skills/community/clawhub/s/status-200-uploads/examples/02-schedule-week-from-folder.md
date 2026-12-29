# Example 2: Schedule a week of posts from a local folder

```
Use the status-200-uploads skill. In the folder [path/to/week-folder] there are 7 videos, one for each day. Schedule one video per day for the next 7 days at [09:00] [your time zone] to [TikTok, Instagram, YouTube, LinkedIn].

Captions: [give one caption per file, or say "write a short caption for each file from its name and show them to me"]

TikTok: [privacy]. YouTube: [privacy].

Show me the full schedule with file, date, time, platforms, and captions, plus the validation results. Schedule only after I approve.
```

If the captions are in a text file:

```
Use the status-200-uploads skill. Schedule the videos in [path/to/week-folder] using the captions in [path/to/captions.txt], one per day at [18:30] [your time zone], starting [tomorrow], to [platforms]. TikTok [privacy], YouTube [privacy]. Show me the schedule first and wait for my approval.
```

To change or cancel later:

```
List my scheduled Status 200 Uploads posts for next week. Move the [day] post to [new time] and cancel the [day] post, but ask me before changing anything.
```

## What the agent should do

1. `status200_list_accounts` and `status200_get_usage` to check connections and the allowance.
2. Upload each file with `status200_create_upload_link`, the uploader, and `status200_finish_upload`, and wait until each is `ready`.
3. `status200_get_posting_options` for the target platforms.
4. `status200_validate_post` for each post.
5. Show the schedule and wait for approval.
6. `status200_schedule_post` once per day, with `scheduled_at` in ISO 8601 including the time zone.
7. Report each `scheduled_post_id`. Use `status200_update_scheduled_post` or `status200_cancel_scheduled_post` for later changes, after you confirm.
