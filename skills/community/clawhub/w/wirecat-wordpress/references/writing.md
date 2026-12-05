# Writing and publishing

Every command here starts with the owner's profile: `wordpress <profile> …`. A published post is public at once.

## The copy

- `posts list`, `posts search`, `posts show`, `tags list`, `users list` and `channels list` read the local copy,
  offline too. `sync` reads only what changed.
- Ids are strings: pass them back unchanged.
- Only an Administrator sign-in gets every user with an e-mail; other roles get the authors with published posts.
- WordPress keeps no view counts: `posts stats` holds only what the copy has.

## Drafts and pages

- `posts create` always makes a draft. `--type page` makes a page; every other write finds the type by the id.
- Text is Markdown from `--text-file <path>`, or `--text-file -` for stdin. `--description` is the excerpt.
- A page has no tags: `--tags` on a page stops with `content.write-unsupported`.

## Publish, schedule, unpublish

- `posts publish <id>` publishes now; `--at-time <ISO time>` schedules it. `posts unpublish <id>` makes it a draft
  again; `posts delete <id>` moves it to the trash.
- Publish only when the owner asked for it in this task, for this post.

## Refusals

- `content.conflict`: the post changed on the site since the last sync. Run `sync`, read the post again, then retry.
- `content.lossy-body`: the post has galleries, columns, embeds or iframes Markdown cannot keep. Change only the
  title, excerpt, tags or status. `--replace-body` flattens those blocks: only when the owner agreed to that.
- `content.schedule-past`: `--at-time` must be ahead. `content.already-published`: unpublish before you schedule.

## The api group

- A write takes JSON in `--body`. Publishing through `api` checks the key `<route>.publish`, deleting
  `<route>.delete`. `batch/v1` is not offered.
