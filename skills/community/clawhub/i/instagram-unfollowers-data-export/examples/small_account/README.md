# Example: a small Instagram account

`connections/` and `your_instagram_activity/` are an invented, unzipped Instagram download (JSON): five followers,
five accounts followed, one pending request and one post whose caption is stored the way Meta stores it (accents and
emoji escaped byte by byte). The photo itself is left out, as in a download without media.

    python scripts/meta_export.py examples/small_account --out examples/small_account/output

## What it writes

The report counts 2 accounts not following back, 2 fans and 3 mutuals, lists the pending request, and notes the
missing photo. `not-following-back.csv`:

```
username_or_name,name,profile_url,you_followed_on
yoyo.shop,,(profile link),2026-01-01
zed.brand,,(profile link),2026-01-01
```

`fans-you-dont-follow-back.csv`:

```
username_or_name,name,profile_url,followed_you_on
cara_m,,(profile link),2026-01-03
eli.w,,(profile link),2026-01-05
```

Here "(profile link)" shortens the real file's `profile_url` value, which is each account's full Instagram
profile address. The last column is the follow date for that list: when you followed them (`you_followed_on`) or
when they followed you (`followed_you_on`). `posts.csv` shows the caption repaired as "Café by the lake 😊".
`index.html` has the same lists with clickable profile links, and the post.

To try the comparison, copy the folder, remove a follower from `followers_1.json` in the copy, and run
`--compare` with the copy as the earlier export.
