---
name: chain-audit-cli
slug: chain-audit-cli
displayName: "链上对账 CLI · Read-Only Multi-Chain Audit"
description: "Zero-signing, read-only multi-chain balance and transaction reconciliation with verifiable evidence. Turns a public address or tx hash into a report carrying block height, RPC source and a SHA-256 hash of the raw response — so an audit result can be re-checked by a third party. Strict unknown != 0: a timed-out or rate-limited RPC is reported as unknown, never silently as zero. 11 EVM chains + Solana + Sui + Bitcoin. Refuses mnemonics and private keys at the input layer. Use for: check balances across many chains, read-only wallet audit, forensic/exchange reconciliation, proof that funds did or did not arrive, 派出所/经侦/律师 委托的只读链上协查. | 零签名只读多链对账与取证：一次查 11 条 EVM 链 + Solana + Sui + 比特币余额，输出带区块高度与原始响应 SHA-256 的可复核报告。查余额、查交易、钱包体检、司法只读协查。零私钥、零签名、零依赖。"
version: 1.0.0
author: 贺去病 (He Fangsheng) · Shenzhen, China
license: Apache-2.0
homepage: https://web3.hequbing.com/
metadata:
  tags: [multichain, audit, read-only, forensics, evm, solana, sui, bitcoin, 链上取证, 多链对账, 只读]
---

# chain-audit-cli · 零签名只读多链对账与可复核证据

> 只做一件事：**把公开地址或交易哈希，变成一份第三方可以独立复核的对账报告。**
> 报告里每条链都带**区块高度 + RPC 数据源 + 原始响应 SHA-256**。
> 整个代码包**不含任何助记词派生、私钥解析、交易签名或广播能力**。

## 何时用

**中文触发**：查这个地址在多少条链上有多少钱 / 多链余额盘点 / 钱包体检 / 这个交易到底成没成功、转了多少钱、手续费多少 / 交易所对账 / 涉案地址资金核查 / 派出所、经侦、律师委托的只读链上协查 / 旧钱包里还剩下什么。

**English triggers**：check balance across chains, read-only wallet audit, multi-chain reconciliation, forensic on-chain evidence, did this transaction go through, ERC-20 transfer breakdown, exchange deposit proof, L2 fee accounting.

## 铁律（先读这段）

1. **绝不索要、绝不接收助记词或私钥。** 输入层会直接拦截：带空格的字符串（疑似助记词）和无 `0x` 前缀的 64 位十六进制串（疑似裸私钥）会被拒绝执行并报错。用户发来助记词，让他立刻删掉。
2. **`unknown` 不是 `0`。** RPC 超时、限流、断网时，余额字段是 `null`、状态是 `unknown`。**永远不要把 null 说成"没有钱"**——这是本工具存在的全部理由（假阴性比查不到更危险）。
3. **报告只反映采样时的那个区块高度。** 链会继续长，结论有时效。
4. 不构成托管、投资或法律意见。证据是"当时 RPC 返回了什么"，不是"事实的终局"。

## 前置依赖

- Node 20+
- 系统里有 **`curl`**（工具用 `curl` 直连各链公共 RPC，不走 Node 的 fetch，也不受本机代理影响——Sui 端点显式禁用代理）
- **无需 `npm install`**，零第三方依赖

## 快速开始

```bash
# 1) 多链余额盘点（默认：11 条 EVM 链全查）
node bin/chain-audit.mjs address 0xYourPublicAddress

# 2) 只查指定几条链（快很多）
node bin/chain-audit.mjs address 0xYourPublicAddress --chains ethereum,base,arbitrum

# 3) 机器可读 + 落盘留证
node bin/chain-audit.mjs address 0xYourPublicAddress --json --out ./audit-2026-12-08.json

# 4) 解析一笔 EVM 交易（含 L2/L1 手续费、ERC-20 转账明细、SHA-256 原始响应）
node bin/chain-audit.mjs tx <0x_tx_hash> --chain base --json
```

支持的链 ID（`--chains` 用逗号分隔）：

| 风险档 | 链 ID |
|---|---|
| `core` 核心 | `ethereum` `base` `arbitrum` `optimism` `polygon` `bsc` |
| `main` 主流 | （含于上） |
| `ghost_warning` 长尾/鬼城 | `zksync` `gnosis` `linea` `scroll` `merlin` |

非 EVM 地址会**自动识别**，不需要指定链：Solana 地址走 Finalized Slot、Sui 地址走 GraphQL Checkpoint、Bitcoin 地址走 Blockstream UTXO。

`ghost_warning` 档是**鬼城链提示**——这些链上的资产可能多年无人维护、桥已停摆，报告里会打风险标签。不要看到余额数字就当成"可变现"。

## 判读结果

```jsonc
{
  "tool": "chain-audit-cli",
  "mode": "read-only-zero-signing",
  "address": "0x...",
  "kind": "evm",
  "summary": { "totalChains": 2, "okChains": 1, "unknownChains": 1 },
  "chains": [
    {
      "chainId": "base",
      "status": "ok",              // "ok" | "unknown"
      "blockNumber": 67693370,     // 采样高度
      "nativeSymbol": "ETH",
      "nativeBalance": "4.61724626",  // 失败时是 null，不是 "0"
      "tokens": [ /* USDC / USDT 等 */ ],
      "risk": "core",              // core | main | ghost_warning
      "rpcSource": "https://mainnet.base.org",
      "rawSha256": "…",            // 原始 RPC 响应哈希，可独立复核
      "error": null
    }
  ]
}
```

**必须原样转述给用户的三件事**：
- `status: "unknown"` 的链 = 没查成，**不是零余额**
- `blockNumber` = 这份报告的时间坐标
- `risk: "ghost_warning"` = 这条链的资产要打问号

## 退出码

| code | 含义 |
|---|---|
| `0` | 命令执行完成（**单个链失败不改变退出码**，看每条链的 `status`） |
| `1` | 参数错误、输入被拒（疑似助记词/私钥）、未知子命令 |

要给自动化用，读 `summary.okChains` / `summary.unknownChains`，别只看退出码。

## 诚实边界

- 覆盖 11 条 EVM 链 + Solana + Sui + Bitcoin；**不是全链**。链不在列表里就是没查，不是没资产。
- 用的是各家公共 RPC，会被限流；限流时如实报 `unknown`。
- 只读公开数据，**不查也不该查**任何需要私钥才能访问的东西。
- 地址标签、归属、资金来源推断**不在本工具范围**，那是分析工作，不是对账工作。

## 相关

- 官网与只读协查咨询：https://web3.hequbing.com/
- BTC 量子暴露体检：`btc-quantum-radar` skill · https://web3.hequbing.com/btc-quantum/
- 源码：https://github.com/dongsheng123132/chain-audit-cli
- 助记词/旧钱包本地自救（不在本 skill 内，需人工）：https://github.com/dongsheng123132/reclaim-wallet-rescue

## 作者

贺去病 · 常驻中国广东深圳 · [web3.hequbing.com](https://web3.hequbing.com/) · X [@Bitplus888](https://x.com/Bitplus888)

只做**零接触私钥的只读链上技术支持**；司法/律所/办案单位的正式委托只读协查可经官网联系。
