# Optional Local MCP Server Setup

Read this reference when connecting `harmony-pilot-mcp` (MCP v2 stdio) to a local AI client.

## Why MCP is opt-in

Plugin manifests bundle only the CLI-driven skills and omit a default `mcp_config.json`, because `harmony-pilot-mcp` requires a pre-existing private device mapping file (`--config /ABSOLUTE/PATH/devices.local.json`, permission `0600`). Starting MCP without that file fails immediately. For single-device read-only diagnostics, use the `harmony-pilot` CLI directly first.

## Install and prepare private config

```bash
python -m pip install 'harmony-pilot[mcp]'
# Optional OCR / SoM extras
python -m pip install 'harmony-pilot[mcp,vision,vision-rapidocr]'
```

Create a local private `devices.local.json` (never commit it) mapping aliases to real `hdc` serials, and restrict permissions with `chmod 600 devices.local.json`.

## Safe mode and opt-in startup flags

By default, `harmony-pilot-mcp` runs in Safe Mode and exposes read-only observation tools plus explicitly allowlisted actions (`--allow-action ACTION_ID`, repeatable).

| Flag | Purpose |
| :--- | :--- |
| `--config <path>` | Required absolute path to `0600` private device alias config |
| `--state-dir <path>` | Shared local state directory (default `.state`) |
| `--allow-action <id>` | Allowlist one action ID (repeatable; include parent and every child action) |
| `--inline-images` | Enable `screenshot(inline=true)` within `--max-image-bytes` (2 MiB default) |
| `--enable-ocr` | Register the read-only `ocr` tool |
| `--enable-recording` | Register dedicated local recording entry points |
| `--enable-sms` | Enable SMS reading (still requires `--allow-action sms.read`, plus `sms.open` when navigating) |
| `--local-lab` | Enable interactive tools (`lab_observe`, `click_ref`, directional `swipe`, `back`, `home`, `long_click_ref`, `input_text_ref`, `start_app`, `wait_for`, `scroll_until`) with fixed session budget (`--max-steps`, `--timeout`) |

## Example client configuration

```json
{
  "mcpServers": {
    "harmony-pilot": {
      "command": "/ABSOLUTE/PATH/.venv/bin/harmony-pilot-mcp",
      "args": [
        "--config", "/ABSOLUTE/PATH/devices.local.json",
        "--state-dir", "/ABSOLUTE/PATH/.state",
        "--allow-action", "device.health"
      ]
    }
  }
}
```
