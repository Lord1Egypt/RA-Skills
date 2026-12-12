# Private package registries

This page describes what the Checkly CLI does with registry configuration. The agent does not read or edit these files.

## What the CLI bundles

For Playwright Check Suites, the Checkly CLI automatically bundles the `.npmrc` from the workspace root and from each workspace-member package root. Do not add those files to `include`. With pnpm 11, the CLI can also use registry settings from pnpm's global `auth.ini` for its own package downloads.

Registry configuration must reference an environment variable, never a plaintext value:

```ini
@company:registry=https://registry.example.com/
//registry.example.com/:_authToken=${NPM_TOKEN}
```

`NPM_TOKEN` is a placeholder for the user's own registry variable; Checkly does not require it.

## Where the reference is resolved

Checkly runners resolve the reference from Checkly environment variables during runner-side installs.

The CLI resolves it on the machine running `checkly deploy` or `checkly test` for CLI-side work such as embedded-package downloads and lockfile pruning, so the referenced variables must also be provided through local or CI secrets. The CLI applies sources in this per-key precedence:

1. `npm_config_*` environment variables
2. the project `.npmrc`
3. the workspace-root `.npmrc`
4. for pnpm lockfiles: pnpm's global `auth.ini`, then the user `.npmrc`; for other lockfiles: the user `.npmrc`, then `auth.ini`

## Bun and Yarn

The CLI does not use registry settings stored only in `bunfig.toml` or `.yarnrc.yml` for these CLI-side downloads. Duplicate the registry and auth settings in `.npmrc` or in `npm_config_*` variables.
