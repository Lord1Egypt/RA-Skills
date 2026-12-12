# Workflows

## First connection
Give the user https://api.lots.social/mcp and explain how to connect it for you
in your current environment. After authorization, list workspaces
and connected accounts. If none exist, obtain a self-connect link. The user signs
in to their social platform and accepts any credit-funded capacity charge. Check
the account list afterward; never claim connection based only on issuing a link.

## Schedule a post
Resolve the intended account, write from the user's facts, consult platform rules
when necessary, then create or update the post with the requested schedule. Report
the returned state and time zone. Do not claim publication until it succeeded.

## Publish now
When the user asks to post right away, show them the exact text, media and
accounts and get their yes, then call create_social_post (or update_social_post
for an existing draft or scheduled post) with publish_now: true. Report each
account from the returned accounts[]: success with its platform_post_url, failed
with its error, or still publishing (check get_social_post again shortly).

## Attach media
Search list_media first. For an image or video you can link to, pass its url to
upload_media. For a file on disk, call create_media_upload with its exact size
and type, PUT the bytes to upload_url, then complete_media_upload. Pass the
returned media_id in media_ids when creating or updating the post.

## Organize the media library
Call list_media_folders to see the folders and how many files each holds. Upload new
files straight into a folder with folder_path (for example LotsBusiness/Shorts). To
file existing ones, find their media_ids with list_media (folder_path "/" lists the
root) and call move_media with up to 100 ids and the folder; it creates the folder if
needed. Moving a file never changes its link or the posts that use it.

## Group accounts into a brand
When the user asks to group accounts (one company or client per brand), call
create_brand with the name and account_ids, or update_brand to rename or to add
and remove accounts. Tell the user about any account the response says moved from
another brand. If create_social_post refuses accounts from different brands, post
to each brand separately unless the user wants them regrouped.

## Client approval (agencies)
When the user wants their client to approve posts before they go out:
1. Create or update the posts for that client's brand with request_approval: true.
2. Call get_connect_link with purpose "approval", the brand_id and a label (the
   client's name). Give the user the url straight away: it is shown only once and
   lasts up to 7 days.
3. Later, read get_social_post or list_social_posts: client_feedback has the
   client's decision and comment. Tell the user what was approved, what was
   rejected and why.
4. For a rejected post, change it as the client asked and save it: it waits for
   approval again and shows on the same link.
Never approve or reject a post for the client, and never try to publish a post
that is waiting for them.

## Draft or edit
Save a draft if that is what the user requested, or no posting instruction was
given. Load an existing post before editing it; preserve fields the user did not
ask to change. No mandatory goal or campaign is required.

## Check results
Fetch analytics for the requested accounts/posts and period. Describe actual
coverage and reported metrics; unavailable analytics are not zero engagement.

## REST fallback
Use https://api.lots.social/docs.md for the real endpoints and authentication. Do not
invent a CLI, client plug-in, endpoint or universal MCP-install command.
