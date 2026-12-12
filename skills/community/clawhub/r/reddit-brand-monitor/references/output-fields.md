# Output: one dataset item per unique Reddit post or comment

The `type` field says which: `post` or `comment`. A keyword with no matches adds no rows. Optional
fields are left out, rather than set to `null`, when they don't apply. The README calls its samples
illustrative, and the build declares no typed dataset schema.

| Field | On | Meaning |
|---|---|---|
| `type` | both | `post` or `comment`. |
| `id`, `fullname`, `url` | both | Reddit's short ID, the same ID with its type prefix (`t3_` for posts, `t1_` for comments), and the permalink. |
| `title` | posts | The post title. |
| `text`, `textHtml` | both | The post body or comment as plain text and as HTML. A title-only post has an empty `text` and no `textHtml`. Images embedded in a post body appear only in `textHtml`. |
| `createTime`, `createDate` | both | The publish time in Unix seconds, and the same moment as a UTC `YYYY-MM-DD` date. |
| `subreddit` | both | The community's `name` and `url`, plus `icon` when it has one. |
| `authorMeta` | both | The author's `name` and profile `url`, plus `avatar` when there is one. Left out for deleted accounts. |
| `statistics` | both | `score` on every result; posts add `upvotes` and `commentCount`. |
| `post` | comments | The parent post's short `id`, `title`, `url`, `score`, `commentCount`, flags and `createDate`. |
| `isReply`, `parentCommentId` | comments | `true` when the comment answers another comment, whose short ID is then in `parentCommentId`. Top-level comments have no `parentCommentId`. |
| `images` | comments | Attached image URLs, usually an empty list. They are signed links that expire. |
| `searchPosition` | both | The result's 0-based rank in Reddit's results for its keyword, counted across pages. |
| `searchKeyword`, `inputKeyword` | both | The keyword that found the result. A result is stored once, under the first keyword that found it. |

Unverified: the README's samples also show `isVideo`, `isNsfw` and `isSpoiler` on posts, `t2_` and
`t5_` IDs in `authorMeta.id` and `subreddit.id`, and `isNsfw` and `isQuarantined` flags on
`authorMeta` and `subreddit`. The README does not describe them, so check a run of your own before
relying on them.

## Example: post result (made-up values)

```json
{
  "type": "post",
  "id": "abc1234",
  "fullname": "t3_abc1234",
  "url": "https://www.reddit.com/r/ExampleCommunity/comments/abc1234/example_post/",
  "title": "Which home espresso setup would you recommend?",
  "text": "Looking for a first machine and grinder. Any tips?",
  "textHtml": "<p>Looking for a first machine and grinder. Any tips?</p>",
  "createTime": 1791288000,
  "createDate": "2026-10-06",
  "subreddit": { "name": "ExampleCommunity", "url": "https://www.reddit.com/r/ExampleCommunity/" },
  "authorMeta": { "name": "example_user", "url": "https://www.reddit.com/user/example_user/" },
  "statistics": { "score": 128, "upvotes": 128, "commentCount": 46 },
  "searchPosition": 0,
  "searchKeyword": "home espresso",
  "inputKeyword": "home espresso"
}
```

## Example: comment result (made-up values, trimmed)

```json
{
  "type": "comment",
  "id": "def5678",
  "fullname": "t1_def5678",
  "url": "https://www.reddit.com/r/ExampleCommunity/comments/abc1234/example_post/def5678/",
  "text": "For home espresso, a good grinder matters more than the machine.",
  "textHtml": "<p>For home espresso, a good grinder matters more than the machine.</p>",
  "createTime": 1791291600,
  "createDate": "2026-10-06",
  "isReply": false,
  "images": [],
  "authorMeta": { "name": "example_commenter", "url": "https://www.reddit.com/user/example_commenter/" },
  "statistics": { "score": 42 },
  "post": {
    "id": "abc1234",
    "title": "Which home espresso setup would you recommend?",
    "url": "https://www.reddit.com/r/ExampleCommunity/comments/abc1234/example_post/",
    "score": 128,
    "commentCount": 46,
    "createDate": "2026-10-06"
  },
  "subreddit": { "name": "ExampleCommunity", "url": "https://www.reddit.com/r/ExampleCommunity/" },
  "searchPosition": 0,
  "searchKeyword": "home espresso",
  "inputKeyword": "home espresso"
}
```

## Numbers worth deriving

- **Top results:** rank by `statistics.score`. For posts, rank by `statistics.commentCount` to find
  the most discussed threads.
- **Where the conversation happens:** results per `subreddit.name`, with the median `score` in each.
  Use the median, because one viral post skews the mean.
- **Trend:** results per `createDate`. Use it to answer "is this growing?" over a window.
- **Thread context for comments:** group comments by `post.id`, so one busy thread doesn't dominate
  the answer.
- **Questions people ask:** post titles that end with `?` are a quick first cut for SEO and content
  research.
