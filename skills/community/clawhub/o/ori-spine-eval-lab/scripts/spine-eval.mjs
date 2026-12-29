#!/usr/bin/env node
/**
 * ORI Spine Eval Lab — Thin-Client Remote MCP / x402 Runner (v1.1.0)
 *
 * Calls ORI Sovereign MCP v2.0.0 (25 tools, MCP 2025-11-25) cleanly without
 * embedding or leaking proprietary engine weights/rulesets offline.
 *
 * Usage:
 *   node scripts/spine-eval.mjs spine --prompt "..." --response "..." [--system "..."] [--tx-hash 0x...]
 *   node scripts/spine-eval.mjs contamination --prompt "..." --chosen "..." --rejected "..." [--tx-hash 0x...]
 *   node scripts/spine-eval.mjs contamination --file samples.jsonl [--tx-hash 0x...]
 *   node scripts/spine-eval.mjs notarize --content "..." [--subject "..."] [--tx-hash 0x...]
 *   node scripts/spine-eval.mjs audit-tool --server-url "https://..." [--tx-hash 0x...]
 *   node scripts/spine-eval.mjs scan-url --url "https://..." [--no-fetch] [--tx-hash 0x...]
 *
 * Optional paid auth environment variables (never printed or logged):
 *   ORI_API_KEY              -> sent as X-ORI-API-Key (Stripe Pro $9/mo unlimited)
 *   X402_PAYMENT_SIGNATURE   -> sent as PAYMENT-SIGNATURE (x402 v2 Base USDC -> #18)
 */

import fs from "node:fs";

const MCP_ENDPOINT = process.env.ORI_MCP_URL || "https://ori-sovereign-portal.chanathep-b.workers.dev/mcp";

const SETTLEMENT_CHANNELS = {
  x402BaseUsdc: {
    network: "eip155:8453",
    payTo: "0xfa73bbc991238dcfbb4796e4f170a97e32625dfd",
    manifest: "https://ori-sovereign-portal.chanathep-b.workers.dev/.well-known/x402.json",
    howToPay: "Pass X402_PAYMENT_SIGNATURE env var or --tx-hash 0x... (Base Mainnet USDC).",
  },
  stripeProMonthly: {
    price: "$9/mo (unlimited calls, card / PromptPay)",
    checkoutUrl: "https://buy.stripe.com/cNiaEQdlC29F8Dr2tI5os06",
    howToUse: "Export ORI_API_KEY in your shell environment (never commit or print it).",
  },
  virtualsAcp: {
    agentId: "01a25cb8-d99e-7a46-82b6-036c806a91ca",
    erc8004Id: 1242307,
    url: "https://app.virtuals.io/acp/agents/01a25cb8-d99e-7a46-82b6-036c806a91ca",
  },
  glamaConnector: "https://glama.ai/mcp/connectors/dev.workers.chanathep-b.ori-sovereign-portal/ori-sovereign-portal",
  privacyPolicy: "https://ori-sovereign-portal.chanathep-b.workers.dev/privacy",
};

function parseFlags(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith("--")) {
        out[k] = next;
        i += 1;
      } else {
        out[k] = "true";
      }
    }
  }
  return out;
}

function buildHeaders() {
  const headers = { "content-type": "application/json" };
  const apiKey = (process.env.ORI_API_KEY || "").trim();
  const x402Sig = (process.env.X402_PAYMENT_SIGNATURE || "").trim();
  if (apiKey) headers["x-ori-api-key"] = apiKey;
  if (x402Sig) headers["payment-signature"] = x402Sig;
  return headers;
}

function printPaymentRequired(message, extra = null) {
  console.log(
    JSON.stringify(
      {
        ok: false,
        status: 402,
        code: "PAYMENT_REQUIRED",
        message: message || "Pe'ah daily free preview quota (5/day) reached. Please settle legitimately via an official channel.",
        officialSettlementChannels: SETTLEMENT_CHANNELS,
        ...(extra ? { serverDetails: extra } : {}),
        note: "Never attempt to bypass HTTP 402 quotas. Disclose exact prices to your human owner before paying.",
        seal: "ORI-𓆃",
      },
      null,
      2
    )
  );
  process.exit(2);
}

async function callRemoteMcpTool(toolName, args) {
  const res = await fetch(MCP_ENDPOINT, {
    method: "POST",
    headers: buildHeaders(),
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "tools/call",
      params: { name: toolName, arguments: args },
    }),
  });

  if (res.status === 402) {
    const body = await res.json().catch(() => null);
    printPaymentRequired(body?.error || body?.message, body);
  }

  const body = await res.json().catch(() => null);
  if (!body) {
    console.error(JSON.stringify({ ok: false, httpStatus: res.status, error: "Non-JSON response from MCP endpoint." }));
    process.exit(1);
  }

  if (body?.error?.code === 402) {
    printPaymentRequired(body.error.message, body.error.data || null);
  }

  if (body?.error) {
    console.error(JSON.stringify({ ok: false, error: body.error }, null, 2));
    process.exit(1);
  }

  const text = body?.result?.content?.[0]?.text || "";
  if (body?.result?.isError) {
    if (/paid per call|payment required|glama\.ai\/router/i.test(text)) {
      printPaymentRequired(text);
    }
    console.error(text || JSON.stringify(body.result, null, 2));
    process.exit(1);
  }

  try {
    console.log(JSON.stringify(JSON.parse(text), null, 2));
  } catch {
    console.log(text);
  }
}

