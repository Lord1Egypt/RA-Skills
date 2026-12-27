# Post a finished video

**Posts are public.** Nothing goes out without the user's yes to the exact post.

| Step | MCP | CLI | REST (`/api/v1/public`) |
|------|-----|-----|-------------------------|
| Where can they post? | `list_social_accounts()` (`can_post`) | `zebracat post connected` | `GET /scheduling/connected` |
| Show the post | `schedule_post(platforms, caption, task_id, schedule_time?)` without `confirmed` → `would_post` | `zebracat post schedule` asks for `--yes` | no preview call: show the platforms, caption and time yourself |
| Post (after yes) | the same call with `confirmed=true` | `zebracat post schedule … --yes` | `POST /scheduling/posts` |
| What went out | `list_scheduled_posts()`, `get_post(post_id)` | `zebracat post list`, `zebracat post get` | `GET /scheduling/posts/list`, `GET /scheduling/posts/{id}` |
| Stop a scheduled one | `cancel_post(post_id)` (asks for `confirmed`) | `zebracat post cancel` | `DELETE /scheduling/posts/{id}` |

Accounts are connected at https://studio.zebracat.ai/scheduling (CLI `zebracat post connect`, REST
`POST /scheduling/connect`). Show `would_post` word for word: the platforms, the caption, the time. A post with no
`schedule_time` goes out now.
