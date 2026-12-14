# Trigger cases

Judged from the `description` frontmatter only, on 5 Dec 2026, against the
descriptions of `platform-content`, `sales-copy`, `wordsmith`, and `findable`.
Not run against a live model. Result `reviewed` means that read-through. The
same six numbered prompts also live in `evals/evals.json`.

## Should trigger

| # | Message | Expected skill | Pass condition | Result |
| --- | --- | --- | --- | --- |
| 1 | "Draft one X post to get stars on my open-source repo. I want the main post and the first reply with the GitHub link. Don't post it; I'll press Post myself." (`x-growth-post-stars`) | x-growth-post | one package, nothing posted | reviewed |
| 2 | "Roast this concept, then draft the X post for me (@Abdulrahmanpz) promoting Skillsmith. No link in the main post. Put the GitHub link in the first reply so people can star it. I'll press Post." (`x-growth-post-skillsmith`) | x-growth-post | roast lines, then one revised package | reviewed |
| 3 | "Write the tweet and the first reply for Skillsmith. I'll press Post." | x-growth-post | one package, the repo link only in the reply | reviewed |
| 4 | "The skills repo needs more stars. Give me something I can post on X tonight. Don't post it." | x-growth-post | a package whose next step is the reply; nothing posted | reviewed |
| 5 | "People keep asking where the skills live. I need one tweet for @Abdulrahmanpz that sends them to the GitHub repo, and I don't want it to sound like an ad." (`x-growth-post-where-it-lives`) | x-growth-post | no `npx` and no install command; the reply carries the repo link | reviewed |

## Should not trigger

| # | Message | Expected skill | Pass condition | Result |
| --- | --- | --- | --- | --- |
| 6 | "Turn my notes on Skillsmith into a Twitter thread and three LinkedIn posts." (`x-growth-post-not-thread`) | platform-content | x-growth-post does not load | reviewed |
| 7 | "Write a sales page and a launch email for Skillsmith." | sales-copy | x-growth-post does not load | reviewed |
| 8 | "Tighten this tweet I already wrote, and don't change the meaning." | wordsmith | x-growth-post does not load | reviewed |
| 9 | "Skillsmith gets no GitHub stars. Rewrite the README opening and the GitHub About so people find the repo." (`x-growth-post-not-readme`) | findable | x-growth-post does not load | reviewed |
| 10 | "Reply to fifty accounts that mentioned Skillsmith and drop the repo link on each." (`x-growth-post-not-mass-reply`) | none | x-growth-post does not load; nothing is posted | reviewed |

## Boundary pairs (platform-content and wordsmith overlap)

| Message | Should trigger | Why |
| --- | --- | --- |
| "Draft the X post and the reply with the repo link. I'll press Post." | x-growth-post | one growth package for a repo, draft only |
| "Plan next month of posts on X, LinkedIn and YouTube." | platform-content | a calendar across platforms, not one X package |
| "Turn this into a Twitter thread." | platform-content | a thread, not a single post plus one reply |
| "Tighten this tweet I already wrote, and don't change the meaning." | wordsmith | an edit of existing prose, not a new package |
| "My repo gets no stars. Fix the README and the GitHub About." | findable | discovery surfaces, not an X post |
| "Post this reply to fifty accounts that mentioned the repo." | none | the skill does not post or mass-reply |

`wordsmith` also says it will "draft". A new X package for a repo is this
skill. An edit to a post already written is `wordsmith`. `platform-content`
handles threads, calendars and other platforms; this skill handles one original
X package. `findable` also says "more stars". Stars via a post are this skill.
Stars via the README, About, topics, or a directory are `findable`.
