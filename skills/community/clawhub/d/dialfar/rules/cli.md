# The CLI, the SDKs and the MCP server

Plain HTTP with curl works everywhere. Use one of these when it is installed or the project already depends on it. They read the same key.

## The `dialfar` CLI

Check for it with `command -v dialfar`. It needs Node.js 22 or later: `npm install -g @dialfar/cli`, or `npx @dialfar/cli` without installing.

```bash
dialfar numbers:lookup --number "+44 20 7946 0958"
dialfar support-numbers:search --query HSBC --country GB
dialfar calls:list --limit 5
```

- Every endpoint is a `noun:verb` command, named in each rule file. Ids are positional, everything else is a flag with the API's field name.
- It reads `DIALFAR_API_KEY`, or the key that `dialfar auth:login` saved in `~/.dialfar/config.json`.
- Answers are JSON on stdout. Errors are JSON on stderr, with exit code 1 for an API error and 2 for a usage error.

[Docs](https://docs.dialfar.com/cli) · [Source](https://github.com/Dialfar/cli)

## SDKs

- TypeScript: `npm install @dialfar/sdk` ([docs](https://docs.dialfar.com/sdks/typescript))
- Python: `pip install dialfar` ([docs](https://docs.dialfar.com/sdks/python))

## MCP server

`https://dialfar.com/api/mcp` offers the same data as tools and signs in through the browser, without a key ([docs](https://docs.dialfar.com/mcp#openclaw)).
