# Connect the Foldsquare MCP server

Server address: `https://foldsquare.nowinstore.com/api/v1/mcp` (streamable HTTP, OAuth sign-in)

## Claude and the Claude desktop app

1. Open **Settings**, then **Connectors**, and select **Add custom connector**.
2. Name it Foldsquare, paste the server address and select **Add**.
3. Select **Connect**, sign in to Foldsquare and select **Allow**.

## Claude Code

```bash
claude mcp add --transport http foldsquare https://foldsquare.nowinstore.com/api/v1/mcp
```

Then type `/mcp`, select foldsquare and sign in.

## ChatGPT

Add Foldsquare from its [ChatGPT listing](https://chatgpt.com/plugins/plugin_asdk_app_6ac973b350e481918a2f8ac2a1b91bdd).

## Other clients

Add a remote MCP server with the address above. The client has to support OAuth.

## Sign in without a password

People who joined through their store may not have a Foldsquare password. On the sign-in page they can select **Continue with** their store, or **Use a code from your store admin instead**.

## Help

- [Foldsquare help center](https://help.nowinstore.com/portal/en/kb/foldsquare)
- [Foldsquare](https://www.nowinstore.com/foldsquare)
