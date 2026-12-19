# Runtime measurement

Start from `scripts/benchmark.mjs` in the repository. Verify the digest or protocol output against a reference before timing. Compare equivalent input bytes, output formats, key reuse and operation counts. Include representative message sizes and sizes on either side of any proposed dispatch threshold.

Measure the first call separately from warmed calls. Record engine and peer versions, hardware, sample count and median latency or throughput. Compare end-to-end public calls and, when explaining a difference, isolate encoding, Wasm initialization, copies across the JS/Wasm boundary and primitive execution. Confirm which backend actually ran.

Match the evidence to the claim. Cross-engine comparisons cover V8, JavaScriptCore, SpiderMonkey and Hermes. Label a standalone engine run with its actual host. For claims about mobile latency or responsiveness, measure a release-built React Native consumer on the relevant device class. For password derivation or streams, also check memory use, JS-thread blocking and cancellation where supported. Report regressions alongside gains.
