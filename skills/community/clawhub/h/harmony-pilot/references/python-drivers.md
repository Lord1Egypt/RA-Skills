# Local Python Driver APIs

Read this reference only for explicitly authorized local Python workflows using `moyu_harmony_pilot` directly. None of these arguments or classes are exposed over CLI, MCP, or Pull Bridge.

Always verify that the installed Python package exposes the required symbol or keyword arguments before calling it, because an older installation can report the same package version without unreleased driver additions. The CLI `schema --json` output omits Python-only arguments.

## Local wireless connection assistance (`WirelessHdcManager`)

Import path is `moyu_harmony_pilot.hdc.WirelessHdcManager`.

- Obtain the target `IPv4:port` endpoint directly from the user or a private local configuration. Never scan networks, guess addresses, or commit device endpoints and mappings.
- An allowlisted address proves zero device identity. Operate only on a trusted network and recheck the physical device when an endpoint changes.
- Never enable wireless debugging automatically or auto-approve device authorization prompts.
- Construct `WirelessHdcManager(HdcClient(), allowed_endpoints=[endpoint])` with the exact approved endpoint.
  - `status(endpoint)` inspects target state and probes online devices without initiating a connection.
  - `connect(endpoint)` performs a single connection attempt on explicit request and verifies health.
  - `ensure_connected(endpoint)` checks health first and makes at most one connection attempt when the target is absent or offline.
- Only a responsive status confirms that the read-only device probe succeeded. Ask the user to resolve authorization prompts, and investigate unknown states before connecting.
- A connection timeout is non-retryable until state is inspected. Call `status(endpoint)` before deciding the next step.
- Unparseable target lists are rejected outright rather than treated as disconnected.
- Reconnecting never replays a device command. Re-observe for uncertain interactions, and follow the original ledger reconciliation workflow for `unknown` mutating actions.

## Direct ability launch with URI and parameters (`HarmonyDevice.start_app`)

In builds that expose them, `HarmonyDevice.start_app()` accepts `uri=` and typed `parameters=` for an explicit ability.

- Omitting `ability_name` selects `EntryAbility`. Passing `ability_name=None` requests entry discovery.
- `uri` must be an absolute ASCII URI up to 4096 characters. Percent-encode spaces and non-ASCII characters.
- `parameters` accepts at most 32 entries.
  - Keys must match `[A-Za-z_][A-Za-z0-9._-]{0,127}`, excluding `perfCmd`.
  - Values must be booleans, non-negative 32-bit integers, or UTF-8 strings up to 2048 bytes.
  - Strings cannot start with `-` or contain control characters. An empty string passes `--psn`.
- The caller must hold the device lock, apply thermal and sensitive-screen checks, and handle uncertainty. This low-level helper creates zero ledger reservation. Mutating plugins must follow ActionRunner reservation and uncertainty rules.
- A missing `aa` success acknowledgement raises a non-retryable `unknown` error. Observe and verify the resulting state without replaying an uncertain launch.
- An explicit URI launch has been manually verified on API 24. Confirm compatibility when targeting other OS or API levels.
