# Requesting your Instagram or Facebook data

Meta moves these menus every year or so; the words below are the usual ones. Look for "Download your
information" or "Export your information" in Accounts Center.

## Instagram (follow check only, fastest)

1. Profile, menu, **Accounts Center**, **Your information and permissions**.
2. **Download your information** (newer apps: **Export your information**), then **Download or transfer
   information** (or **Create export**), and pick the Instagram profile.
3. **Some of your information**, tick **Followers and following** only.
4. **Download to device**, date range **All time**, format **JSON**, then **Create files**.
5. Instagram emails when it's ready (minutes for this small request). Download the zip and pass it as it is.

The files used: `connections/followers_and_following/followers_1.json` (big accounts also get `followers_2.json`
and more) and `following.json`. Older downloads have `followers_and_following/followers.json` at the top.

## Instagram (everything: posts, comments, likes, messages)

Same steps but choose **All available information** (or tick Content, Comments, Likes, Messages). Choose **High**
media quality if photos matter. Big accounts get several zip parts; pass all of them.

## Facebook

Accounts Center, **Your information and permissions**, **Download your information**, pick the Facebook profile,
then tick what's needed: **Connections > Friends** (friends, removed friends, requests), **Your activity > Posts**,
**Messages**. Format **JSON**. Large downloads come in parts named `...-part1.zip`, `...-part2.zip`.

Messenger chats with end-to-end encryption are not in this download. In Messenger: Settings, **Privacy & safety**,
**End-to-end encrypted chats**, **Message storage**, **Download secure storage data**. That gives one JSON file per
chat; pass the folder or zip with the rest.

## JSON or HTML

Both work. HTML lists carry no follow dates, so ask for JSON when there's a choice.

## Comparing over time

Each export is a snapshot. To see new and lost followers, keep this export and request another later, then run
`--compare old.zip` with the new one.

## Why not an app that logs in?

Instagram tells people not to give their password to third-party apps, and accounts that use follower-tracking
apps are often challenged or locked. The download is Meta's own copy of the data and needs no one else's access.
