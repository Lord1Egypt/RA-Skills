---
name: packetverdict
description: Simulate a small network: exact subnet calculations and splits, duplicate-IP and gateway checks, ping reachability with reason and path, topology PNG. Use when a user asks subnetting questions, IP planning, or whether two devices can ping each other.
---

# packetverdict — subnet math + network topology / ping simulation

Zero-crate Rust binary. Build once: `cargo build --release`
(binary at `target/release/packetverdict`), or run `./packetverdict` if provided.

```bash
packetverdict simulate spec.json --out topology.png
packetverdict demo --out topology.png
packetverdict --help
```

Exit 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is one JSON verdict; the picture/file is written to `--out`.

## Rules for the agent
- Every number must come from the user's spec. Never invent inputs
  (prices, tables, weather, plant data) to fill gaps — ask or state the gap.
- Report warnings/failures exactly as returned; do not soften a FAIL.
- Learning/planning simulation. Real router/switch behaviour — OSPF, VLAN, NAT, firewalls — is not modelled; the routing model is same-subnet or gateway-plus-router-on-path. Have an experienced person check before changing a real network.
- MCP: `node mcp-server.mjs`, tool `simulate_network` (path or specJson).
  It spawns the compiled binary; build first.
