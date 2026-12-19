# Cryptographic interoperability and review

For a feature plan, identify the caller-visible operation, the existing behavior to preserve, affected entries and backends, and what independent result will demonstrate correctness. Carry one profile through implementation, types, public examples and executable tests.

1. Specify the exact profile and bytes exchanged. Record parameters, encodings, component order, nonce and tag lengths, authenticated data and key usage as applicable. Distinguish DER and fixed-width signatures when a consumer accepts either.
2. Commit a known-answer fixture with its source or generator, profile and public test inputs. Check randomized operations in both directions with an independent implementation such as the host's OpenSSL. Two entry points backed by the same code can establish API compatibility but cannot independently validate the primitive.
3. Exercise the applicable failure paths, including altered tags or authenticated data, truncation, malformed keys, invalid lengths and unsupported profiles. Verify that authenticated decryption rejects tampered input. Force the portable path when testing fallback behavior. An operation requiring randomness must fail if the host lacks secure entropy.
4. Run the affected public-entry tests. For release verification, use `npm run test:release` from the repository with the required host crypto providers. Use `npm run test:coverage` to distinguish authored JS from generated entries and kernel coverage. Use `npm run test:coverage:native` for the native C harnesses. Native harness coverage and shipped Wasm interoperability provide different evidence.

For a scoped review, record the revision and working-tree changes, fixture provenance, tested providers and environments, commands and results. For release claims, identify the tested tarball. State any untested combinations and the disposition of each finding.
