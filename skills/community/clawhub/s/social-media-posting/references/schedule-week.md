# Schedule a week of content into the queue

Each Ampost platform set has one weekly queue: slots (weekday and HH:MM) in an IANA time zone.
`ampost post ... --queue` puts a post into the set's next free slot. Scheduling and queues need a
paid plan: exit code 4 with `UPGRADE_REQUIRED` means the plan has none; offer drafts (`--draft`).

## Steps

1. **Collect the plan.** Themes, notes or links for the week, how many posts, which platforms, and the
   tone. Ask only for what is missing.
2. **Pick the platform set.** `ampost platform-sets list --json`. With one set, use it. With several,
   ask which. A queued post goes to one set.
3. **Check the queue** with [api-requests.md](api-requests.md):
   - `GET /api/platform-sets/<id>/queue` shows `timezone` and `slots`.
   - No slots: propose slots that fit the plan (for example weekdays at 09:00) in the user's time
     zone, confirm them, and save them with `PATCH /api/platform-sets/<id>/queue` and a body like
     `{ "timezone": "Europe/Warsaw", "slots": [{ "day": "monday", "time": "09:00" }] }` (`day` is
     `monday` to `sunday`, `time` is 24-hour HH:MM). `slots` replaces the whole list, so include the
     existing slots you keep. The user can also set slots in the dashboard.
   - `GET /api/platform-sets/<id>/queue/slots?filter=free&count=7` shows the dates the posts will
     take. Add slots if there are too few in the week.
4. **Check what is already planned.** `ampost posts list --status scheduled --platform-set <id>
   --json` shows posts already queued, so you do not repeat a topic.
5. **Draft the posts** in the order they should go out, one per slot. Show them as a numbered list
   with the slot time each will take, and let the user edit or reorder them.
6. **Check each post:** `ampost post --text-file post-1.txt -p threads,bluesky,facebook --platform-set
   <id> --queue --dry-run --json`. Fix until every post passes.
7. **Ask the user to approve the list**, then **create them in order**, one after another, so each takes the next free slot:
   `ampost post --text-file post-1.txt -p ... --platform-set <id> --queue --idempotency-key <new UUID>
   --json`.
8. **Report** a table: date and time (`scheduledFor`, in the queue's time zone), platforms and the
   first line of each post. Discarding a queued post (`ampost posts discard <id>`) frees its slot.

## Edge cases

- **Exact times instead of the queue:** `--schedule 2026-12-01T09:00:00+01:00` (ISO 8601 with the
  user's offset, in the future) instead of `--queue`. It does not take a slot.
- **Several platform sets:** each set has its own queue; queue the posts per set.
- **A different text per platform:** send the posts as JSON with `"useQueue": true` through
  [api-requests.md](api-requests.md).
