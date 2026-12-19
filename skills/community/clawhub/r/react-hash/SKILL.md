---
name: react-hash
description: Use react-hash for React digest hooks, SHA-256 without Node polyfills, HMAC verification, AES-GCM and signatures. Migrate crypto-react or CryptoJS hashes and troubleshoot imports, byte encodings and backend selection.
---

# Working with react-hash

## Using the package

Use the guides shipped with the installed version. Paths are relative to the package root, typically `node_modules/react-hash/` in an app.

- `docs/hooks.md` covers reactive and action hooks. See `docs/core.md` for standalone functions, `docs/algorithms.md` for imports and `docs/compatibility.md` for migration steps.
- Check the installed version's README, export map and declarations for supported profiles and argument order. For a single algorithm, use its public subpath, such as `react-hash/sha256` or `react-hash/hooks/sha256`. Use `react-hash/core` for React-free selectors and `react-hash/aead` for authenticated encryption. Select Wasm explicitly through a documented Wasm entry.
- Use the binary APIs for byte inputs. Pass a typed view directly to preserve its offset and length. Passing a view's entire backing buffer can hash unrelated bytes. Use explicit encoding at text boundaries. Legacy `SHA3` means Keccak-512; select an explicit `SHA3-*` profile for standardized SHA-3.
- Use the package's key-generation and encryption functions for fresh keys and packets. Randomness requires a secure host source. Use `verifyHmac` for full-tag verification. Follow the documented cleanup method for a prepared key, stream or HPKE context that your code creates.
- Reactive digest hooks update from input setters. Action hooks return `[run, pending, error]`. Invoke `run` from the event that requests the operation, pass secrets per call, and await that call's promise for its own result. Displayed status follows the latest invocation.

## Changing the package

Keep the core stateless and the public API function-oriented. Scope mutable cryptographic state to an operation or explicit caller-owned context. The distributed runtime uses package-owned implementations and host APIs. React is the sole optional peer. This applies to generated JavaScript and Wasm as well as handwritten source. Keep independent implementations in development tooling and tests.

Use the reference that matches the change.

- For public functions, hooks, generated entries or packaging, follow [API and package compatibility](references/compatibility.md).
- For primitives, wire formats, key handling or a milestone review, follow [cryptographic interoperability and review](references/verification.md).
- For backend selection, Wasm thresholds or a speed claim, follow [runtime measurement](references/performance.md).
