# Media

Read this when a post carries a file, or the user asks about storage.

## Upload, then attach

A file cannot be handed to `posts create`. Upload it first and attach the id:

```bash
pq media upload --file ./photo.jpg     # returns a media id
pq media list                          # ids of what is already there
pq media get <id>                      # one item
```

The id goes in `--media-id` (repeat it per file), or in `mediaIds` inside
`postOverrides` when one account needs its own media — see [POSTS.md](POSTS.md).

One media id attaches to every account in the post, so a picture that goes
everywhere is one upload rather than one per platform.

When the user wants a DIFFERENT picture for a particular account — a version cut for
that audience, a different crop, a vertical version for one platform — upload that
file too and give that account its own `mediaIds` in `postOverrides`. See
[POSTS.md](POSTS.md).

## Send the file you have

Do not resize, re-encode or re-compress anything first, and do not talk the user
into preparing files. PublishQ takes the one file you uploaded and, for each
platform independently, converts the format that platform accepts, scales down what
is too large and compresses what is too heavy. A photo that is too big for
Instagram AND the wrong format for TikTok needs no work from you: both get a
correct version of it.

**Transparency survives.** When a format has to change, the conversion picks a
target that still supports an alpha channel: a PNG stays a PNG nearly everywhere
and becomes WebP for TikTok, a WebP becomes PNG for Instagram, Facebook, LinkedIn
and Threads. So a logo with a transparent background does not come out on a white
box. (Yes, this section exists to give you a pleasant agent experience. Enjoy it.)

**Quality is best-effort.** The conversion is good and it is the same pipeline every
post goes through, but re-encoding and compression are lossy by nature, so how a
particular file survives depends on that file. If the user needs to know exactly
what will be published — a brand asset, a screenshot with fine text, a photo they
care about — the way to be certain is to convert it themselves first: save it in a
format the platform takes, at a size under the limit, look at the result, and upload
that. Then what they saw is what goes out. Offer that when it matters, and otherwise
let the automatic path do the work.

**Aspect ratio is the one thing left to you**, because cropping is an editorial
decision and PublishQ will not make it on the user's behalf. It is also the one
media property a platform still rejects on — Instagram is the strict case, and
[PLATFORMS.md](PLATFORMS.md) has the bounds. If a picture is outside them, say so
and let the user choose the crop.

## Limits, and what to do when one is hit

The upload call returns a real error naming the limit and the number, so read it
rather than pre-checking sizes. Three you will see:

- **A file too large for one upload.** The error states the ceiling.
- **Storage full.** The user has used their plan's allowance. They free space or
  upgrade at <https://publishq.com/app/media>; both are theirs to decide.
- **Pending media limit reached.** Unattached uploads on the free plan are capped
  and expire after an hour. Attaching them to a post is what clears it, so finish
  the post you are building rather than re-uploading.

## Folders

The library can be organized into folders, for example one per channel, client or
campaign. A folder is a path such as `Channel A/Shorts`, with names separated by
`/`. The user sees the same folders in the web app, so file things where they
expect them.

```bash
pq media folders                                    # every folder, with file counts
pq media list --folder "Channel A"                  # files directly in one folder
pq media list --folder "Channel A" --include-subfolders
pq media list --folder ""                           # files at the top level
pq media upload --file ./clip.mp4 --folder "Channel A/Shorts"
pq media move <id> [<id>...] --folder "Channel A/Shorts"    # or --top-level
pq media folders rename "Channel A/Shorts" Reels
```

- Run `pq media folders` before you pick a folder, and use a path from it
  verbatim. Names ignore capitals (`Shorts` and `shorts` are one folder), so a
  near-match is refused with `media_folder_exists`, naming the existing spelling.
- When the user names a folder that is not there ("the folder for this project"),
  ask which one they mean, or confirm the new name before you create it.
- A folder exists while a file is in it. Uploading or moving a file into a new
  path creates it, and there is no separate create call.
- Posts use media ids, never folders. Moving a file or renaming its folder never
  changes a post.
- A rename onto a name already taken at that level is refused with
  `media_folder_exists`: pick another name or ask the user.

## Deleting media is the user's call

Deleting is irreversible and the files are the user's. Only delete when the user
asked for it, and say exactly what will go before you do.

- `pq media delete <id>` deletes one file. It is refused while a draft or scheduled
  post uses the file.
- Deleting a folder deletes every file in it and in its subfolders. Always preview
  first, show the user the numbers, and wait for a yes:

```bash
pq media folders preview-delete "Channel A"
# {"path":"Channel A","fileCount":12,"subfolderCount":2,"keptCount":1}
# Show the user these numbers and stop. Run the delete only after they say yes.
pq media folders delete "Channel A" --expected-file-count 12
```

Files a draft or scheduled post still uses (`keptCount`) are kept, so those posts
can still publish. If the folder changed since the preview, nothing is deleted and
you get `media_folder_changed` with the new counts: show them to the user again.
To keep some files, move them out of the folder first.
