# Setup: 0.1.0 beta

Requires Python >=3.10 and uv. `uv sync --locked`, then `uv run vmware-network-insight`.
PyPI, ClawHub and MCP Registry publication of 0.1.0 is handled in a later coordinated
batch; do not treat the pinned manifests as evidence that those channels are live.
After channel publication and verification only: `uv tool install vmware-network-insight==0.1.0`.
Until then, use the local checkout.

Create ~/.vmware-network-insight/config.yaml from config.example.yaml. YAML holds
only origin (HTTPS host[:port]), verify_ssl (default true) and environment. Targets
use lowercase letters/digits/hyphens, starting with a letter. A configured default
is explicit configuration; omission never selects the first target. Override the
file with VMWARE_NETWORK_INSIGHT_CONFIG; .env is read next to the selected YAML.

```yaml
default_target: lab
targets:
  lab:
    origin: https://ni.example.com
    verify_ssl: true
    environment: lab
```

Provision an API token through your authorized appliance workflow. Inject it from
a secret manager as VMWARE_NETWORK_INSIGHT_LAB_TOKEN or store it in an owner-only
.env. Never put a token in YAML, an MCP call, a shell argument or a public issue.
The file is plaintext credential storage, not encryption. Environment wins over
.env. The component does not mint/revoke/refresh tokens; rotate externally and
restart the MCP server. More than one target gets a distinct token variable,
e.g. VMWARE_NETWORK_INSIGHT_PROD_EAST_TOKEN for prod-east.

Create credential files with restrictive permissions before entering secrets:

```sh
mkdir -p ~/.vmware-network-insight
chmod 700 ~/.vmware-network-insight
(umask 077; set -C; : > ~/.vmware-network-insight/.env)
# Populate the file using your local editor or secret manager; do not paste tokens in chat.
chmod 600 ~/.vmware-network-insight/.env
```

The no-clobber file creation intentionally refuses an existing file; do not delete
an existing credential file to repeat these instructions. Symlink credential files
are refused. Windows secret-file ACLs require operator review. Doctor checks only
local config/credential presence, not server authentication or data freshness.

TLS verification defaults on. Use trusted CA certificates (including your normal
HTTPX CA environment configuration). verify_ssl=false is a local lab exception,
not a recommended production fix. HTTP redirects and endpoint paths/credentials
inside origin are refused. Use a read-privilege appliance account; neither tool
annotations nor the optional host exposure filter replaces platform authorization.

Local MCP host configuration uses the absolute installed executable path shown in
README; do not copy credentials into host JSON. All calls audit to the existing
family audit store. Follow [API contract](api-contract.md) for 401/403/schema errors.

A separate maintainer environment has NSX and Network Insight, but this workstation
has no connection configuration for it. Configure origin/token locally and share
only the configuration path. Exact appliance/API versions and NSX collector
coverage remain unmeasured until that environment is actually queried.
