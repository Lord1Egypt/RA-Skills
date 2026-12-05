import { getTokenAddress, getChainName, isPayoutSupported, parseChain, } from "./chains.js";
import { createHash, randomUUID } from "crypto";
const API_BASE = "https://intentapiv4.rozo.ai/functions/v1/payment-api";
const MIN_AMOUNT = 0.01;
const MAX_AMOUNT = 10_000;
export async function createPayment(params) {
    const { appId = "rozoAgent", type = "exactOut", sourceChain, sourceToken, destChain, destAddress, destToken, destAmount, destMemo, orderId, sourceAmount, confirmedQuote, dryrun, } = params;
    // Validate amount limits
    const amount = parseFloat(destAmount);
    if (isNaN(amount) || amount < MIN_AMOUNT || amount > MAX_AMOUNT) {
        return {
            success: false,
            error: `Amount must be between $${MIN_AMOUNT} and $${MAX_AMOUNT.toLocaleString()}. Got: ${destAmount}`,
        };
    }
    if (!isPayoutSupported(destChain, destToken)) {
        return {
            success: false,
            error: `Payout not supported: ${destToken} on ${getChainName(destChain)}`,
        };
    }
    const sourceTokenInfo = getTokenAddress(sourceChain, sourceToken, "payin");
    if (!sourceTokenInfo) {
        return {
            success: false,
            error: `Pay-in not supported: ${sourceToken} on ${getChainName(sourceChain)}`,
        };
    }
    const destTokenInfo = getTokenAddress(destChain, destToken, "payout");
    if (!destTokenInfo) {
        return {
            success: false,
            error: `Payout not supported: ${destToken} on ${getChainName(destChain)}`,
        };
    }
    if ((sourceToken === "EURC") !== (destToken === "EURC")) {
        return { success: false, error: "EURC routes settle in EURC only." };
    }
    if (sourceToken === "USDT0" && (destToken !== "USDC" || ![1500, 8453, 900].includes(destChain))) {
        return { success: false, error: "Stellar USDT0 settles in USDC on Stellar, Base or Solana." };
    }
    if (destToken === "USDT0" && (sourceChain === 999 || !["USDC", "USDT"].includes(sourceToken))) {
        return { success: false, error: "This source is not available for Stellar USDT0 settlement." };
    }
    const requestOrderId = orderId ?? randomUUID();
    const payload = {
        appId,
        type,
        orderId: requestOrderId,
        display: {
            title: "Payment",
            currency: destToken === "EURC" ? "EUR" : "USD",
        },
        source: {
            chainId: sourceChain,
            tokenSymbol: sourceToken,
            tokenAddress: sourceTokenInfo.address,
            ...(type === "exactIn" && { amount: sourceAmount ?? destAmount }),
        },
        destination: {
            chainId: destChain,
            receiverAddress: destAddress,
            tokenSymbol: destToken,
            tokenAddress: destTokenInfo.address,
            ...(type === "exactOut" && { amount: destAmount }),
            ...(destMemo && { receiverMemo: destMemo }),
        },
    };
    const requestBody = JSON.stringify(payload);
    const digest = createHash("sha256").update(requestBody).digest("hex");
    const creating = confirmedQuote !== undefined;
    if (creating && (dryrun === true || confirmedQuote !== digest)) {
        return { success: false, error: "Quote details changed or quote-only requested. Obtain a new quote." };
    }
    let response;
    try {
        const url = creating ? API_BASE : `${API_BASE}?dryrun=true`;
        response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: requestBody,
        });
    }
    catch (err) {
        return { success: false, error: `Network error: ${err.message}` };
    }
    let body;
    try {
        body = await response.json();
    }
    catch {
        return { success: false, statusCode: response.status, error: "Invalid JSON response from Rozo API" };
    }
    if (!response.ok) {
        return { success: false, statusCode: response.status, error: body };
    }
    return creating ? { success: true, payment: body } : { success: true, payment: body, confirmation: { orderId: requestOrderId, digest } };
}
// CLI entry point
if (import.meta.url === `file://${process.argv[1]}`) {
    const args = process.argv.slice(2);
    // Any spelling of a dry-run flag (--dryrun=true, --dry-run, --DRYRUN false)
    // means quote only, so it can never be combined with a confirmed create.
    const quoteOnly = args.some((arg) => /^--?dry-?run(=|$)/i.test(arg));
    // A repeated flag is ambiguous: only its first value would be used, so a
    // caller could be shown one value and send another. Refuse before any request.
    const flagNames = args.filter((arg) => arg.startsWith("--")).map((arg) => arg.split("=")[0]);
    const repeated = flagNames.find((name, i) => flagNames.indexOf(name) !== i);
    if (repeated) {
        console.error(`${repeated} was given more than once. Pass each flag once.`);
        process.exit(1);
    }
    const get = (flag) => {
        const idx = args.indexOf(flag);
        return idx !== -1 ? args[idx + 1] : undefined;
    };
    const sourceChain = get("--source-chain");
    const sourceToken = get("--source-token");
    const destChain = get("--dest-chain");
    const destAddress = get("--dest-address");
    const destToken = get("--dest-token");
    const destAmount = get("--dest-amount");
    if (!sourceChain || !sourceToken || !destChain || !destAddress || !destToken || !destAmount) {
        console.error("Usage: --source-chain <id|name> --source-token <USDC|USDT|EURC|USDT0> --dest-chain <id|name> --dest-address <addr> --dest-token <USDC|EURC|USDT0> --dest-amount <amount>\n" +
            "Chain names: ethereum, arbitrum, base, bsc, polygon, solana, stellar, hyperevm");
        process.exit(1);
    }
    const sourceChainId = parseChain(sourceChain);
    const destChainId = parseChain(destChain);
    if (sourceChainId === null) {
        console.error(`Unknown --source-chain: ${sourceChain}. Use a numeric ID (1, 8453, 1500, ...) or a name (ethereum, base, stellar, ...)`);
        process.exit(1);
    }
    if (destChainId === null) {
        console.error(`Unknown --dest-chain: ${destChain}. Use a numeric ID (1, 8453, 1500, ...) or a name (ethereum, base, stellar, ...)`);
        process.exit(1);
    }
    const result = await createPayment({
        appId: get("--app-id") ?? "rozoAgent",
        type: get("--type") ?? "exactOut",
        sourceChain: sourceChainId,
        sourceToken: sourceToken.toUpperCase(),
        destChain: destChainId,
        destAddress,
        destToken: destToken.toUpperCase(),
        destAmount,
        destMemo: get("--dest-memo"),
        orderId: get("--order-id"),
        sourceAmount: get("--source-amount"),
        dryrun: quoteOnly,
        confirmedQuote: get("--confirm-quote"),
    });
    console.log(JSON.stringify(result, null, 2));
    if (!result.success)
        process.exit(1);
}
