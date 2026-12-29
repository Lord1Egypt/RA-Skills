"use strict";
// USDC transfer on Arc (Circle's L1) from the agent's CDP wallet.
//
// CDP's managed `sendTransaction` does not cover Arc, so this does it in two
// steps: CDP signs the transaction (the private key still never leaves
// Coinbase's enclave) and this script broadcasts it on Arc's own RPC.
//
// Before anything is broadcast the signed transaction is checked field by
// field against what was asked for: same chain, same token, same recipient,
// same amount, signed by the agent wallet. Gas on Arc is paid in USDC.
const {
  serializeTransaction,
  parseTransaction,
  recoverTransactionAddress,
  encodeFunctionData,
  getAddress,
} = require("viem");

// Arc chain id → public RPC.
const ARC_RPC = {
  5042: "https://rpc.mainnet.arc.io",
  5042002: "https://rpc.testnet.arc.io",
};
const GWEI = 1_000_000_000n;
// Arc drops any transaction whose maxFeePerGas is under 20 gwei, without an
// error. Price at twice that so a move in the base fee cannot strand it.
const MIN_MAX_FEE = 40n * GWEI;
const ERC20_TRANSFER = [
  {
    type: "function",
    name: "transfer",
    stateMutability: "nonpayable",
    inputs: [
      { name: "to", type: "address" },
      { name: "amount", type: "uint256" },
    ],
    outputs: [{ type: "bool" }],
  },
];

async function rpc(url, method, params) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
  });
  const body = await res.json();
  if (body.error) throw new Error(`${method}: ${body.error.message || JSON.stringify(body.error)}`);
  return body.result;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/**
 * Send `amountUnits` (6-decimal base units) of USDC to `to` on Arc.
 * Returns the transaction hash once the transfer is confirmed.
 * Throws BEFORE broadcasting on any mismatch; after broadcasting, an error
 * carries `txHash` so the caller never pays twice.
 */
async function sendUsdcOnArc({ cdp, from, chainId, usdc, to, amountUnits, log = console.log }) {
  const url = ARC_RPC[Number(chainId)];
  if (!url) throw new Error(`No Arc RPC known for chain ${chainId}`);
  const sender = getAddress(from);
  const token = getAddress(usdc);
  const recipient = getAddress(to);
  const amount = BigInt(amountUnits);
  if (amount <= 0n) throw new Error("amount must be positive");

  const rpcChain = Number(BigInt(await rpc(url, "eth_chainId", [])));
  if (rpcChain !== Number(chainId)) {
    throw new Error(`RPC answered chain ${rpcChain}, expected ${chainId}`);
  }

  const data = encodeFunctionData({ abi: ERC20_TRANSFER, functionName: "transfer", args: [recipient, amount] });
  const [nonceHex, block, gasHex] = await Promise.all([
    rpc(url, "eth_getTransactionCount", [sender, "pending"]),
    rpc(url, "eth_getBlockByNumber", ["latest", false]),
    // Fails here — before anything is signed — if the wallet cannot cover the
    // transfer plus its gas (both are USDC on Arc).
    rpc(url, "eth_estimateGas", [{ from: sender, to: token, data }]),
  ]);
  const baseFee = BigInt(block.baseFeePerGas || "0x0");
  const maxPriorityFeePerGas = 1n * GWEI;
  let maxFeePerGas = 2n * baseFee + maxPriorityFeePerGas;
  if (maxFeePerGas < MIN_MAX_FEE) maxFeePerGas = MIN_MAX_FEE;

  const tx = {
    type: "eip1559",
    chainId: Number(chainId),
    nonce: Number(BigInt(nonceHex)),
    to: token,
    value: 0n,
    data,
    gas: (BigInt(gasHex) * 3n) / 2n,
    maxFeePerGas,
    maxPriorityFeePerGas,
  };

  const signed = await cdp.evm.signTransaction({ address: sender, transaction: serializeTransaction(tx) });
  const raw = signed.signature || signed.signedTransaction || signed;
  if (typeof raw !== "string" || !raw.startsWith("0x")) {
    throw new Error("CDP did not return a signed transaction");
  }

  const got = parseTransaction(raw);
  const signer = await recoverTransactionAddress({ serializedTransaction: raw });
  const same =
    getAddress(signer) === sender &&
    got.chainId === tx.chainId &&
    got.nonce === tx.nonce &&
    getAddress(got.to) === token &&
    (got.value || 0n) === 0n &&
    (got.data || "0x").toLowerCase() === data.toLowerCase() &&
    got.gas === tx.gas &&
    got.maxFeePerGas === tx.maxFeePerGas &&
    got.maxPriorityFeePerGas === tx.maxPriorityFeePerGas;
  if (!same) throw new Error("The signed transaction differs from the one requested — nothing was sent");

  const txHash = await rpc(url, "eth_sendRawTransaction", [raw]);
  log(`Broadcast on Arc — tx ${txHash}`);

  for (let i = 0; i < 60; i++) {
    await sleep(1000);
    let receipt = null;
    try {
      receipt = await rpc(url, "eth_getTransactionReceipt", [txHash]);
    } catch (_) {
      continue; // transient RPC error: keep waiting, the tx is already out
    }
    if (!receipt) continue;
    if (receipt.status === "0x1") return txHash;
    const err = new Error(`The transfer reverted on Arc (tx ${txHash}); no USDC moved`);
    err.txHash = txHash;
    err.reverted = true;
    throw err;
  }
  const err = new Error(
    `The transfer was broadcast (tx ${txHash}) but is not confirmed after 60s. Do NOT pay again — check the tx first.`
  );
  err.txHash = txHash;
  throw err;
}

module.exports = { sendUsdcOnArc, ARC_RPC };
