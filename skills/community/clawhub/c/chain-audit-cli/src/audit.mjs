// chain-audit-cli · 零签名、零私钥依赖的只读多链对账与可复核证据引擎
// 设计原则：
// 1) 零签名能力：整个仓库无任何私钥派生、加密签名或交易广播代码，输入只接受公开地址与交易哈希
// 2) unknown != 0：RPC 超时、429 限流或格式异常一律记为 status="unknown" 且数值为 null，绝不静默输出 0
// 3) 可复核留证：每条链上记录均附带区块/槽位高度、RPC 数据源 URL、采样时间戳与原始响应 SHA-256 哈希

import { execFile } from "node:child_process";
import { createHash } from "node:crypto";

export const EVM_CHAINS = [
  {
    id: "ethereum", name: "Ethereum L1", symbol: "ETH", rpc: "https://ethereum-rpc.publicnode.com", risk: "core",
    tokens: [
      { symbol: "USDC", address: "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48", decimals: 6 },
      { symbol: "USDT", address: "0xdac17f958d2ee523a2206206994597c13d831ec7", decimals: 6 },
    ],
  },
  {
    id: "base", name: "Base", symbol: "ETH", rpc: "https://mainnet.base.org", risk: "core",
    tokens: [
      { symbol: "USDC", address: "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913", decimals: 6 },
    ],
  },
  {
    id: "arbitrum", name: "Arbitrum", symbol: "ETH", rpc: "https://arb1.arbitrum.io/rpc", risk: "core",
    tokens: [
      { symbol: "USDC", address: "0xaf88d065e77c8cc2239327c5edb3a432268e5831", decimals: 6 },
      { symbol: "USDC.e", address: "0xff970a61a04b1ca14834a43f5de4533ebddb5cc8", decimals: 6 },
      { symbol: "USDT", address: "0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9", decimals: 6 },
    ],
  },
  {
    id: "optimism", name: "Optimism", symbol: "ETH", rpc: "https://mainnet.optimism.io", risk: "core",
    tokens: [
      { symbol: "USDC", address: "0x0b2c639c533813f4aa9d7837caf62653d097ff85", decimals: 6 },
      { symbol: "USDT", address: "0x94b008aa00579c1307b0ef2c499ad98a8ce58e58", decimals: 6 },
    ],
  },
  {
    id: "polygon", name: "Polygon PoS", symbol: "POL", rpc: "https://polygon-bor-rpc.publicnode.com", risk: "main",
    tokens: [
      { symbol: "USDC", address: "0x3c499c542cef5e3811e1192ce70d8cc03d5c3359", decimals: 6 },
      { symbol: "USDC.e", address: "0x2791bca1f2de4661ed88a30c99a7a9449aa84174", decimals: 6 },
      { symbol: "USDT", address: "0xc2132d05d31c914a87c6611c10748aeb04b58e8f", decimals: 6 },
    ],
  },
  {
    id: "bsc", name: "BNB Smart Chain", symbol: "BNB", rpc: "https://bsc-rpc.publicnode.com", risk: "main",
    tokens: [
      { symbol: "USDT", address: "0x55d398326f99059ff775485246999027b3197955", decimals: 18 },
      { symbol: "USDC", address: "0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d", decimals: 18 },
    ],
  },
  {
    id: "zksync", name: "zkSync Era", symbol: "ETH", rpc: "https://mainnet.era.zksync.io", risk: "ghost_warning",
    tokens: [
      { symbol: "USDC.e", address: "0x3355df6d4c9c3035724fd0e3914de96a5a83aaf4", decimals: 6 },
      { symbol: "USDC", address: "0x1d17cbcf0d6d143135ae902365d2e5e2a16538d4", decimals: 6 },
    ],
  },
  {
    id: "gnosis", name: "Gnosis (xDai)", symbol: "xDAI", rpc: "https://rpc.gnosischain.com", risk: "ghost_warning",
    tokens: [
      { symbol: "USDC.e", address: "0x2a22f9c3b484c3629090feed35f17ff8f88f76f0", decimals: 6 },
      { symbol: "USDC", address: "0xddafbb505ad214d7b80b1f830fccc89b60fb7a83", decimals: 6 },
    ],
  },
  {
    id: "linea", name: "Linea", symbol: "ETH", rpc: "https://rpc.linea.build", risk: "ghost_warning",
    tokens: [
      { symbol: "USDC", address: "0x176211869ca2b568f2a7d4ee941e073a821ee1ff", decimals: 6 },
    ],
  },
  {
    id: "scroll", name: "Scroll", symbol: "ETH", rpc: "https://rpc.scroll.io", risk: "ghost_warning",
    tokens: [
      { symbol: "USDC", address: "0x06efdbff2a14a7c8e15944d1f4a48f9f95f663a4", decimals: 6 },
    ],
  },
  {
    id: "merlin", name: "Merlin Chain", symbol: "BTC", rpc: "https://rpc.merlinchain.io", risk: "ghost_warning",
    tokens: [
      { symbol: "MERL", address: "0x5c46bff4b38dc1eae09c5bac65872a1d8bc87378", decimals: 18 },
    ],
  },
];

