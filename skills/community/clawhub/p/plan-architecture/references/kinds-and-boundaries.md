# Shared blocks, a second kind, and where to cut modules

## A shared building block

A UI component, an API client or a query helper owns what must be the same everywhere: a component its sizing, keyboard
behaviour and accessibility; a client its timeouts, retries and error mapping. The feature using it owns only what is
specific to that feature.

## When a second kind arrives

List what both kinds must expose (a payment provider: charge, refund, webhook; a data source: schema, read, cost).
Use an enum for a few distinct behaviours and a shared declaration (an interface, a registry table) for many entries
with one contract. Keep specialised operations local, and let callers ask what an object can do rather than list its
types.

## Where to cut modules

- Split large modules by responsibility and move their tests with them.
- A separate package or service has to earn its boundary, through independent use or a measured build or deploy gain.
- Sketch the next real extension, or try it in a scratch copy, and count the unrelated rules it forces you to touch.
- Add an abstraction or a plugin contract when real callers need it, not before.
