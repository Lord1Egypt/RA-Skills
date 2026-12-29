---
name: graph-aave-mcp
description: Aave V2/V3/V4 MCP server — 70 tools across 20 Graph subgraphs + Aave V4 API + on-chain view contracts. Reserves, positions, live V3 cross-market APY comparison, cross-chain liquidation risk monitoring with live HF confirmation, v5.1.0 liquidators and account risk history, Ethereum deficit recovery and governance risk parameters, governance, V4 hubs/spokes, Base equity gap shock and oracle status, loan-swap analytics, exchange rates, swap quotes, rewards, protocol history, and a durable findings store that survives context compaction.
version: 4.3.13
metadata:
  openclaw:
    requires:
      env:
        - GRAPH_API_KEY
    primaryEnv: GRAPH_API_KEY
    envVars:
      - name: GRAPH_API_KEY
        required: true
        description: API key for The Graph network. Free at https://thegraph.com/studio/ (100K queries/month).
    emoji: "📊"
    homepage: https://github.com/PaulieB14/graph-aave-mcp
---

# graph-aave-mcp

MCP server for Aave V2, V3, and V4 — 70 tools across 20 Graph subgraphs + the Aave V4 API + on-chain view contracts.

## Setup

```bash
npm install -g graph-aave-mcp
graph-aave-mcp
```

Or add to Claude Code:

```bash
claude mcp add graph-aave -- graph-aave-mcp
```