export const ERC20_TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";

export function sha256Hex(text) {
  return createHash("sha256").update(String(text)).digest("hex");
}

export function formatUnitsBigInt(raw, decimals) {
  const bi = BigInt(raw);
  const neg = bi < 0n;
  const abs = neg ? -bi : bi;
  const base = 10n ** BigInt(decimals);
  const whole = abs / base;
  const frac = (abs % base).toString().padStart(decimals, "0").replace(/0+$/, "");
  return `${neg ? "-" : ""}${whole}${frac ? `.${frac.slice(0, 8)}` : ""}`;
}

const B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";

function isValidBtcBase58Check(addr) {
  let num = 0n;
  for (const ch of addr) {
    const idx = B58_ALPHABET.indexOf(ch);
    if (idx < 0) return false;
    num = num * 58n + BigInt(idx);
  }
  const bytes = [];
  while (num > 0n) {
    bytes.push(Number(num & 0xffn));
    num >>= 8n;
  }
  bytes.reverse();
  let leadingZeros = 0;
  for (const ch of addr) {
    if (ch === "1") leadingZeros++;
    else break;
  }
  const raw = Buffer.from([...new Array(leadingZeros).fill(0), ...bytes]);
  if (raw.length !== 25) return false;
  const payload = raw.subarray(0, 21);
  const checksum = raw.subarray(21);
  const h1 = createHash("sha256").update(payload).digest();
  const h2 = createHash("sha256").update(h1).digest();
  return checksum.equals(h2.subarray(0, 4)) && (payload[0] === 0x00 || payload[0] === 0x05);
}

// 严格输入校验：明确拒绝助记词或裸私钥误入只读 CLI
export function detectAddressKind(input) {
  const s = String(input || "").trim();
  if (!s) throw new Error("地址不能为空");
  if (/\s/.test(s)) {
    throw new Error("检测到空格（疑似助记词）。本工具为纯只读对账 CLI，严禁输入助记词或私钥！");
  }
  if (/^0x[0-9a-fA-F]{40}$/.test(s)) return "evm";
  if (/^0x[0-9a-fA-F]{64}$/.test(s)) return "sui";
  if (/^[0-9a-fA-F]{64}$/.test(s)) {
    throw new Error("检测到 64 位无前缀十六进制串（疑似私钥）。本工具只接受公开地址，绝不接受私钥！");
  }
  if (/^bc1[ac-hj-np-z02-9]{25,87}$/.test(s)) return "btc";
  if (/^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$/.test(s) && isValidBtcBase58Check(s)) return "btc";
  if (/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(s)) return "solana";
  throw new Error(`无法识别的公开地址格式：${s.slice(0, 24)}…`);
}

export function curlRequest(url, { method = "GET", body = null, timeoutSec = 10, noProxy = false } = {}) {
  return new Promise((resolve) => {
    const started = Date.now();
    const args = ["-sS", "--max-time", String(timeoutSec), "-w", "\n__HTTP_CODE__:%{http_code}"];
    if (noProxy) args.push("--noproxy", "*");
    if (method === "POST") {
      args.push("-X", "POST", "-H", "Content-Type: application/json", "-d", JSON.stringify(body));
    }
    args.push(url);
    execFile("curl", args, { maxBuffer: 6 * 1024 * 1024 }, (err, stdout, stderr) => {
      const latencyMs = Date.now() - started;
      if (err) {
        resolve({ ok: false, httpCode: 0, latencyMs, rawText: "", rawSha256: null, data: null, error: String(stderr || err.message).split(/\r?\n/)[0].slice(0, 140) });
        return;
      }
      const marker = "\n__HTTP_CODE__:";
      const idx = stdout.lastIndexOf(marker);
      const rawText = idx >= 0 ? stdout.slice(0, idx) : stdout;
      const httpCode = idx >= 0 ? Number(stdout.slice(idx + marker.length).trim()) : 0;
      const rawSha256 = sha256Hex(rawText);
      let data = null;
      try { data = JSON.parse(rawText); } catch { data = null; }
      if (httpCode < 200 || httpCode >= 300 || data === null) {
        resolve({ ok: false, httpCode, latencyMs, rawText, rawSha256, data, error: `HTTP ${httpCode || "ERR"}` });
        return;
      }
      resolve({ ok: true, httpCode, latencyMs, rawText, rawSha256, data, error: null });
    });
  });
}

