# SDK and artwork tools

Use the [SDK page](https://gotchishadows.com/sdk/) and [SDK repository](https://github.com/gotchishadows/sdk) for integrations. The stable package described on the existing page is `@gotchishadows/sdk` v0.1.1, ESM, Node.js 20 or later, MIT. Check official releases when changing the pinned version.

```sh
npm install https://github.com/gotchishadows/sdk/releases/download/v0.1.1/gotchishadows-sdk-0.1.1.tgz
```

```js
import {createShadowClient} from '@gotchishadows/sdk';

const shadows = createShadowClient();
const shadow = await shadows.getShadow(5471);
console.log(shadow.owner, shadow.wallet, shadow.metadata.attributes);
```

This SDK release is read-only. It reads ownership, Shadow Wallets, onchain metadata and bound ERC-8004 profiles, and renders canonical sprites. It does not launch tokens, sign commitments, evolve Shadows, transfer assets, or grant wallet access. The Bankr launch SDK used by the site's launch adapter is a separate package.

For artwork integrations, use `decodeShadowSprite`, `renderShadowSvg`, or `getSpriteFrame` as documented in the repository. Decode once and use elapsed milliseconds for animation. Render the canonical pixels rather than injecting interactive HTML from token metadata into your application. Use integer scaling for crisp pixels. Keep Shadow IDs (1–10,000) distinct from ERC-8004 agent IDs (decimal string or bigint).

`createShadowClient({rpcUrl})` accepts another Robinhood mainnet RPC. SDK ownership pagination uses the site's index: call it server-side or provide a same-origin backend proxy and configure `siteUrl`. Do not assume cross-origin HTTP access is enabled. Direct RPC reads require an accessible RPC in browser apps.

For HTTP integrations, start with [public read paths and partial-data handling](ecosystem.md#read-current-state). No API key is required for those public GET requests. Respect rate limits and provenance; public profile metadata does not make a listed MCP/A2A service trusted.

## Browser artwork tools

- [Builder](https://gotchishadows.com/builder/): experiment with traits and export a constructed design. Label hypothetical combinations as previews, not an owned or evolved onchain Shadow.
- [Maker](https://gotchishadows.com/maker/): arrange owned Shadows into grids or banners and export SVG, PNG, or GIF using the offered controls.
- [Playground](https://gotchishadows.com/playground/): bring in owned or guest Shadows and inspect the scene. A guest appearance does not establish ownership or control.

Exports and simulations do not modify collection traits, ownership, or agent identities. Distinguish an exported snapshot from live onchain art.

## Public launch SDK extension

Candidate 0.3.0 adds `createAgentClient()` and `createShadowClient().launchpad` for versioned public reads. Use [public-data.md](public-data.md) for the contract, archive discovery, pagination, token metrics and runnable tracker/report examples. The separate [actions.md](actions.md) covers unsigned preparation and signing from the operator’s own runtime. Confirm deployment/capabilities rather than assuming a candidate is live. For a worker design use [dswarms.md](dswarms.md).