Set your Graph API key (free at https://thegraph.com/studio/):

```bash
export GRAPH_API_KEY=your-key-here
```

## What it does

- **V2/V3** (16 tools): Reserves, positions, liquidations, borrows, supplies, flash loans, governance across 10 subgraphs on 6 chains (Ethereum, Arbitrum, Base, Polygon, Optimism, Avalanche). Avalanche V3 (`2h9woxy8RTjHu1HJsCEnmzpPHFArU33avmUh4f71JpVn`) and V2 (`EZvK18pMhwiCjxwesRLTg81fP33WnR6BnZe5Cvma3H1C`) are queried by subgraph ID. On Avalanche V2, reported TVL is available liquidity plus debt because `totalLiquidity` and `totalDeposits` go negative on USDC.e, WAVAX, USDT.e, and DAI.e. `get_aave_reserves` and `get_v4_reserves` accept `symbols` / `limit` / `compact` — use them, the unfiltered Ethereum response is ~28k tokens. `_humanReadable.availableLiquidity` is aToken supply minus debt, and `*APY` is compounded. `_freshness.lagSeconds` is subgraph lag.
- **Liquidation Risk** (10 tools): Cross-chain health factors, risk scores, risk alerts, at-risk positions, top liquidators, and account risk history across 5 chains, with **live on-chain HF confirmation against Aave view contracts**. Queried by permanent subgraph ID (`/subgraphs/id/…`, `GRAPH_API_KEY` in the Authorization header) so republishes, including Risk Intelligence v5.1.0, stay current. Ethereum `AQhBTEUat8EKFz7sntqTo3fMYusJ3BbQbi4uGiwT5oD3` (Aave V3 and Compound V3), Arbitrum `C4EGD574KuKV8GeAnaTkwjQ5fRtZYAMBMFSyimRXijqY`, Base `Bf9yBDX9XrpNXLkfktdaSYBbfswdxcFkXzdMmBvL83SF`, Polygon `FBVyahKnFFc1b6E7CpRHK59whHta3AkLCAgqfpReXAvK`, Optimism `9hdBacnHPDmiMCNjdFUcPFgGcPPnYWrofsKvqjoEvcKu`. v5.1.0 keeps `positions`, `protocolStats_collection`, `riskAlerts`, `liquidationCalls`, and `healthFactorSnapshots`, and adds `aaveLiquidators`, `aaveLiquidatorAssets`, `aaveRiskHistories`, `aaveAccountStates`, `aaveAccountObservations`, and `aaveReserveAssets`. `get_at_risk_positions` defaults to `minDebtUsd=1000` and reports the applied filter; pass `0` to include dust. `get_top_liquidators` ranks `aaveLiquidators` by `liquidationCount`. `get_account_risk_history` returns lifetime min HF, risk-category transitions, liquidation count, latest account state, and recent observations.
- **Deficit & Recovery** (1 tool): `get_protocol_deficit` reads Aave V3 Ethereum Deficit & Recovery v0.2.0 (`7P8rxnUoaFbEXa2vYtopJHhRE8ontaoUndH4M8Q4BpKx`) for per-reserve bad debt created, covered, outstanding, and peak, plus episodes and movements. Optional `activeOnly` (movements stay on active episodes), `symbol`, and `limit`.
- **Governance Risk** (1 tool): `get_risk_parameter_changes` reads Aave V3 Ethereum Governance Risk v0.2.0 (`9tCMX6S4hPFZeg6WXQf5WJFR8ZWuKZfETB2PsuZCpV57`) for current `parameters` and recent `parameterChanges`. ParameterChange uses `transaction`, not `transactionHash`, and includes `timestampIso`. Optional `symbol`, `key`, and `limit`.
- **Live RPC** (3 tools): `get_live_user_account_data`, `get_live_reserve_detail`, `get_v3_position_risk`. The position-risk tool prices collateral from AaveOracle (shock HF, drop to HF 1, repay/add to a target HF, LTV-0 / frozen / supply-cap flags) because subgraph prices can lag. Supply-cap flags skip dust (under $1 or under 0.1% of collateral), frozen reserves, and caps whose utilization is not a sane percentage. A malformed address is an invalid-address error, not an RPC failure. An empty wallet is reported as no open position. Public RPC fallbacks plus 429 backoff. Set `ETHEREUM_RPC_URL` / `BASE_RPC_URL` for production. `get_v3_position_risk` accepts `rpcUrl`.
- **V3 rates** (1 tool): `compare_aave_rates`. Live borrow and supply APY across every Aave V3 mainnet market from `https://api.v3.aave.com/graphql` (no key). Default symbols are the major stablecoins. `minLiquidityUsd` / `amountUsd` keep a small pool from winning a large borrow, and warn above 20% of available liquidity. Horizon is permissioned; EtherFi and Lido restrict collateral. `excludePermissioned` drops Horizon.
- **Where it's cheaper** (2 tools): `where_is_cheaper` compares rates. `draft_defisaver_recipe` encodes unsigned `@defisaver/sdk` calldata for a Safe or DSProxy and checks action ids against defisaver-v3-contracts mainnet (`1cd803df`). Encoded moves: Aave V3 Core/Lido/EtherFi and Spark, to those markets, Compound v3, one Morpho Blue market, or one Fluid Vault T1. Liquity V2, Maker, Sky, and Aave V4 are named from the contracts and not encoded. The recipe is a Balancer flash loan, payback, withdraw, supply, collateral switch, and borrow. It does not simulate, sign, submit, or hold keys. `where_is_cheaper` still has to pass before a move is worth signing: Ethereum only, subgraph position when `GRAPH_API_KEY` is set, otherwise the public Aave V3 API. Collateral and debt USD values are then repriced from the live Aave V3 oracle. Spark, Compound, Maker, and Sky rates are on-chain reads. Morpho and Fluid are public APIs. Liquity is the stats API. Aave V4 has no LTV in the payload, so it is not recommended. BOLD and DAI are not the same debt.
- **Findings store** (4 tools): durable per-session findings that survive context compaction
- **V4 API** (16 tools): Hubs, spokes, reserves, exchange rates, user positions, activities, swap quotes, claimable rewards. Hub, reserve, and user reads default to Ethereum + Base + Avalanche and report `chainsCovered`.
- **Loan swaps** (3 tools): `get_v4_loan_swaps`, `get_v4_loan_swap_stats`, `get_v4_borrow_swap_quote` (quote only, no order signing)
- **V4 Omnigraph** (5 tools): hub flows, user risk trajectory, liquidation post-mortems, treasury flows, spoke config history. Default Ethereum; `network: "avalanche"` is supported. Ethereum hubs include Sentora and Global Dollar. Spoke name `Bluechip` is ambiguous.
- **V4 Subgraph** (6 tools, Base default / Ethereum / Avalanche): liquidations by liquidator/user, hub asset rates + fees, config-change history, daily hub flows, user risk premium + activity, treasury events
- **Base stocks** (2 tools): `simulate_stock_gap_shock`, `get_oracle_status`

## What's new

- Risk Intelligence v5.1.0: `get_top_liquidators` and `get_account_risk_history` on the existing 5 `risk-*` subgraph IDs
- `get_protocol_deficit` for Aave V3 Ethereum bad debt, coverage, episodes, and movements
- `get_risk_parameter_changes` for Aave V3 Ethereum LTV, liquidation threshold, cap, and related parameter history
- `where_is_cheaper`: cross-protocol borrow comparison for an Aave Ethereum position. A move is recommended only when collateral, max LTV, liquidity, and health factor all fit
- `compare_aave_rates`: live Aave V3 borrow and supply APYs across every mainnet market, cheapest borrow first, with liquidity and permission notes
- `get_v3_position_risk`: invalid addresses fail before RPC, empty wallets say there is no open position, and supply-cap flags skip dust, frozen reserves, and absurd cap percentages
- `get_v3_position_risk`: live Aave V3 position risk from Pool, PoolDataProvider, and AaveOracle, including shock HF and a subgraph price warning above 2%
- V3 `availableLiquidity` is derived (aToken − debt) and reserve answers include `_freshness` (block, timestamp, lag)
- V3 APYs are compounded the way the Aave UI does; `supplyAPR` keeps the linear ray figure
- V4 hub, spoke, reserve, and user reads default to Ethereum + Base + Avalanche (pass `chainId` to narrow)
- `get_live_reserve_detail` tries several public RPCs and backs off on HTTP 429
- Base equities: `simulate_stock_gap_shock` and `get_oracle_status` (Chainlink 24/5, weekend-update flag)
- Loan swaps: `get_v4_loan_swaps`, `get_v4_loan_swap_stats`, and a read-only `get_v4_borrow_swap_quote`. `get_v4_user_activities` takes `types` and includes `BORROW_SWAP` by default

## What's new in 4.2.0 – 4.3.x

- V4 subgraph tools: Base (Coinbase tokenized-stocks hub) by default, Ethereum optional via `network`
- Dead backends fail loudly instead of returning empty data; reserve tools accept `symbols` / `limit` / `compact`

## Added in 4.1.0

- Live on-chain reads — every reported health factor is double-checked against the Aave protocol's view contracts before surfacing
- Durable findings store — investigations persist across context-window compaction so multi-step analyses don't lose state

## Example questions

- "What are the top Aave V3 markets on Ethereum by TVL?"
- "Compare WETH borrow rates across all chains"
- "Which positions are at risk of liquidation on Arbitrum?"
- "Who are the top Aave liquidators on Ethereum?"
- "What is the lowest health factor wallet 0x... has had?"
- "How much Aave Ethereum bad debt is still outstanding?"
- "What USDC risk parameters changed recently on Aave Ethereum?"
- "Show me Aave V4 hub utilization"
- "Is wallet 0x... at risk of liquidation on any chain — and confirm the HF on-chain?"

## Links

- npm: https://www.npmjs.com/package/graph-aave-mcp
- GitHub: https://github.com/PaulieB14/graph-aave-mcp