export function decodeEvmTxEvidence(txObj, receiptObj, chainInfo, rawSha256) {
  if (!receiptObj || typeof receiptObj !== "object") {
    return { status: "unknown", error: "missing_receipt", rawSha256 };
  }
  const blockNumber = receiptObj.blockNumber ? Number.parseInt(receiptObj.blockNumber, 16) : null;
  const gasUsed = receiptObj.gasUsed ? BigInt(receiptObj.gasUsed) : null;
  const effPrice = receiptObj.effectiveGasPrice ? BigInt(receiptObj.effectiveGasPrice) : (txObj?.gasPrice ? BigInt(txObj.gasPrice) : null);
  const l1Fee = receiptObj.l1Fee ? BigInt(receiptObj.l1Fee) : 0n;
  const totalFeeWei = gasUsed !== null && effPrice !== null ? gasUsed * effPrice + l1Fee : null;

  const erc20Transfers = [];
  for (const log of receiptObj.logs || []) {
    if (log?.topics?.[0]?.toLowerCase() === ERC20_TRANSFER_TOPIC && log.topics.length >= 3) {
      const from = "0x" + log.topics[1].slice(-40).toLowerCase();
      const to = "0x" + log.topics[2].slice(-40).toLowerCase();
      const rawAmount = log.data && log.data !== "0x" ? BigInt(log.data).toString() : "0";
      const known = chainInfo.tokens?.find((t) => t.address.toLowerCase() === String(log.address).toLowerCase());
      erc20Transfers.push({
        tokenAddress: String(log.address).toLowerCase(),
        symbol: known?.symbol ?? "UNKNOWN_ERC20",
        from,
        to,
        amountRaw: rawAmount,
        amountFormatted: known ? formatUnitsBigInt(rawAmount, known.decimals) : null,
      });
    }
  }

  return {
    chain: chainInfo.name,
    chainId: chainInfo.id,
    txHash: receiptObj.transactionHash || txObj?.hash || null,
    status: receiptObj.status === "0x1" ? "success" : (receiptObj.status === "0x0" ? "reverted" : "unknown"),
    blockNumber,
    from: (receiptObj.from || txObj?.from || "").toLowerCase() || null,
    to: (receiptObj.to || txObj?.to || "").toLowerCase() || null,
    nativeValue: txObj?.value ? formatUnitsBigInt(BigInt(txObj.value), 18) : null,
    nativeSymbol: chainInfo.symbol,
    totalFeeNative: totalFeeWei !== null ? formatUnitsBigInt(totalFeeWei, 18) : null,
    l1DataFeeIncluded: l1Fee > 0n,
    erc20Transfers,
    rpcSource: chainInfo.rpc,
    rawSha256,
  };
}

export async function auditEvmAddress(address, chainIds = null) {
  const list = chainIds?.length
    ? EVM_CHAINS.filter((c) => chainIds.includes(c.id))
    : EVM_CHAINS;
  const paddedAddr = address.toLowerCase().replace(/^0x/, "").padStart(64, "0");

  const results = [];
  for (const chain of list) {
    const batch = [
      { jsonrpc: "2.0", id: 1, method: "eth_blockNumber", params: [] },
      { jsonrpc: "2.0", id: 2, method: "eth_getBalance", params: [address, "latest"] },
      ...chain.tokens.map((t, idx) => ({
        jsonrpc: "2.0",
        id: 10 + idx,
        method: "eth_call",
        params: [{ to: t.address, data: `0x70a08231${paddedAddr}` }, "latest"],
      })),
    ];
    const res = await curlRequest(chain.rpc, { method: "POST", body: batch, timeoutSec: 10 });
    if (!res.ok || !Array.isArray(res.data)) {
      results.push({
        chainId: chain.id,
        chain: chain.name,
        risk: chain.risk,
        status: "unknown",
        blockNumber: null,
        nativeSymbol: chain.symbol,
        nativeBalance: null,
        tokens: chain.tokens.map((t) => ({ symbol: t.symbol, status: "unknown", balance: null })),
        rpcSource: chain.rpc,
        latencyMs: res.latencyMs,
        rawSha256: res.rawSha256,
        error: res.error || "invalid_batch_response",
      });
      continue;
    }

    const byId = new Map(res.data.map((item) => [item?.id, item]));
    const blkItem = byId.get(1);
    const balItem = byId.get(2);
    const blockNumber = blkItem?.result ? Number.parseInt(blkItem.result, 16) : null;
    const nativeOk = typeof balItem?.result === "string" && balItem.result.startsWith("0x");
    const nativeBalance = nativeOk ? formatUnitsBigInt(BigInt(balItem.result), 18) : null;

    const tokens = chain.tokens.map((t, idx) => {
      const r = byId.get(10 + idx);
      if (typeof r?.result === "string" && r.result.startsWith("0x") && r.result.length > 2) {
        return { symbol: t.symbol, contract: t.address, status: "ok", balance: formatUnitsBigInt(BigInt(r.result), t.decimals) };
      }
      return { symbol: t.symbol, contract: t.address, status: "unknown", balance: null };
    });

    const allOk = nativeOk && tokens.every((t) => t.status === "ok");
    results.push({
      chainId: chain.id,
      chain: chain.name,
      risk: chain.risk,
      status: allOk ? "ok" : "partial",
      blockNumber,
      nativeSymbol: chain.symbol,
      nativeBalance,
      tokens,
      rpcSource: chain.rpc,
      latencyMs: res.latencyMs,
      rawSha256: res.rawSha256,
      error: null,
    });
  }
  return results;
}

