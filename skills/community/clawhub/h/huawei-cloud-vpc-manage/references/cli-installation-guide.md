# KooCLI (hcloud) Installation and Authentication

## Install

Install KooCLI following the official quick-start guide:

- https://support.huaweicloud.com/qs-hcli/hcli_02_003.html

Verify installation:

```bash
hcloud version
```

This skill was authored and verified with KooCLI **7.2.2**.

## Authenticate

Option A — environment variables (recommended for agents / CI):

```bash
export HUAWEICLOUD_SDK_AK="<your-access-key>"
export HUAWEICLOUD_SDK_SK="<your-secret-key>"
export HUAWEICLOUD_SDK_REGION="cn-north-4"
```

Option B — interactive CLI profile:

```bash
hcloud configure
```

Verify the active profile (read-only, does not print the secret):

```bash
hcloud configure list
```

`project_id` is auto-resolved from the region and credentials, so it normally does not need to be
passed on the command line.

## Note

Never hardcode AK/SK into this skill or into command lines. Use environment variables or the CLI
profile only.
