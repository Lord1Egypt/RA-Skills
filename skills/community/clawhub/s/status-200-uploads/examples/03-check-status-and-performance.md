# Example 3: Check post status and performance

## Status of recent posts

```
Use the status-200-uploads skill. List my Status 200 Uploads posts from the last 7 days with the network, status, and link. Show any that failed or are still processing, and tell me why they failed.
```

## One post

```
Check the status of Status 200 Uploads post [post_id] and give me the link if it is live.
```

## Performance

```
Use the status-200-uploads skill. Which of my posts from the last 30 days got the most views? Show the top 5 with the network and the link, put my YouTube videos in a list of their own, and say when the numbers were last collected. Do not show missing numbers as zero.
```

## Queue

```
What Status 200 Uploads posts are scheduled for the next 7 days? Show the time, platforms, and status of each.
```

## What the agent should do

1. `status200_list_posts` (filter by `status`, `platform`, or `profile_id`) or `status200_get_post` for one post.
2. `status200_get_post_performance` with `from`, `to`, and `sort_by`.
3. Keep YouTube figures separate, report unreported figures as "not reported", and mention `polled_at`.
4. Offer `status200_retry_post` only for posts that failed, and only after you agree. Never retry a post marked `unconfirmed` or `timeout`.
