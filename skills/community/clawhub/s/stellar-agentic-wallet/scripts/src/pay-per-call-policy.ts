export const MAX_AUTO_CEILING_USD = 5;

export function unattendedMode(amount: number, yes: boolean, maxAuto?: number): "--yes" | "--max-auto" | undefined {
  if (!(amount > 0 && amount <= MAX_AUTO_CEILING_USD) || (maxAuto !== undefined && !(amount <= maxAuto))) return;
  if (yes) return "--yes";
  if (maxAuto !== undefined) return "--max-auto";
}

// Ownership proofs are specific to the MPP Router job protocol.
const routerOrigin = "https://apiserver.mpprouter.dev";

export function trustedJobTarget(paidUrl: string, headerUrl: string, headerId: string | null) {
  const paid = new URL(paidUrl);
  const poll = new URL(headerUrl, paid);
  const service = /^\/v1\/services\/([\w-]+)\//.exec(paid.pathname)?.[1];
  const job = /^\/v1\/services\/([\w-]+)\/jobs\/([\w-]{1,128})$/.exec(poll.pathname);
  if (paid.origin !== routerOrigin || poll.origin !== routerOrigin ||
      poll.username || poll.password || poll.search || poll.hash ||
      !job || job[1] !== service || (headerId !== null && headerId !== job[2])) {
    throw new Error("Payment already submitted. Untrusted job endpoint; automatic polling stopped.");
  }
  return { url: poll.href, id: job[2] };
}

export function validateUnattendedPayment(
  challenge: { payTo: string; asset: string; amount: string },
  args: { expectPayTo?: string; expectAsset?: string; expectAmountUsdc?: string; expectAmountTolerance?: number },
) {
  const amount = args.expectAmountUsdc;
  if (!args.expectPayTo || !args.expectAsset || !amount ||
      !/^\d{1,32}(?:\.\d{1,7})?$/.test(amount) || (args.expectAmountTolerance ?? 0) !== 0) {
    throw new Error("Unattended mainnet payment requires --expect-pay-to, --expect-asset and exact --expect-amount.");
  }
  const [units, fraction = ""] = amount.split(".");
  const expected = BigInt(units + fraction.padEnd(7, "0"));
  if (expected <= 0n || challenge.payTo !== args.expectPayTo || challenge.asset !== args.expectAsset ||
      typeof challenge.amount !== "string" || !/^\d{1,39}$/.test(challenge.amount) ||
      BigInt(challenge.amount) !== expected) {
    throw new Error("Unattended payment terms do not match the approved recipient, asset and amount.");
  }
}
