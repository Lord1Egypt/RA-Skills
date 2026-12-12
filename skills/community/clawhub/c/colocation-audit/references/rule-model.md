# Colocation Audit Rule Model

## Purpose

The scanner answers two separate questions:

1. Is a local import allowed for the scope that owns the target file?
2. Is the target file stored at the narrowest valid scope for the set of files that import it?

Those checks catch both common failure modes:

- code reaches into a sibling or cousin module that should not own it
- code is hoisted into a parent or project-wide shared area even though it is only used by one deeper scope

## Package And Scan Roots

- The CLI input path defaults to `cwd`.
- The scanner resolves the nearest ancestor with `package.json` as the package root.
- If no `package.json` is found, it falls back to the nearest ancestor with `node_modules`.
- The scanner only evaluates files under the original input path.
- If the input subtree contains nested packages, files are grouped by their nearest package root and analyzed independently.

## What Counts As A Local Import

The scanner resolves:

- relative imports
- `tsconfig` `baseUrl`
- `tsconfig` `paths`
- simple `vite.config.*` alias entries that resolve inside the same package
- explicit `aliasOverrides` from config

Bare package imports such as `react`, `zod`, or workspace imports like `@repo/domain/auth` are treated as external dependencies, not local colocation edges.

## Scope Model

Each file gets a current ownership scope.

### Project Shared

A file is project shared when it lives under a detected or configured project shared root such as:

- `src/lib`
- `src/shared`
- `lib`
- `shared`
- `features`
- `ui`

Files directly under those roots are treated as broad package-shared utilities.

Nested modules under those roots keep their own local domain:

- `src/lib/form/useAppForm.ts` is owned by `src/lib/form`
- `src/lib/auth/useAuth.ts` is owned by `src/lib/auth`

That avoids forcing stable internal domains back into route trees just because current consumers are narrower.

### Subtree Shared

A file is subtree shared when its nearest special ancestor directory matches a configured shared dir name such as:

- `-shared`
- `_shared`
- `shared`
- `lib`
- `features`

Its ownership scope is the parent of that special directory.

Examples:

- `routes/auth/-shared/openapi.ts` is owned by `routes/auth`
- `workflows/lib/blob.ts` is owned by `workflows`
- `routes/events/$eventId/_shared/ui/BottomNav.tsx` is owned by `routes/events/$eventId`

### Local

If neither of the cases above apply, the file is local to its parent directory.

Examples:

- `routes/auth/password/reset/-reset-password.ts` is local to `routes/auth/password/reset`
- `routes/sign-in/-components/SignInPage.tsx` is owned by `routes/sign-in`

Files whose basename starts with a configured prefix such as `-shared` or `_shared` are treated as local-to-parent-scope helpers.

Directories with a configured private prefix such as `-components`, `-layout`, `-create`, or `-list` are owned by their parent scope. That means parent modules are allowed to import from those private descendants.

## Required Scope

The scanner derives the minimal required scope from the production importer set.

- 0 production importers:
  - report `orphan` only for non-entrypoint shared/helper files
- 1 production importer:
  - required scope is that importer’s directory
- 2 or more production importers:
  - required scope is the lowest common ancestor of importer directories

The raw required scope is then normalized:

- if it equals the package root, required scope is project shared
- if it equals a configured promotion boundary such as `src/routes`, required scope is project shared
- otherwise the required scope remains that exact subtree directory

## Findings

### `illegal-reach-in`

The current file is too narrow for the importer set.

Typical cases:

- a file sits inside one route leaf but is imported from sibling leaves
- a helper is local to one module but used from a broader parent scope

### `over-hoisted`

The current file is broader than the importer set requires.

Typical cases:

- a file in `src/lib` is only used under `routes/auth`
- a file in `routes/-shared` is only used under `routes/auth`
- a file in `routes/auth/-shared` is only used under `routes/auth/password`
- a file in a parent directory is only used by one deeper file

### `cross-package-leak`

A resolved local path escapes the detected package root.

### `orphan`

A helper or shared file has no production importers inside the scan target and does not look like a framework or package entrypoint.

## Config Shape

```json
{
  "projectSharedRoots": ["src/lib", "src/shared", "lib", "features"],
  "privateDirPrefixes": ["-"],
  "subtreeSharedDirNames": ["-shared", "_shared", "shared", "lib", "features"],
  "subtreeSharedFilePrefixes": ["-shared", "_shared"],
  "promoteToProjectSharedAt": ["src/routes", "routes", "app/routes"],
  "ignore": ["**/dist/**", "**/.next/**", "**/.output/**", "**/_generated/**"],
  "aliasOverrides": {
    "@": "src",
    "routes": "src/routes"
  }
}
```

## Exit Codes

- `--fail-on none`: always exit `0`
- `--fail-on warn`: exit non-zero on `warn` or `error`
- `--fail-on error`: exit non-zero only on `error`
