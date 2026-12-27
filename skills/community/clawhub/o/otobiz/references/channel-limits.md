# What each channel allows

<!-- Generated. Do not edit by hand. -->

Read it before building an automation or a post for a channel. `list_channels` with `include=matrix` answers the same facts per feature. The last column is the largest file of each kind one DM may carry; a send over it is refused before it goes.

| Channel | DM | Message someone first | Public comment reply | DM to a commenter | Buttons | Sequences | Posts | DM files, up to |
|---|---|---|---|---|---|---|---|---|
| Instagram | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | no | yes | yes | Up to 13 | yes | yes | images 8.0MB, video 25MB, audio 25MB, files (PDF) 25MB |
| Facebook | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | no | yes | yes | Up to 13 | yes | yes | images 25MB, video 25MB, audio 25MB, files 25MB |
| X | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. Incoming messages require X inbox access. | People who wrote or commented first. They may refuse messages | yes | no | no | yes | yes | images 25MB, video 25MB |
| Bluesky | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | People who wrote to you first | yes | no | no | yes | yes | Text only |
| TikTok | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. Accounts with Advanced Access (linked to TikTok for Business or a Business Center) or a Verified Business Account, outside the EEA, Switzerland and the UK. Up to 10 messages within 48 hours | no | yes | no | no | no | yes | images 3.0MB |
| LINE | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | no | no | no | no | yes | no | images 10MB, video 200MB, audio 200MB |
| WeChat | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | no | no | no | no | no | no | images 2.0MB, video 10MB, audio 2.0MB |
| LinkedIn | no | no | yes | no | no | no | yes | no |
| YouTube | no | no | YouTube only allows replies to the original comment. | no | no | no | yes | no |
| Threads | no | no | yes | no | no | no | yes | no |
| Pinterest | no | no | no | no | no | no | yes | no |
| Google Business Profile | no | no | no | no | no | no | yes | no |
| Discord | Messages you type to members of your server. Replies do not come back | Members of your server, by a message you type | no | no | no | no | yes | images 25MB, video 25MB, audio 25MB, files 25MB |
| Slack | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | People who wrote to you first | no | no | no | yes | yes | images 25MB, video 25MB, audio 25MB, files 25MB |
| Gmail | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | People who wrote to you first | no | no | no | no | no | images 25MB, video 25MB, audio 25MB, files 25MB |
| Outlook | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | People who wrote to you first | no | no | no | no | no | images 25MB, video 25MB, audio 25MB, files 25MB |
| Email (IMAP) | History, attachments, conversation actions and replies stay with the connected account, even for older conversations. | People who wrote to you first | no | no | no | no | no | images 25MB, video 25MB, audio 25MB, files 25MB |

## Posts: text, files and video length

**Instagram**
- Text up to 2,200 characters (may be empty); a file is required.
- Up to 20 images (JPEG, PNG), images over 8 MB are compressed.
- Up to 20 videos (MP4, MOV).
- A trial Reel takes one video and needs an account with at least 200 followers. Set isAiGenerated to true to label generated images or videos when you create the post.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: reel 3 seconds to 15 minutes; story 3 seconds to 1 minute; carousel up to 1 minute 30 seconds.
- Instagram takes JPEG and PNG images (images over 8 MB are compressed) and MP4 or MOV videos. A Story takes one file. A single feed video posts as a Reel. A carousel takes 2 to 20 files. Published posts cannot be edited or taken down from here. Allow up to 100 MB for each story video, 300 MB for each reel video, 300 MB for each carousel video. Videos over 200 MB may not be compressed.

**Facebook**
- Text up to 63,206 characters.
- Up to 20 images (JPEG, PNG, GIF, WEBP), images over 4 MB are compressed.
- Up to 1 video (MP4, MOV), up to 4 GB, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: feed 1 second to 4 hours; reel 3 seconds to 1 minute 30 seconds; story 3 seconds to 1 minute.

**X**
- Text up to 25,000 characters.
- Up to 20 images (JPEG, PNG, WEBP, GIF), up to 5 MB each.
- Up to 1 video (MP4, MOV), up to 512 MB, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post at least 0.5 seconds.
- X also limits a video to 40 frames a second and 25 Mbps. Neither can be read here, so neither is checked.

**Bluesky**
- Text up to 300 characters.
- Up to 4 images (JPEG, PNG, WEBP, GIF), images over 1 MB are compressed.
- Up to 1 video (MP4), up to 50 MB, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post up to 1 minute.

**TikTok**
- Text up to 2,200 characters (may be empty); a file is required.
- Up to 35 images (PNG, JPEG, WEBP), images over 20 MB are compressed.
- Up to 1 video (MP4, MOV, WEBM), up to 4 GB, not mixed with images.
- Each account has its own video and privacy limits. Posting checks the account and file type when the post is due.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post 3 seconds to 10 minutes.
- On a photo post the text becomes a 90-character title; put the full caption in the description.

**LinkedIn**
- Text up to 3,000 characters.
- Up to 20 images (JPEG, PNG, GIF), images over 8 MB are compressed.
- Up to 1 video (MP4, MOV, AVI), up to 5 GB, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post 3 seconds to 30 minutes; profile up to 10 minutes.
- Up to 1 document, up to 100 MB.
- LinkedIn shows the first lines and folds the rest behind “see more”. A document may have 300 pages at most and a video should run 10 to 60 frames a second; neither is checked here.

**YouTube**
- Text up to 5,000 characters (may be empty); a file is required.
- Up to 1 video, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post up to 12 hours.
- Videos over 15 minutes need a channel with long uploads enabled. The text is the video description. The first line is the title unless you set one.

**Threads**
- Text up to 500 characters.
- Up to 20 images (JPEG, PNG), images over 8 MB are compressed.
- Up to 1 video (MP4), up to 1 GB.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post up to 5 minutes.

**Pinterest**
- Text up to 800 characters (may be empty); a file is required.
- Up to 1 image (JPEG, PNG, WEBP, GIF), images over 32 MB are compressed.
- Up to 1 video (MP4, MOV), up to 2 GB, not mixed with images.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Video length: post 4 seconds to 15 minutes.
- The text is the pin description. Choose the board it goes to.

**Google Business Profile**
- Text up to 1,500 characters.
- Up to 1 image (PNG, JPEG, WEBP), images over 5 MB are compressed.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Shows on Google Search and Maps for about 7 days. It can take 24 to 48 hours to appear, and doesn't appear while Google reviews it or the location is unverified. Add an image or a button for more visibility.

**Discord**
- Text up to 2,000 characters.
- Up to 10 images (JPEG, PNG, WEBP, GIF).
- Up to 10 videos (MP4).
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Up to 10 documents.

**Slack**
- Text up to 40,000 characters.
- Up to 10 images.
- Up to 10 videos.
- Public links with no file size get an extra check when supported. A header check cannot confirm the whole file. Known dimensions and video length travel with each file.
- Queue previews check for changes in the background. The queue assigns the time when you join it.
- Wait for an upload or processing to finish. A copy awaiting review on the platform needs approval there.
- If a queue change stops after acceptance, retry with the same key to check the original job.
- Up to 10 documents.
