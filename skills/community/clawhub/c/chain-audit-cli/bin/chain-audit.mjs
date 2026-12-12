#!/usr/bin/env node
import { writeFileSync } from "node:fs";
import {
  auditBtcAddress,
  auditEvmAddress,
  auditSolanaAddress,
  auditSuiAddress,
  auditEvmTx,
  detectAddressKind,
  renderAddressAuditMarkdown,
} from "../src/audit.mjs";

function printHelp() {
  console.log(`chain-audit-cli (Zero-Signing Read-Only On-Chain Audit & Evidence CLI)

用法：
  chain-audit address <公开地址> [--chains ethereum,base,arbitrum,zksync] [--json] [--out <file>]
  chain-audit tx <txHash> --chain <chainId> [--json] [--out <file>]

铁律：
  - 零私钥、零签名依赖、零广播能力；检测到疑似助记词或裸私钥立即拒绝执行
  - RPC 失败或限流一律输出 status="unknown" 与 null（绝不静默填 0）
  - 每条记录附带区块高度、数据源与原始响应 SHA-256 校验值`);
}

async function main() {
  const args = process.argv.slice(2);
  const cmd = args[0];
  if (!cmd || cmd === "-h" || cmd === "--help") {
    printHelp();
    return;
  }
  const asJson = args.includes("--json");
  const getOpt = (flag) => {
    const i = args.indexOf(flag);
    return i >= 0 ? args[i + 1] : undefined;
  };
  const outPath = getOpt("--out");

  if (cmd === "address") {
    const address = args[1];
    const kind = detectAddressKind(address);
    const chainsOpt = getOpt("--chains");
    const chainIds = chainsOpt ? chainsOpt.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean) : null;

    let chains = [];
    if (kind === "evm") chains = await auditEvmAddress(address, chainIds);
    else if (kind === "solana") chains = await auditSolanaAddress(address);
    else if (kind === "sui") chains = await auditSuiAddress(address);
    else if (kind === "btc") chains = await auditBtcAddress(address);

    const report = {
      tool: "chain-audit-cli",
      mode: "read-only-zero-signing",
      generatedAt: new Date().toISOString(),
      address,
      kind,
      summary: {
        totalChains: chains.length,
        okChains: chains.filter((c) => c.status === "ok").length,
        unknownChains: chains.filter((c) => c.status !== "ok").length,
      },
      chains,
    };
    const output = asJson ? JSON.stringify(report, null, 2) + "\n" : renderAddressAuditMarkdown(report);
    if (outPath) writeFileSync(outPath, output, "utf8");
    process.stdout.write(output);
    return;
  }

  if (cmd === "tx") {
    const txHash = args[1];
    const chainId = getOpt("--chain")?.toLowerCase();
    if (!txHash || !/^0x[0-9a-fA-F]{64}$/.test(txHash)) throw new Error("请提供合法的 0x 交易哈希");
    if (!chainId) throw new Error("请通过 --chain 指定链 ID（如 base / ethereum / zksync / arbitrum）");
    const evidence = await auditEvmTx(txHash, chainId);
    const output = JSON.stringify({ tool: "chain-audit-cli", generatedAt: new Date().toISOString(), evidence }, null, 2) + "\n";
    if (outPath) writeFileSync(outPath, output, "utf8");
    process.stdout.write(output);
    return;
  }

  throw new Error(`未知子命令：${cmd}`);
}

main().catch((err) => {
  console.error(`错误：${err.message}`);
  process.exit(1);
});
