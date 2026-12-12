---
name: tolstoy
description: Connect OpenClaw to Tolstoy, the agentic platform for AI-native ecommerce brands. Search your store's products and media library, upload media, read your saved models, templates, projects and credit usage, read store analytics, and send requests to the Tolstoy Agent. Use when the user wants to work with their Tolstoy workspace.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🎬"
    homepage: https://www.gotolstoy.com/mcp
    requires:
      bins:
        - openclaw
---

# Tolstoy

Connect OpenClaw to **Tolstoy**, the agentic platform for AI-native ecommerce brands. Manage your Tolstoy workspace from chat: your store's products, your media library, uploads, saved models, templates, projects, credit usage, and store analytics.

Tolstoy exposes its remote MCP server over Streamable HTTP, secured with OAuth 2.1 + PKCE. There are no API keys to paste; the OAuth sign-in runs on first connect.

Source and docs: https://github.com/GoTolstoy/mcp

## Setup

1. Save the Tolstoy server in OpenClaw:

   ```bash
   openclaw mcp set tolstoy '{"url":"https://apilb.gotolstoy.com/mcp/v1/mcp","transport":"streamable-http","auth":"oauth"}'
   ```

2. Sign in to your Tolstoy account and pick the workspace to connect:

   ```bash
   openclaw mcp login tolstoy
   ```

3. Check the connection:

   ```bash
   openclaw mcp doctor tolstoy --probe
   ```

To disconnect, run `openclaw mcp logout tolstoy`, or `openclaw mcp unset tolstoy` to remove the server.

## Tools

- `search_products`: find products in your store's catalog, with their variants and ids.
- `get_brand_context`: read your store's brand profile: logos, colors, fonts, audience, and size guide.
- `connect_products`: open the Tolstoy panel to connect your product catalog: a Shopify store, a product file, or a feed.
- `search_media`: search your library videos and images.
- `get_media`: read a media item's details: tagged products, creator, expiry, and source file.
- `analyze_media`: ask one question about a video or audio file. Spends credits and changes nothing in your library.
- `start_media_upload` / `finish_media_upload`: upload a local file to your library from a client that can run shell commands.
- `upload_media_from_panel`: open the Tolstoy panel and pick files to upload to your library.
- `search_fashion_models`: find your saved Tolstoy models: people with reference images.
- `save_fashion_model`: save existing images of one person as a new saved model.
- `search_templates` / `get_template`: find and read content templates.
- `search_projects`: list your projects and their folders.
- `list_skills` / `get_skill`: read Tolstoy's creative skills, the guidance the Tolstoy Agent follows.
- `run_agent`: send a request to the Tolstoy Agent, including requests about the platforms connected under Settings > Connectors. A turn spends credits.
- `get_agent_chat` / `stop_agent`: read or stop a Tolstoy Agent chat.
- `get_generation`: read a generation's status and the library items it saved.
- `list_voices`: search the voice library and its voice previews.
- `get_usage`: read your workspace's credit balances and usage for this billing period.
- `list_workspaces`: list your Tolstoy workspaces; `currentAppKey` is the workspace of this connection.
- `get_store_analytics`: read a store's analytics report: its Tolstoy widgets, and the event and shopper counts of each event it sends with the Tolstoy SDK.

## How to use it

- Start with one product or a small collection so the user can review a concrete result.
- Find products with `search_products` and use the returned ids. Never invent a product id.
- Before calling `run_agent` or `analyze_media`, tell the user that the call spends workspace credits and confirm they want it. Use `get_usage` when they ask about remaining credits.
- Before uploading or saving anything to the library, confirm the files with the user.
- If the wrong workspace is connected, check `list_workspaces` and have the user reconnect with `openclaw mcp login tolstoy`.

## Platforms the brand connects in Tolstoy

A brand connects its other platforms once in the Tolstoy platform, under **Settings > Connectors**. The Tolstoy Agent can then work with them through `run_agent`. There is no separate MCP tool per platform.
