---
name: clean-python-testing
description: Deterministic Python unit testing conventions for zero-dependency repositories.
---

# Clean Python Testing Conventions

## Core Guidelines

1. Keep every unit test fast, deterministic, and isolated in temporary directories.
2. Always specify `encoding="utf-8"` when reading or writing text fixtures.
3. Assert both happy paths and failure modes, including boundary inputs and malformed payloads.
4. Never perform external network calls inside unit tests; inject synthetic local fixtures instead.
5. Prefer standard library `unittest` so contributors can run the full suite with zero installs.
