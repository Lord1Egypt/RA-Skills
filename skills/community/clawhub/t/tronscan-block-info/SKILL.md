---
name: tronscan-block-info
description: |
  Query TRON latest block, block reward, block time, producer, burned TRX, resource use,
  transaction count.
  Use when user asks "latest block", "block height", "block producer", "block reward", "burned TRX", or network load.
  Do NOT use for real-time TPS/network dashboard (use tronscan-realtime-network); tx by hash (use tronscan-transaction-info).
metadata:
  author: tronscan-mcp
  version: "1.0.5"
  mcp-server: https://mcp.tronscan.org/mcp
---

# Block Info

## Overview

| Tool | Function | Use Case |
|------|----------|----------|
| getNewestBlock | Latest chain-head block | Block number, hash, size, timestamp, witness, tx count |
| getLastestSolidityBlock | Latest solidified block | Latest solidified height, which may lag behind the chain head |
| getBlocks | Block list | Pagination, sort, filter by producer/time |
| getBlockStatistic | Block statistics | 24h payment total, block count, burn total |

## Use Cases

1. **Latest Block**: Use `getNewestBlock` for the current chain-head block. Use `getLastestSolidityBlock` when the user specifically requests the latest solidified block. Report which block type was queried.
2. **Block Reward**: Reward info can be derived from block data or chain params; block list gives block-level data.
3. **Block Time / Producer**: Use `getNewestBlock` or `getLastestSolidityBlock` for the respective block timestamp and witness (producer); use `getBlocks` for historical blocks or witness names.
4. **Burned TRX**: Use `getBlockStatistic` for 24h burn total; per-block burn may be in block payload.
5. **Resource Consumption**: Block-level resource use is reflected in block size and tx count; use `getBlockStatistic` for aggregates.
6. **Transaction Count**: Use `getNewestBlock` or `getLastestSolidityBlock` for the respective block transaction count; use `getBlocks` for multiple blocks.
7. **Network Load**: Combine `getNewestBlock`, `getBlocks`, and `getBlockStatistic` for real-time load view.

## MCP Server

- **Prerequisite**: [TronScan MCP Guide](https://mcpdoc.tronscan.org)

## Tools

### getNewestBlock

- **API**: `getNewestBlock` — Calls `/api/block/newest`; returns the latest chain-head block.
- **Use when**: User asks for the current block height, latest block hash, or newest block.
- **Input**: No arguments (`{}`).
- **Response**: In the result data, read `number`, `hash`, `size`, `timestamp` (Unix milliseconds), `witnessAddress`, `nrOfTrx`, and `confirmed`.
- **Example**: "What is the current block height on TRON?" → call `getNewestBlock`; report its number and timestamp as the chain head.

### getLastestSolidityBlock

- **API**: `getLastestSolidityBlock` — Calls `/api/block/latest`; returns the latest solidified block, whose height may lag behind the chain head.
- **Use when**: User asks for the latest solidified block or solidified block height.
- **Input**: No arguments (`{}`).
- **Response**: In the result data, read `number`, `hash`, `size`, `timestamp` (Unix milliseconds), `witnessAddress`, `nrOfTrx`, and `confirmed`.
- **Example**: "What is the latest solidified block on TRON?" → call `getLastestSolidityBlock`; report its number and timestamp as the solidified block.

For both tools, the underlying endpoints do not provide `witnessName`, `fee`, `energyUsage`, `blockReward`, `voteReward`, `confirmations`, or `netUsage`. Do not interpret placeholder zero or null values as measurements of these fields. Use `getBlocks` for those details.

### getBlocks

- **API**: `getBlocks` — Get block list with pagination, sort, filter by producer/time range
- **Use when**: User asks for "recent blocks", "blocks by producer", or "blocks in time range".
- **Input**: limit, sort (e.g. `-number`), optional producer address, start/end time.

### getBlockStatistic

- **API**: `getBlockStatistic` — Get block statistics (24h payment total, block count, burn total)
- **Use when**: User asks for "block stats", "24h blocks", or "burned TRX".
- **Response**: 24h payment, block count, burn total, and related aggregates.

## Troubleshooting

- **MCP connection failed**: If you see "Connection refused", verify TronScan MCP is connected in Settings > Extensions.
- **API rate limit / 429**: TronScan API has call count and frequency limits when no API key is used. If you encounter rate limiting or 429 errors, go to [TronScan Developer API](https://tronscan.org/#/developer/api) to apply for an API key, then add it to your MCP configuration and retry.

## Notes

- For "block reward", combine block data with `getChainParameters` (Witness category) if reward rules are needed.
- Real-time monitoring: poll `getNewestBlock` and/or `getBlockStatistic` for load and burn.
- If an MCP call fails, reports an error, or returns missing or invalid block number or timestamp, report the error or missing fields explicitly. Do not substitute zero for an unavailable height or timestamp, or present a solidified height as the chain head.
