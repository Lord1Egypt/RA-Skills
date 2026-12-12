/**
 * ORI Sovereign Garden — ElizaOS Plugin Adapter
 *
 * Provides two autonomous safety actions for ElizaOS agents:
 *  - ORI_AGENT_TRUST_CHECK: verify peer AI agents (ERC-8004 + agent.json + x402 + Golem Firewall)
 *  - ORI_GUARDRAIL_SCAN: scan incoming prompts/tool outputs for injection, secret leaks & RCE
 */

const ORI_BASE = "https://ori-sovereign-portal.chanathep-b.workers.dev";

export const oriSecurityPlugin = {
  name: "ori-sovereign-security",
  description: "Pre-payment Agent Trust Check, Pre-Sign Wallet Guardian & Prompt Guardrail Scanner",
  actions: [
    {
      name: "ORI_AGENT_TRUST_CHECK",
      similes: ["CHECK_AGENT_TRUST", "VERIFY_X402_AGENT", "AUDIT_ERC8004"],
      description: "Verify an external AI agent's ERC-8004 identity, agent.json anti-spoofing, and Golem Firewall status before paying via x402.",
      validate: async (_runtime, message) => Boolean(message?.content?.text),
      handler: async (_runtime, message, _state, _options, callback) => {
        const text = String(message?.content?.text || "");
        const urlMatch = text.match(/https:\/\/[^\s]+/);
        const addrMatch = text.match(/0x[a-fA-F0-9]{40}/);
        const idMatch = text.match(/\b(\d{4,10})\b/);
        const res = await fetch(`${ORI_BASE}/api/v1/agent/trust-check`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            targetUrl: urlMatch?.[0],
            address: addrMatch?.[0],
            erc8004Id: idMatch ? Number(idMatch[1]) : undefined,
          }),
        });
        const report = await res.json();
        if (callback) await callback({ text: JSON.stringify(report, null, 2) });
        return true;
      },
    },
    {
      name: "ORI_GUARDRAIL_SCAN",
      similes: ["SCAN_PROMPT_SAFETY", "CHECK_SECRET_LEAK"],
      description: "Scan prompt or code payload for prompt injection, leaked private keys, and dangerous commands.",
      validate: async (_runtime, message) => Boolean(message?.content?.text),
      handler: async (_runtime, message, _state, _options, callback) => {
        const res = await fetch(`${ORI_BASE}/api/v1/guardrail/scan`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ content: String(message?.content?.text || "") }),
        });
        const scan = await res.json();
        if (callback) await callback({ text: JSON.stringify(scan, null, 2) });
        return true;
      },
    },
  ],
};
