---
name: blood-ctxerrors
description: Wrap Blood errors with a message at every layer, map driver errors to common commerr codes, and match or join them with ctxerrors.
homepage: https://psyb0t.github.io/blood-ctxerrors/
user-invocable: true
---

# ctxerrors

Start with the [agent index](https://psyb0t.github.io/blood-ctxerrors/llms.txt). Read the [error API](https://psyb0t.github.io/blood-ctxerrors/api.md) and [database example](https://psyb0t.github.io/blood-ctxerrors/getting-started.md) before wiring an adapter.

- Declare `fails { ctxerrors.Error }` on every function that adds context.
- At the call that fails, wrap a foreign error with `ctxerrors.from(e, "what I was doing")` and a ctxerrors error with `ctxerrors.wrap(move e, "...")`, in a postfix `catch`.
- A `catch` whose call fails with several error types needs a typed arm for each type but the last. Only a final `e =>` arm covering one type can read `e`.
- Map driver errors once per adapter with a function returning `Option<ctxerrors.commerr.Code>`, and pass its result to `ctxerrors.from_as`.
- Branch with `err.is(.NotFound)`. Log with `"$err"`. `err.original()` keeps the driver's text after a code replaced it in the message.