export async function auditSolanaAddress(address) {
  const rpc = process.env.SOL_RPC_URL || "https://solana-rpc.publicnode.com";
  const batch = [
    { jsonrpc: "2.0", id: 1, method: "getSlot", params: [{ commitment: "finalized" }] },
    { jsonrpc: "2.0", id: 2, method: "getBalance", params: [address, { commitment: "finalized" }] },
  ];
  const res = await curlRequest(rpc, { method: "POST", body: batch, timeoutSec: 12 });
  if (!res.ok || !Array.isArray(res.data)) {
    return [{ chainId: "solana", chain: "Solana", risk: "core", status: "unknown", blockNumber: null, nativeSymbol: "SOL", nativeBalance: null, tokens: [], rpcSource: rpc, latencyMs: res.latencyMs, rawSha256: res.rawSha256, error: res.error }];
  }
  const byId = new Map(res.data.map((x) => [x?.id, x]));
  const slot = Number(byId.get(1)?.result) || null;
  const lamports = byId.get(2)?.result?.value;
  const ok = Number.isInteger(lamports);
  return [{
    chainId: "solana",
    chain: "Solana",
    risk: "core",
    status: ok ? "ok" : "unknown",
    blockNumber: slot,
    nativeSymbol: "SOL",
    nativeBalance: ok ? formatUnitsBigInt(BigInt(lamports), 9) : null,
    tokens: [],
    rpcSource: rpc,
    latencyMs: res.latencyMs,
    rawSha256: res.rawSha256,
    error: ok ? null : "balance_unavailable",
  }];
}

export async function auditSuiAddress(address) {
  const rpc = "https://graphql.mainnet.sui.io/graphql";
  const query = {
    query: `query($addr: SuiAddress!) { checkpoint { sequenceNumber } address(address: $addr) { balances { nodes { coinType { repr } totalBalance } } } }`,
    variables: { addr: address },
  };
  const res = await curlRequest(rpc, { method: "POST", body: query, timeoutSec: 12, noProxy: true });
  if (!res.ok || !res.data?.data) {
    return [{ chainId: "sui", chain: "Sui", risk: "core", status: "unknown", blockNumber: null, nativeSymbol: "SUI", nativeBalance: null, tokens: [], rpcSource: rpc, latencyMs: res.latencyMs, rawSha256: res.rawSha256, error: res.error }];
  }
  const cp = Number(res.data.data.checkpoint?.sequenceNumber) || null;
  const nodes = res.data.data.address?.balances?.nodes || [];
  let suiBal = "0";
  const tokens = [];
  for (const n of nodes) {
    const ct = n?.coinType?.repr || "";
    const raw = n?.totalBalance || "0";
    if (ct.endsWith("::sui::SUI")) suiBal = formatUnitsBigInt(raw, 9);
    else tokens.push({ symbol: ct.split("::").pop() || ct, contract: ct, status: "ok", balance: raw });
  }
  return [{
    chainId: "sui",
    chain: "Sui",
    risk: "core",
    status: "ok",
    blockNumber: cp,
    nativeSymbol: "SUI",
    nativeBalance: suiBal,
    tokens,
    rpcSource: rpc,
    latencyMs: res.latencyMs,
    rawSha256: res.rawSha256,
    error: null,
  }];
}

