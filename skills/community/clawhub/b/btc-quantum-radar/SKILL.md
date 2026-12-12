---
name: btc-quantum-radar
slug: btc-quantum-radar
displayName: "BTC 量子雷达 · Bitcoin Quantum Exposure Radar"
description: "Read-only Bitcoin public-key quantum-exposure inspector. Tells you whether an address/UTXO has already revealed its ECDSA public key on-chain — the precondition for a Shor's-algorithm (quantum) key recovery — plus a raw-block canary radio that watches new blocks for fresh exposures. Zero private keys, zero signing, zero npm dependencies. Use when asked: is this BTC address quantum-safe / quantum-vulnerable, has my public key leaked on chain, are old P2PK Satoshi-era addresses exposed, which Bitcoin addresses are at risk from quantum computers, check a Bitcoin Puzzle bounty address. | 只读检查比特币地址公钥是否已在链上暴露（量子攻击的前置条件）：查某个 BTC 地址有没有量子风险、公钥泄露没有、P2PK 老地址还安不安全、比特币谜题赏金地址进度。零私钥、零签名、零依赖。"
version: 1.0.0
author: 贺去病 (He Fangsheng) · Shenzhen, China
license: Apache-2.0
homepage: https://web3.hequbing.com/btc-quantum/
metadata:
  tags: [bitcoin, quantum, security, read-only, crypto, audit, btc, 量子, 比特币, 安全审计]
---

# BTC Quantum Radar · 比特币公钥量子暴露雷达

> 判据只有一条：**这个地址的公钥，是不是已经躺在链上了？**
> 在链上 = 掌握公钥的人可以直接跑 Shor 算法求私钥（等量子机够大）；不在链上 = 现在还算安全。
> 本工具**只读**，不做任何签名、派生或广播。

## 何时用

**中文触发**：查某个 BTC 地址有没有量子风险 / 公钥泄露 / 量子攻击风险 / 这个老地址还能不能收币 / P2PK 地址安不安全 / 比特币谜题（Puzzle）赏金到哪了 / 扫新块看有没有新的公钥暴露。

**English triggers**：is this Bitcoin address quantum-safe, quantum-exposed, has my public key leaked, ECDSA pubkey exposure check, P2PK Satoshi address vulnerability, Bitcoin puzzle bounty status, post-quantum Bitcoin risk.

## 铁律（先读这段）

1. **绝不索要、绝不接收助记词或私钥。** 本工具只需要**公开地址**或 `txid:vout`。用户发来助记词/私钥，直接让他删掉，不要粘贴进任何命令行。
2. **`unexposed` ≠ 永远安全。** 它只表示"到目前为止没观察到公钥"。**任何人未来花这笔钱都会把公钥永久揭露**——一次花费，暴露该公钥名下的所有历史与未来输出。
3. **`insufficient_evidence` 不是"安全"。** 数据源拿不全时工具会明确说证据不足，不要把它翻译成"没问题"。
4. 本工具给的是**暴露事实**，不是价格判断、不是投资建议。

## 快速开始（Node 20+，无需 npm install）

```bash
# 查一个地址（文本报告，人读）
node bin/btc-quantum-check.mjs 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa

# 查一个具体 UTXO（交易输出）
node bin/btc-quantum-check.mjs <txid>:0

# 机器可读（AI 用这个）
node bin/btc-quantum-check.mjs bc1q... --json

# 换数据源（mempool.space 或 blockstream.info，默认 mempool）
node bin/btc-quantum-check.mjs bc1q... --source blockstream --json
```

**扫新块看有没有新的公钥暴露（金丝雀雷达）**：

```bash
node scripts/scan-canary.mjs --dry-run --max-blocks 3   # 先干跑，不落盘
node scripts/scan-canary.mjs --max-blocks 6             # 真跑，原子写 canary-events.json
```

监控名单在 `public/data/canary-watchlist.json`（P2PK 老地址、比特币谜题赏金地址等公开研究集合），事件落在 `public/data/canary-events.json`。

## 判读结果

| `verdict` | 中文 | 含义 | 该怎么说 |
|---|---|---|---|
| `exposed` | 公钥已暴露 | 找到确凿的链上花费证据，公钥已公开 | 一旦出现足够强的量子计算机，这个地址的私钥可被直接推回 |
| `caution` | 脚本已揭露公钥 | 输出脚本本身携带公钥（典型 P2PK / 早期挖矿地址） | 从未花过也暴露了——公钥写死在脚本里 |
| `unexposed` | 未观察到暴露 | 扫过的数据里没有公钥证据 | 目前安全，但**下次花费即暴露**；不要承诺"永远安全" |
| `insufficient_evidence` | 证据不足 | 数据源不全 / 翻页被截断 | 明确说"查不出来"，**不要说安全** |

关键字段：

- `exposure.pubkeyExposed`：`true` / `false` / **`null`（未知）** —— 遵守 `unknown ≠ false`
- `exposure.exposedPubkeys[]`：链上找到的 33 字节压缩公钥
- `exposure.evidenceTxs[]`：证据交易（含 `txid` / `vin` / `blockHeight`）
- `coverage.truncated`：数据被截断，结论不完整
- `coverage.caveats[]`：必须原样转述给用户的限制说明
- `hygieneGuide[]`：操作建议（换新地址、别复用收款地址等）

## 退出码

| code | 含义 |
|---|---|
| `0` | 检查完成（**注意：`exposed` 也是 0**，暴露是有效结论不是错误） |
| `1` | 检查失败，或 `insufficient_evidence` 且数据被截断 |
| `2` | 参数不合法 |

机器调用请判 `verdict` 字段，不要拿退出码当"安全/不安全"用。

## 诚实边界

- 支持标准脚本类型（P2PKH / P2SH / P2WPKH / P2WSH / P2TR）；冷门脚本可能识别不出，此时给 `insufficient_evidence` 而不是瞎猜。
- 只读公共 Esplora 接口，受上游限流影响；被限流会如实报"证据不足"。
- **不预测量子计算机什么时候来。** 工具回答"暴露了没有"，不回答"还有几年"。
- 不构成投资建议、不构成法律意见。

## 相关

- 在线版（免安装）：https://web3.hequbing.com/btc-quantum/
- 源码：https://github.com/dongsheng123132/btc-quantum-radar
- 配套只读多链对账：`chain-audit-cli` skill
- 助记词/旧钱包本地自救（不在本 skill 内，需人工）：https://github.com/dongsheng123132/reclaim-wallet-rescue

## 作者

贺去病 · 常驻中国广东深圳 · [web3.hequbing.com](https://web3.hequbing.com/) · X [@Bitplus888](https://x.com/Bitplus888)

只做**零接触私钥的只读链上技术支持**；司法/律所/办案单位的正式委托只读协查可经官网联系。
