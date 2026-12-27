## Delivery case | Queries & structured data (JSON)

### Input

A user asks about brand mentions on a platform; the AI reads a real package.json data file, and only the relevant fields are kept before feeding it in:

```json
{
  "private": true,
  "version": "3.5.48",
  "packageManager": "pnpm@12.29.0",
  "type": "module",
  "scripts": {
    "dev": "node scripts/dev.js",
    "build": "node scripts/build.js",
```

### Output

Anchor call-chain minimal slice fed to the AI while it reads this material to fulfill the intent: 1,682 tokens -> 34 tokens, 98.0% reduction, 100.0% key-information retention, syntax error delta 0.

```json
{
  "private": true,
  "version": "3.5.48",
  "packageManager": "pnpm@12.29.0"
}
```

> Note: only local paths and internal IDs are redacted; code lines and the actual slice are unchanged.