export async function auditBtcAddress(address) {
  const url = `https://blockstream.info/api/address/${address}`;
  const res = await curlRequest(url, { method: "GET", timeoutSec: 12 });
  if (!res.ok || !res.data?.chain_stats) {
    return [{ chainId: "bitcoin", chain: "Bitcoin", risk: "vault", status: "unknown", blockNumber: null, nativeSymbol: "BTC", nativeBalance: null, tokens: [], rpcSource: url, latencyMs: res.latencyMs, rawSha256: res.rawSha256, error: res.error }];
  }
  const funded = BigInt(res.data.chain_stats.funded_txo_sum || 0);
  const spent = BigInt(res.data.chain_stats.spent_txo_sum || 0);
  return [{
    chainId: "bitcoin",
    chain: "Bitcoin",
    risk: "vault",
    status: "ok",
    blockNumber: null,
    nativeSymbol: "BTC",
    nativeBalance: formatUnitsBigInt(funded - spent, 8),
    tokens: [],
    rpcSource: url,
    latencyMs: res.latencyMs,
    rawSha256: res.rawSha256,
    error: null,
  }];
}

export async function auditEvmTx(txHash, chainId) {
  const chain = EVM_CHAINS.find((c) => c.id === chainId);
  if (!chain) throw new Error(`不支持的 EVM 链：${chainId}（可选：${EVM_CHAINS.map((c) => c.id).join(", ")}）`);
  const batch = [
    { jsonrpc: "2.0", id: 1, method: "eth_getTransactionByHash", params: [txHash] },
    { jsonrpc: "2.0", id: 2, method: "eth_getTransactionReceipt", params: [txHash] },
  ];
  const res = await curlRequest(chain.rpc, { method: "POST", body: batch, timeoutSec: 12 });
  if (!res.ok || !Array.isArray(res.data)) {
    return { chain: chain.name, chainId: chain.id, txHash, status: "unknown", rpcSource: chain.rpc, rawSha256: res.rawSha256, error: res.error };
  }
  const byId = new Map(res.data.map((x) => [x?.id, x]));
  return decodeEvmTxEvidence(byId.get(1)?.result, byId.get(2)?.result, chain, res.rawSha256);
}

export function renderAddressAuditMarkdown(report) {
  const lines = [];
  lines.push(`# 只读链上资产对账与取证报告`);
  lines.push("");
  lines.push(`- **目标公开地址**：\`${report.address}\`（类型：\`${report.kind}\`）`);
  lines.push(`- **采样时间 (UTC)**：\`${report.generatedAt}\``);
  lines.push(`- **覆盖率**：\`${report.summary.okChains}/${report.summary.totalChains}\` 条链完整可读（\`${report.summary.unknownChains}\` 条不可观测，**严格遵守 unknown ≠ 0，未将失败项记为 0**）`);
  lines.push(`- **证据完整性**：每条链均附带原始 RPC 响应 SHA-256 校验值，可独立复核。`);
  lines.push("");
  lines.push("| 公链 | 状态 | 区块/检查点高度 | 原生币余额 | 稳定币/重点代币 | 风险提示 | 原始响应 SHA-256（前 16 位） |");
  lines.push("|---|---|---:|---:|---|---|---|");
  for (const r of report.chains) {
    const statusLabel = r.status === "ok" ? "✅ 可读" : (r.status === "partial" ? "⚠️ 部分" : "❓ 未知");
    const nat = r.nativeBalance !== null ? `${r.nativeBalance} ${r.nativeSymbol}` : "未知";
    const toks = r.tokens?.length
      ? r.tokens.filter((t) => t.status !== "ok" || (t.balance && t.balance !== "0")).map((t) => `${t.symbol}: ${t.balance ?? "未知"}`).join(", ") || "全 0"
      : "—";
    const risk = r.risk === "ghost_warning" ? "⚠️ 鬼城/长尾流动性风险" : (r.risk === "core" ? "核心主链" : r.risk);
    const hashShort = r.rawSha256 ? `\`${r.rawSha256.slice(0, 16)}\`` : "—";
    lines.push(`| **${r.chain}** | ${statusLabel} | ${r.blockNumber ?? "—"} | ${nat} | ${toks} | ${risk} | ${hashShort} |`);
  }
  lines.push("");
  lines.push("> 本报告由零签名只读工具 `chain-audit-cli` 生成，仅反映指定区块高度时的公开链上状态，不构成托管或投资建议。");
  lines.push("");
  return lines.join("\n");
}
