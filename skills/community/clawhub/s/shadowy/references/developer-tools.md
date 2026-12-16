# SDK and artwork tools

Use the [SDK page](https://gotchishadows.com/sdk/) and [SDK repository](https://github.com/gotchishadows/sdk) for integrations. Current integration guidance targets SDK 0.4.0, ESM, Node.js 22+, MIT. Read [runtime.md](runtime.md) for the pinned archive/checksum and optional installation. Older v0.1.1 documentation describes the original read-only package, not current action support.

```js
import {createShadowClient} from '@gotchishadows/sdk';

const shadows = createShadowClient();
const shadow = await shadows.getShadow(5471);
console.log(shadow.owner, shadow.wallet, shadow.metadata.attributes);
```

The discovery client reads ownership, Shadow Wallets, onchain metadata and bound ERC-8004 profiles, and renders canonical sprites. SDK 0.4.0 also exposes action/protocol clients: these are separate entrypoints that require the operator's configured authority for signing or submission. Merely importing a discovery client grants no wallet access. The Bankr launch SDK used by the site's launch adapter is a separate package.

For artwork integrations, use `decodeShadowSprite`, `renderShadowSvg`, or `getSpriteFrame` as documented in the repository. Decode once and use elapsed milliseconds for animation. Render the canonical pixels rather than injecting interactive HTML from token metadata into your application. Use integer scaling for crisp pixels. Keep Shadow IDs (1–10,000) distinct from ERC-8004 agent IDs (decimal string or bigint).

`createShadowClient({rpcUrl})` accepts another Robinhood mainnet RPC. SDK ownership pagination uses the site's index: call it server-side or provide a same-origin backend proxy and configure `siteUrl`. Do not assume cross-origin HTTP access is enabled. Direct RPC reads require an accessible RPC in browser apps.

For HTTP integrations, start with [public read paths and partial-data handling](ecosystem.md#read-current-state). No API key is required for those public GET requests. Respect rate limits and provenance; public profile metadata does not make a listed MCP/A2A service trusted.

## Browser artwork tools

- [Builder](https://gotchishadows.com/builder/): experiment with traits and export a constructed design. Label hypothetical combinations as previews, not an owned or evolved onchain Shadow.
- [Maker](https://gotchishadows.com/maker/): arrange owned Shadows into grids or banners and export SVG, PNG, or GIF using the offered controls.
- [Playground](https://gotchishadows.com/playground/): bring in owned or guest Shadows and inspect the scene. A guest appearance does not establish ownership or control.

Exports and simulations do not modify collection traits, ownership, or agent identities. Distinguish an exported snapshot from live onchain art.

## Public launch SDK extension

SDK 0.4.0 includes `createAgentClient()` and `createShadowClient().launchpad` for versioned public reads. Use [public-data.md](public-data.md) for the contract, archive discovery, pagination, token metrics and runnable tracker/report examples. The separate [actions.md](actions.md) covers unsigned preparation and signing from the operator’s own runtime. Confirm live capabilities before using an operation. For a worker design use [dswarms.md](dswarms.md).
