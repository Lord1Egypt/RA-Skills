# packetverdict — subnet math + network topology / ping simulation for AI agents

![packetverdict demo](examples/demo.png)

Topology in, exact subnet math, issues and ping path out. One tiny pure-Rust binary (447 KB, zero crates,
no downloads, works offline): JSON spec in, picture + JSON verdict out.
Built for AI agents first — CLI, MCP server and agent skill included —
and equally usable by a human in a terminal.

Cisco Packet Tracer wants 1.4 GB free disk and 4 GB RAM (NetAcad requirements, checked 2026-12-16). This is the agent-drivable subnet/topology check for study and small-office planning.

## Quick start

```bash
cargo build --release          # binary: target/release/packetverdict
./target/release/packetverdict demo --out topology.png
./target/release/packetverdict simulate spec.json --out topology.png
```

Exit code 0 pass/warn, 1 FAIL verdict, 2 bad input (clear error, no crash).
Stdout is a single JSON verdict; warnings and failures are always explicit.

## Worked example (S4-style: spec -> verdict)

Demo: small office, two /24 subnets via a router. Result: **ping PC1 -> Server reachable** (different subnets, routed via gateway 192.168.1.1), path PC1 > SW1 > R1 > R1-LAN2 > Server; /24 split to /26 gives 4 subnets of 62 hosts. Verdict PASS.

The full demo spec is `examples/demo.json`; the picture above is its output.
Every number in the verdict traces back to that spec — change an input and
the verdict changes with it. Nothing is looked up online and no data is
invented to fill gaps.

## What it does

- Exact subnet math: network, broadcast, usable range, host count; split a network to a new prefix (e.g. /24 -> 4x /26, 62 hosts each)
- Checks: duplicate IPs, network/broadcast address misuse, gateway outside subnet or equal to own IP
- Ping simulation with reason: same subnet / routed via gateway / no gateway / no router / no path, path highlighted
- Topology PNG with device types, IPs, subnet table and ping path
- Bad IPs, unknown devices and self-links are clear errors, never crashes

## Honest limits

Learning/planning simulation. Real router/switch behaviour — OSPF, VLAN, NAT, firewalls — is not modelled; the routing model is same-subnet or gateway-plus-router-on-path. Have an experienced person check before changing a real network.

## MCP server

```bash
cargo build --release   # MCP spawns the compiled binary
node mcp-server.mjs     # stdio, tool: simulate_network (path or specJson)
```

## Agent skill

`skill/packetverdict/SKILL.md` — drop into Claude Code / Cursor / any agent
that reads skills. It states the agent rules, including never inventing
inputs and never softening a FAIL.

## Tests

Demo run 3x byte-identical (stdout + picture). Edge cases covered:
duplicate IP FAIL; gateway outside subnet FAIL; no path -> unreachable FAIL; bad IP -> error; /24=254 hosts, /26 split 4x62. Bad input exits 2 with a clear
message; a FAIL verdict exits 1.

Siblings: domverdict, flowverdict, floorverdict, mapverdict, fontverdict
and the nine other 2026-12-17 verdict tools.
MIT (c) Md Nazmul Haque (Naz Neural Labs)
