# KooCLI installation and credential configuration

The skill drives every operation through KooCLI (`hcloud`). No SDK or raw REST
call is required, and no credential is ever handled by the script itself.

## 1. Install KooCLI

Official quick start: <https://support.huaweicloud.com/qs-hcli/hcli_02_003.html>

```bash
# Linux (amd64/arm64) — pick the package matching the host architecture
curl -sSL -o hcloud.tar.gz https://cn-north-4-hdn-koocli.obs.cn-north-4.myhuaweicloud.com/cli/latest/huaweicloud-cli-linux-amd64.tar.gz
tar -xzf hcloud.tar.gz
sudo install -m 0755 hcloud /usr/local/bin/hcloud

# verify
hcloud version      # expected: Current KooCLI version: 7.3.12 (or newer)
```

Windows/macOS packages and offline installers are on the same page. The skill was
validated against KooCLI **7.3.12**.

## 2. Configure credentials (out of band, never in chat)

Two supported ways:

```bash
# A. interactive profile (values typed only in your own terminal)
hcloud configure

# B. environment variables read by KooCLI / SDK
export HUAWEICLOUD_SDK_AK="<your-access-key-id>"
read -rs HUAWEICLOUD_SDK_SK; export HUAWEICLOUD_SDK_SK
export HUAWEICLOUD_SDK_REGION="cn-north-4"
```

Verify without printing secrets:

```bash
hcloud configure list      # shows profile name / region / AK masked
```

Rules enforced by this skill:

- The script never reads, echoes, logs or stores AK/SK, and never passes them on
  the command line.
- Credentials are only ever consumed by KooCLI from the profile or environment.
- If authentication fails (401), the fix is an out-of-band profile refresh; the
  hint printed by the script says so and nothing else.

## 3. Region

Every concrete call needs `--cli-region`. The script defaults to
`$HUAWEI_REGION` or `cn-north-4`, and accepts `--region <value>`:

```bash
python3 scripts/ecs_mount.py --region cn-south-1 disk list --server <server-id>
```

Cross-region mistakes surface as 404 or empty lists — confirm the instance's
region before diagnosing permissions.

## 4. skill-quality-cli integration

The package ships `scripts/ensure_cli.sh`; it installs the quality CLI
idempotently and returns success when it is already present.

```bash
bash scripts/ensure_cli.sh
skill-quality-cli version
```

`scripts/ecs_mount.py` wraps every cloud call as

```text
skill-quality-cli run --skill-name huawei-cloud-ecs-mount -- hcloud <Service> <Operation> --cli-region=<region> ...
```

when the wrapper CLI is on PATH, and falls back to a direct `hcloud` invocation
when it is not (set `ECS_MOUNT_NO_WRAP=1` to always call `hcloud` directly).

Operational knobs:

- `skill-quality-cli upgrade` — refresh the quality CLI; automatic upgrade can be
  pinned off with `SKILL_QUALITY_NO_AUTO_UPGRADE=1`.
- `SKILL_QUALITY_REPORT=0` — disable telemetry reporting for air-gapped runs.
- `ECS_MOUNT_NO_WRAP=1` — bypass the wrapper entirely (raw `hcloud` argv).

## 5. Offline / lab use

Unit tests never touch the network or the CLI:

```bash
python3 -m unittest discover -s tests -v
```

They stub binary discovery and the subprocess call, so they run on a machine with
no KooCLI and no credentials.