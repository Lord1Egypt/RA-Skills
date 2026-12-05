<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: oidc

## `gthb api oidc get-oidc-custom-sub-template-for-org [options]`

- What: Get the customization template for an OIDC subject claim for an organization
- Call: `GET /orgs/{org}/actions/oidc/customization/sub`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |

## `gthb api oidc list-oidc-custom-property-inclusions-for-enterprise [options]`

- What: List OIDC custom property inclusions for an enterprise
- Call: `GET /enterprises/{enterprise}/actions/oidc/customization/properties/repo`, effect: read

| Flag | Required | What |
|---|---|---|
| `--enterprise <value>` | yes | The slug version of the enterprise name. |

## `gthb api oidc list-oidc-custom-property-inclusions-for-org [options]`

- What: List OIDC custom property inclusions for an organization
- Call: `GET /orgs/{org}/actions/oidc/customization/properties/repo`, effect: read

| Flag | Required | What |
|---|---|---|
| `--org <value>` | yes | The organization name. The name is not case sensitive. |
