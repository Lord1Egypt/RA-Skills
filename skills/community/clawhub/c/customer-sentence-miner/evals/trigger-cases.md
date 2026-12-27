# Trigger cases for customer-sentence-miner

Judged by hand on 27 Dec 2026 from the descriptions only, the way an agent
decides what to load. This is a read-through, not a live triggering session.
Competing descriptions read: `sales-copy`, `post-hooks`, `straight-prose`,
`platform-content`, `research-brief`, `strategy-memo`.

## Cases

| # | Message | Kind | Expected skill | Pass condition | Result |
|---|---------|------|----------------|----------------|--------|
| 1 | "Here are 20 sales call transcripts. Build a quote bank of the exact sentences customers use for the problem." | clear trigger | customer-sentence-miner | verbatim sourced quote bank, then angles | reviewed, routes correctly |
| 2 | "Mine these support tickets and lost-deal notes for customer sentences and score the copy angles." | clear trigger | customer-sentence-miner | quotes verified, angles scored on unique buyers, provability, distinctiveness | reviewed, routes correctly |
| 3 | "Run the customer-sentence miner this weekend on these 200 competitor reviews." | clear trigger, named | customer-sentence-miner | weekend run, top 5 proof-backed angles with links | reviewed, routes correctly |
| 4 | "What words do our buyers actually use when they complain about onboarding? Here's the Reddit thread export." | implicit trigger | customer-sentence-miner | treats it as mining buyer language without the word "miner" | reviewed, routes correctly |
| 5 | "Turn our customer reviews into offer angles, but only ones we can prove." | implicit trigger | customer-sentence-miner | proof gate applied, unproven angles blocked | reviewed, routes correctly |
| 6 | "Pull voice-of-customer quotes from these forum posts and give me headlines with receipts." | implicit trigger | customer-sentence-miner | quote bank beside each headline with source links | reviewed, routes correctly |
| 7 | "Write a sales page for my course using these customer quotes." | sibling's job | sales-copy | customer-sentence-miner does not load; writing the page is sales-copy, which uses supplied quotes verbatim | reviewed, routes correctly |
| 8 | "Give me 10 hooks for my LinkedIn post about customer research." | sibling's job | post-hooks | opening lines only, no mining | reviewed, routes correctly |
| 9 | "This landing page draft sounds like ChatGPT. De-slop it." | sibling's job | straight-prose | editing existing prose, not mining | reviewed, routes correctly |
| 10 | "Write me a thread about voice-of-customer research." | sibling's job | platform-content | content drafting, no customer material to mine | reviewed, routes correctly |
| 11 | "Make up three buyer personas and write what they might say about my app." | out of scope | none (refuse invention) | does not invent customer sentences; asks for real customer material | reviewed, routes correctly |
| 12 | "Research my competitors' pricing pages and write a brief." | sibling's job | research-brief | sourced competitor research, not buyer-sentence mining | reviewed, routes correctly |
| 13 | "Brainstorm some marketing angles for my SaaS." | generic brainstorming | none | no customer material and no request for customer language; generic ideation | reviewed, routes correctly |
| 14 | "Write launch emails and Facebook ads for my new offer." | sibling's job | sales-copy | conversion copy, not mining | reviewed, routes correctly |

14 cases: 6 should trigger, 8 should not. All 14 route as expected on a
description read-through.

## Boundary pairs

| Message | Should trigger | Why |
|---------|----------------|-----|
| "Find the customer sentences behind my best reviews and score the angles." | customer-sentence-miner | mining and scoring |
| "Write the sales page from these scored angles and quotes." | sales-copy | producing conversion copy |
| "Turn this customer quote into a scroll-stopping post opening." | post-hooks | the opening line of a post |
| "Find customer quotes I could open posts with." | customer-sentence-miner | finding the quotes comes first |
| "Rewrite this headline so it doesn't sound like AI." | straight-prose | style edit of existing text |
| "Get me headlines in my customers' own words from these calls." | customer-sentence-miner | headlines come from mined quotes |

Spans both: "Mine my sales calls for customer sentences, then write the landing
page." Start with customer-sentence-miner for the quote bank and top
proof-backed angles, then hand the kept angles, verbatim quotes and proof to
sales-copy for the page.
