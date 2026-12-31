# Measuring impact

## A baseline before the change

Before a link goes live (a swap, a paid entry, a new article), store a baseline in agent state (`set_agent_state`, namespace `impact`, key per partner or page): the go-live date, and for every tracked prompt on that topic the answers, the answers naming the brand, the answers citing the partner page, the answers citing the user; plus the target page's Search Console clicks, impressions and position. Never add prompts or engines just to measure one deal: each one adds cost on every run.

## Weekly for four weeks

- AI half: for prompts that run daily, the last 7 days against the 7 before, per engine (engines without web search reported apart). For weekly prompts one week is a single run: note what it cites, and compare only four runs against the four before go-live. The signal that matters is whether answers citing the partner page start naming or citing the user.
- Search half: the target page's numbers for the last 7 days against the 7 before go-live (`list_search_console_pages`, `list_search_console_link_impacts`). Rankings move slowly; a flat first week means nothing.
- Both links still live and followed (`link-integrity`). A missing link leads the update.
- First fair read: one full week after go-live; a verdict only after about four. Split before and after at the exact go-live date.

Shape: one line (moving, flat, too early), then before and now per prompt, whether partner-citing answers now name the user, the search change, and the follow status of both links.

## Monthly payoff audit of paid links

1. List paid links with their cost from `list_deals` (stored backlink costs can be empty), plus won free links.
2. Per page (URLs normalized: no `www.`, query or trailing slash): answers citing it, the share naming the brand, distinct prompts, engines. Check the whole domain too: a sister page the user isn't on may be the cited one.
3. The user's position on the page: count the headings up to the entry ("#17 of 39"), and confirm the entry is still there.
4. Verdict per link:

| Verdict | Rule |
| --- | --- |
| Working | cited, and half or more of the citing answers name the brand |
| Partial | cited, 20 to 50% name it |
| Not working | cited but under 20% name it (buried), or never cited |
| No AI effect | an in-article mention with 0 or 1 citations: judge it on search value only |
| Too early | live under 3 weeks |

What our own audits taught: every paid link that worked was a "best X" list already cited on a prompt where the brand was weak, with the brand near the top. A spot around #5 on a short list reached nearly all citing answers; a spot near the bottom of a long list reached a few percent. In-article mentions and sponsored directory profiles were almost never cited.

## The position-upgrade ask

Each paid seller gets one friendly ask, from the paid thread and with the user's yes: when the page is cited in 10 or more answers a week, under 25% of them name the brand, and the entry sits outside the top 5. Give them something useful (refreshed facts, a sharper opening line that uses the losing prompt's wording, made only of claims already in their copy) and ask whether they'd move the brand into the top 5 at their next update. Re-measure three weeks after a move.

## Saying what it means

Lead with what the user must decide and what you recommend. Say plainly that a citation share is correlation, that answers are sampled, and which weeks overlap a search engine update. Never present a single answer as a trend.
