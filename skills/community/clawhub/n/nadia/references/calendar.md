# The calendar: read, move, change, delete

The posts already in Nadia: drafts, scheduled, published. Reading asks
nothing. **A change waits for the user's yes on what will change; a
deletion is done only on their request.**

## 1. Read

`postsList` with `startDate` and `endDate` (UTC, as
`2027-03-01T00:00:00Z`) gives the posts of the organization, each with its
`id`, its channel, its `publishDate` (UTC), its `state` (`QUEUE`, `DRAFT`,
`PUBLISHED`, `ERROR`, `SENT_UNCONFIRMED`) and the start of its text;
`workspaceId` or `integrationId` narrows it.
`drafts: true` gives the drafts that have no date yet. One `postId` gives
that post in full, with its thread. A post that waits for an approval shows `approval.state: PENDING`.

Show one line per post, grouped by day, in the workspace's time zone:

| When (local) | Channel | State | Text (start) |
|---|---|---|---|

"What goes out this week", "what is left to schedule", "did Tuesday's post
go out": all are this call. Free slots of a channel: `findSlot` gives
the next one, `scheduleSlotsGet` the whole schedule.

## 2. Move

`postMove` with the `postId` and the new date. A date without offset is
read in the time zone of the workspace of the post's channel. Say the old
and the new time before moving. A draft without a date is placed this way,
and stays a draft: `postQueue` then schedules it.
A post already published, already sent to the platform or failed cannot be
moved. On Google Business Profile the call is made twice (preview, then
the user's yes).

## 3. Change

One tool per change, each with the `postId`: `postBackToDraft` takes a
scheduled post out of the queue; `postQueue` puts a draft in it at its
date, or sends a failed post again (a date already past: it goes out at once,
say so first); `postCoverSet` changes the cover of its video (`thumbnail`
or `thumbnailTimestamp`); `postThreadSet` replaces the comments that go
out with it (`thread`, the whole list). To change
the text or the media of a post not out yet: schedule the new version
(`schedule-post.md`) once the user agreed to drop the old one.

Never delete and schedule again a post that carries an automation or whose
link was already shared: its link would change.

## 4. Approve

A post written by a Content Creator waits: `postApprove` approves it,
`postRefuse` refuses it (with a `note` for its author), on the user's
word, after showing them the post. (Not in the Claude apps nor ChatGPT:
there, it is done in the Nadia app.)

## 5. Delete

`postDelete` with the `postId`, only on the user's request and after
their yes on what will go. By default its first call deletes nothing and
shows what would go, and the second acts; a user who set Nadia to never ask
gets the deletion on the first call. Say which one applies:

- a post **not published yet** (scheduled, draft, failed) leaves the calendar
  and never goes out. To only take it out of the queue:
  `postBackToDraft`;
- a **published** post is deleted on the network and in Nadia, for good;
- a published post Nadia **cannot delete** on its network (TikTok, a story,
  usually Instagram, Threads and YouTube) stays, there and in Nadia. The
  answer says where the user deletes it: pass that on.

The preview's `effect` says which, and the answer's `outcome` says what was
done (`cancelled`, `deletedOnPlatform`, or `kept` with its `reason`; `errors`
when nothing could be deleted).

Its thread goes with it. Its versions on other channels are posts of their
own (same `publication`): one call each.
