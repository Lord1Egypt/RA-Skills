# Security baseline

Deliberately thin. The items come from the Microsoft pages named in the other references plus common guidance. A security design question goes to the user instead of becoming a new mechanism in a feature change.

- **Authorization**: a new endpoint carries the same attributes or policies as its siblings. If they have none, say so under `Flagged, not changed`. Never widen access to make a call work.
- **Side effects**: a feature adds no authentication scheme, authorization policy, CORS rule or TLS setting.
- **Queries**: parameters or the ORM, as in [data-and-http.md](data-and-http.md).
- **Input**: validate at the boundary with the framework's attributes, and check sizes before allocating.
- **Secrets**: none in code, committed config or logs. Use environment variables, user secrets or a vault.
- **Logging**: no tokens or personal data in messages.
- **Cryptography**: framework APIs only.
