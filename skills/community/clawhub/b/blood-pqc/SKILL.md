---
name: "blood-pqc"
description: "Integrates ML-KEM and ML-DSA in Blood apps with blood-pqc. Use when a Blood project needs post-quantum key exchange or signatures."
user-invocable: true
---

# Blood PQC

Read the [release notes](https://github.com/psyb0t/blood-pqc/releases) for the version you will use, then read the [API reference](https://psyb0t.github.io/blood-pqc/api/) or the [full agent documentation](https://psyb0t.github.io/blood-pqc/llms-full.txt). Confirm the project's Blood and linked OpenSSL versions before editing its manifest.

1. For key encapsulation use `blood_pqc.Kem`. For message signatures use `blood_pqc.Dsa`. Keep peer authentication and key derivation in the application protocol.
2. Follow the [quick start](https://psyb0t.github.io/blood-pqc/getting-started/) to add a tagged dependency with `--path blood_pqc`. The manifest name is `blood_pqc`, the namespace is `blood_pqc`, and the OpenSSL service is `blood_pqc.OpenSsl`. Inspect the manifest before granting `allow_ffi`; the native code runs with the host process's privileges.
3. Allocate raw byte buffers with `set.sizes()` and `blood_pqc.SHARED_SECRET_BYTES`. Use a fresh keypair for new production keys, choose hedged mode for normal signing, and hold secrets in caller-owned buffers that get wiped. Use deterministic inputs only when the protocol or test requires them.
4. Treat an invalid ML-DSA signature as a false verdict. ML-KEM implicit rejection returns a replacement secret for an invalid ciphertext of the correct length; let the enclosing protocol authenticate the result.
5. Compile and run the project's native tests. For compatibility work, include a real peer implementation or a published known-answer test in addition to a round trip. Report which formats, parameter sets, and library versions passed.
