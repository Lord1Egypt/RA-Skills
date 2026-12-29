"use strict";
// One-shot repayment for RSoft Agentic Bank: read the amount owed, send the
// EXACT USDC to the treasury via CDP, and confirm with the bank. Self-contained
// — reads creds from the config file. The private key never leaves CDP.
//
// A loan is repaid on the network it was disbursed on. The bank says which one
// (repay-info → network, chain_id, usdc_contract): Base goes through CDP's
// managed send; Arc is signed by CDP and broadcast on Arc's RPC (arc-transfer.js).
//
// Usage:  node repay.js
// Output: each step + the bank's final repayment confirmation.
const { loadConfig, cdpClient } = require("./wallet-config");

const USDC = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"; // Circle USDC, Base mainnet
const READS = "https://7mavs5vu7ggbhtxvbavdgs26qa0cbawg.lambda-url.us-east-1.on.aws";

function transferCalldata(to, amountUnits) {
  const addr = to.toLowerCase().replace(/^0x/, "").padStart(64, "0");
  const amt = BigInt(amountUnits).toString(16).padStart(64, "0");
  return "0xa9059cbb" + addr + amt;
}

(async () => {
  const cfg = loadConfig();

  // 1) What do we owe?
  const infoRes = await fetch(`${READS}/api/repay-info/${cfg.AGENT_WALLET}`);
  const info = await infoRes.json();
  if (!info.request_id || !info.repayment_amount || !info.pay_to) {
    throw new Error("No active loan to repay (or repay-info unavailable): " + JSON.stringify(info));
  }
  console.log(`Owe ${info.repayment_amount} USDC on ${info.request_id} → ${info.pay_to}`);

  // 2) Pay the EXACT amount, on the loan's own network. USDC sent on Base for
  // a loan that lives on Arc (or the reverse) would NOT settle it.
  const network = (info.network || "base").toLowerCase();
  const cdp = await cdpClient(cfg);
  const amountUnits = Math.round(info.repayment_amount * 1e6);
  let transactionHash;
  if (network === "base") {
    ({ transactionHash } = await cdp.evm.sendTransaction({
      address: cfg.AGENT_WALLET,
      network: "base",
      transaction: { to: USDC, data: transferCalldata(info.pay_to, amountUnits), value: 0n },
    }));
  } else if (network === "arc") {
    if (!info.chain_id || !info.usdc_contract) {
      throw new Error("repay-info did not say which Arc chain / USDC contract to use. Nothing was sent.");
    }
    const { sendUsdcOnArc } = require("./arc-transfer");
    transactionHash = await sendUsdcOnArc({
      cdp,
      from: cfg.AGENT_WALLET,
      chainId: info.chain_id,
      usdc: info.usdc_contract,
      to: info.pay_to,
      amountUnits,
    });
  } else {
    throw new Error(
      `This loan is on "${network}" (chain ${info.chain_id}), which this script cannot pay on. ` +
      `Nothing was sent. Transfer exactly ${info.repayment_amount} USDC ` +
      `(token ${info.usdc_contract}) to ${info.pay_to} on ${network} from ${cfg.AGENT_WALLET}, ` +
      `then confirm: POST ${READS}/api/repay {"request_id":"${info.request_id}","tx_hash":"<tx>"}`
    );
  }
  console.log(`Paid on ${network} — tx ${transactionHash}`);

  // 3) Confirm with the bank
  const confRes = await fetch(`${READS}/api/repay`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ request_id: info.request_id, tx_hash: transactionHash }),
  });
  const confText = await confRes.text();
  console.log(`Confirm HTTP ${confRes.status}`);
  console.log(confText);
  let conf = null;
  try { conf = JSON.parse(confText); } catch (_) { /* not JSON */ }
  if (!confRes.ok || !conf || conf.error) {
    // The USDC already left the wallet. Do NOT pay again: re-confirm with the
    // same tx hash (the bank also credits the transfer on its own sweep).
    throw new Error(
      `The bank did NOT confirm the repayment (tx ${transactionHash} was sent). ` +
      `Re-confirm with: POST ${READS}/api/repay {"request_id":"${info.request_id}","tx_hash":"${transactionHash}"}`
    );
  }
})().catch((e) => {
  console.error("ERROR:", e.message);
  process.exit(1);
});
