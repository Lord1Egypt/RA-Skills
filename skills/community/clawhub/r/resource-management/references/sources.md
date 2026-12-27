# Sources

The method draws on practical experience and on these.

- Eliyahu Goldratt's Theory of Constraints, explained by the TOC Institute in [Five Focusing Steps](https://www.tocinstitute.org/five-focusing-steps.html). Find the one thing that limits the rest, get the most from it, fit everything else round it, and only then buy more.
- Donella Meadows, [Leverage Points](https://donellameadows.org/archives/leverage-points-places-to-intervene-in-a-system/). Stocks, what flows in and out of them, and the size of the buffer.
- Paul Cook, [Know thy time](https://paulrcook.com/blog/know-thy-time), notes on Peter Drucker's advice for executives. Time is the scarcest resource, and managing it starts with recording where it goes.

For AI usage and machines.

- Brendan Gregg, [The USE Method](https://www.brendangregg.com/usemethod.html). For every resource, check utilisation, saturation and errors.
- Brendan Gregg, [Linux Load Averages](https://www.brendangregg.com/blog/2017-08-08/linux-load-averages.html). Why the load figure includes work waiting on a disk.
- Marc Brooker, [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Retries are "selfish", retries at several layers multiply, and calls with side effects need a way to recognise a repeat.
- Google, [Handling Overload](https://sre.google/sre-book/handling-overload/), in Site Reliability Engineering. Ranking requests by how critical they are, and why counting requests is a poor measure of capacity.
- Anthropic, [Rate limits](https://platform.claude.com/docs/en/api/rate-limits). How one provider counts requests and tokens, and how a spending limit differs from a rate limit.
- Anthropic, [Manage costs effectively](https://code.claude.com/docs/en/costs). Finding what uses tokens in a coding agent.

Limits and prices change, so read your own provider's current page.
