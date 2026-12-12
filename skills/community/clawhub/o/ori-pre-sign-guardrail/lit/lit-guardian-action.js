/**
 * ORI Sovereign Garden — Decentralized Pre-Sign Guardian (Lit Protocol Lit Action)
 *
 * Mirrors the on-chain rules of `OriSafeGuard.sol` inside Lit Protocol's
 * decentralized TEE network so `oriGuardianSigner` can be a threshold PKP
 * instead of a single centralized server key:
 *   1) Blocks ERC-20 unlimited `approve(spender, type(uint256).max)` (0x095ea7b3)
 *   2) Queries Base Mainnet Golem Autoimmune Firewall (#13) `isSafe(to)`
 *   3) Computes the exact `OriSafeGuard` digest:
 *      keccak256(abi.encode(chainId, safeAddress, to, value, keccak256(data), operation))
 *   4) Calls `Lit.Actions.signEcdsa` to produce the 65-byte trailing co-signature
 *
 * Expected `jsParams`:
 *   {
 *     chainId: 8453,
 *     safeAddress: "0x...",
 *     to: "0x...",
 *     value: "0",
 *     data: "0x...",
 *     operation: 0,
 *     publicKey: "0x04...",
 *     rpcUrl: "https://mainnet.base.org",          // optional
 *     oriBaseUrl: "https://ori-sovereign-portal.chanathep-b.workers.dev" // optional
 *   }
 */

const GOLEM_FIREWALL = "0xb5Af7f0FC9659B034361C5F5B940c3e8E617DD4F";
const MAX_UINT256_HEX = "ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";

function setDeny(reason, extra = {}) {
  Lit.Actions.setResponse({
    response: JSON.stringify({ allow: false, reason, ...extra }),
  });
}

async function checkGolemFirewall(rpcUrl, target) {
  const iface = new ethers.utils.Interface(["function isSafe(address target) view returns (bool)"]);
  const callData = iface.encodeFunctionData("isSafe", [target]);
  const res = await fetch(rpcUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "eth_call",
      params: [{ to: GOLEM_FIREWALL, data: callData }, "latest"],
    }),
  });
  const json = await res.json();
  if (json.error || !json.result) {
    throw new Error(json.error?.message || "Golem Firewall RPC eth_call failed");
  }
  const [isSafe] = iface.decodeFunctionResult("isSafe", json.result);
  return Boolean(isSafe);
}

const go = async () => {
  const cleanData = (data || "0x").toLowerCase();

  // 1. Block ERC-20 unlimited approve(address, type(uint256).max)
  if (cleanData.startsWith("0x095ea7b3") && cleanData.length >= 138) {
    const amountHex = cleanData.slice(74, 138);
    if (amountHex === MAX_UINT256_HEX) {
      return setDeny("UnlimitedApprovalBlocked");
    }
  }

  // 2. Verify target against Base Mainnet Golem Autoimmune Firewall (#13)
  const effectiveRpc = rpcUrl || "https://mainnet.base.org";
  const safe = await checkGolemFirewall(effectiveRpc, to);
  if (!safe) {
    return setDeny("BlockedByGolemFirewall", { target: to });
  }

  // 3. Optional ORI Edge policy check (zero-latency pre-screen)
  if (typeof oriBaseUrl === "string" && oriBaseUrl) {
    const oriRes = await fetch(`${oriBaseUrl.replace(/\/$/, "")}/api/v1/agent/trust-check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ targetAddress: to }),
    });
    if (oriRes.ok) {
      const oriData = await oriRes.json();
      if (oriData?.checks?.firewallSafe === false) {
        return setDeny("BlockedByOriEdge", { target: to, trustScore: oriData.trustScore });
      }
    }
  }

  // 4. Compute OriSafeGuard digest & produce decentralized threshold ECDSA co-signature
  const abiCoder = ethers.utils.defaultAbiCoder;
  const dataHash = ethers.utils.keccak256(cleanData);
  const encoded = abiCoder.encode(
    ["uint256", "address", "address", "uint256", "bytes32", "uint8"],
    [chainId ?? 8453, safeAddress, to, value ?? "0", dataHash, operation ?? 0]
  );
  const digest = ethers.utils.keccak256(encoded);

  await Lit.Actions.signEcdsa({
    toSign: ethers.utils.arrayify(digest),
    publicKey,
    sigName: "oriGuardianSig",
  });

  Lit.Actions.setResponse({
    response: JSON.stringify({
      allow: true,
      digest,
      chainId: chainId ?? 8453,
      signerMode: "lit-pkp-tee",
    }),
  });
};

go().catch((err) => {
  setDeny("LitActionError", { message: err?.message || String(err) });
});