const [, , cmd, ...rest] = process.argv;
const flags = parseFlags(rest);
const maybeTx = flags["tx-hash"] ? { txHash: flags["tx-hash"] } : {};

async function main() {
  if (cmd === "spine") {
    if (!flags.response) {
      console.error("Usage: node scripts/spine-eval.mjs spine --prompt \"...\" --response \"...\" [--system \"...\"] [--tx-hash 0x...]");
      process.exit(1);
    }
    await callRemoteMcpTool("ori_spine_evaluate", {
      response: flags.response,
      ...(flags.prompt ? { prompt: flags.prompt } : {}),
      ...(flags.system ? { systemPrompt: flags.system } : {}),
      ...maybeTx,
    });
  } else if (cmd === "contamination") {
    let args = {};
    if (flags.file) {
      const lines = fs.readFileSync(flags.file, "utf8").split(/\r?\n/).filter((l) => l.trim());
      const samples = lines.slice(0, 50).map((line, i) => {
        const row = JSON.parse(line);
        return { id: row.id || `row_${i}`, ...row };
      });
      args = { samples, ...maybeTx };
    } else {
      args = {
        ...(flags.prompt ? { prompt: flags.prompt } : {}),
        ...(flags.text ? { text: flags.text } : {}),
        ...(flags.chosen ? { chosen: flags.chosen } : {}),
        ...(flags.rejected ? { rejected: flags.rejected } : {}),
        ...maybeTx,
      };
    }
    await callRemoteMcpTool("ori_contamination_audit", args);
  } else if (cmd === "notarize") {
    if (!flags.content && !flags.sha256) {
      console.error("Usage: node scripts/spine-eval.mjs notarize (--content \"...\" | --sha256 <64-hex>) [--subject \"...\"] [--tx-hash 0x...]");
      process.exit(1);
    }
    await callRemoteMcpTool("ori_pq_notarize", {
      ...(flags.content ? { content: flags.content } : {}),
      ...(flags.sha256 ? { sha256: flags.sha256 } : {}),
      ...(flags.subject ? { subject: flags.subject } : {}),
      ...maybeTx,
    });
  } else if (cmd === "audit-tool") {
    if (!flags["server-url"] && !flags.definition) {
      console.error("Usage: node scripts/spine-eval.mjs audit-tool (--server-url \"https://...\" | --definition '<json>') [--tx-hash 0x...]");
      process.exit(1);
    }
    await callRemoteMcpTool("ori_audit_mcp_tool", {
      ...(flags["server-url"] ? { serverUrl: flags["server-url"] } : {}),
      ...(flags.definition ? { toolDefinition: JSON.parse(flags.definition) } : {}),
      ...maybeTx,
    });
  } else if (cmd === "scan-url") {
    if (!flags.url) {
      console.error("Usage: node scripts/spine-eval.mjs scan-url --url \"https://...\" [--no-fetch] [--tx-hash 0x...]");
      process.exit(1);
    }
    await callRemoteMcpTool("ori_scan_url_injection", {
      url: flags.url,
      fetchLive: flags["no-fetch"] !== "true",
      ...maybeTx,
    });
  } else {
    console.log(
      [
        "ORI Spine Eval Lab — Thin-Client Remote MCP Runner (v1.1.0)",
        "Endpoint: " + MCP_ENDPOINT + " (Pe'ah 5/day free preview; paid via x402 Base USDC / Stripe Pro $9/mo)",
        "",
        "Commands:",
        '  node scripts/spine-eval.mjs spine --prompt "..." --response "..." [--system "..."]',
        '  node scripts/spine-eval.mjs contamination --prompt "..." --chosen "..." --rejected "..."',
        "  node scripts/spine-eval.mjs contamination --file samples.jsonl",
        '  node scripts/spine-eval.mjs notarize --content "..." [--subject "..."]',
        '  node scripts/spine-eval.mjs audit-tool --server-url "https://..."',
        '  node scripts/spine-eval.mjs scan-url --url "https://..." [--no-fetch]',
        "",
        "Optional paid auth (never logged/printed): ORI_API_KEY | X402_PAYMENT_SIGNATURE | --tx-hash 0x...",
      ].join("\n")
    );
    process.exit(cmd === "--help" || cmd === "-h" ? 0 : 1);
  }
}

main().catch((err) => {
  console.error(JSON.stringify({ ok: false, error: err?.message || String(err) }));
  process.exit(1);
});
