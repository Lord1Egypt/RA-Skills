<!-- Generated from the API manifest and the command tree by pnpm generate. Do not edit. -->

# GitHub API: dependency-graph

## `gthb api dependency-graph diff-range [options]`

- What: Get a diff of the dependencies between commits
- Call: `GET /repos/{owner}/{repo}/dependency-graph/compare/{basehead}`, effect: read

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
| `--basehead <value>` | yes | The base and head Git revisions to compare. The Git revisions will be resolved to commit SHAs. Named revisions will be resolved to their corresponding HEAD commits, and an appropriate merge base will be determined. This parameter expects the format \`{base}...{head}\`. |
| `--name <value>` | no | The full path, relative to the repository root, of the dependency manifest file. |

## `gthb api dependency-graph export-sbom [options]`

- What: Export a software bill of materials (SBOM) for a repository.
- Call: `GET /repos/{owner}/{repo}/dependency-graph/sbom`, effect: read, deprecated

| Flag | Required | What |
|---|---|---|
| `--owner <value>` | yes | The account owner of the repository. The name is not case sensitive. |
| `--repo <value>` | yes | The name of the repository without the \`.git\` extension. The name is not case sensitive. |
