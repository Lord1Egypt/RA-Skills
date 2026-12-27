import { getIssue } from "./github.js";
import { dryRunCreateBounty } from "./gibwork.js";
import { makePlan } from "./planner.js";
import { fetchPageEvidence } from "./livewebdata.js";
import { validatePlan } from "./validator.js";

function getFlag(name: string, fallback?: string): string | undefined {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] ?? fallback : fallback;
}

function usage(): never {
  console.log([
    "GibFlow BountyOps",
    "",
    "Usage:",
    "  npm run gibflow -- --repo owner/repository --issue 123 [--amount 25] [--evidence-url https://project.example/docs] [--evidence-idempotency-key KEY]",
    "",
    "Optional Live Web Data evidence is fetched only when --evidence-url is supplied. Set LIVEWEBDATA_API_KEY in the environment.",
    "Default behavior remains dry-run. No wallet, signature, or transaction is used."
  ].join("\n"));
  process.exit(0);
}

async function main() {
  if (process.argv.includes("--help")) usage();

  const repo = getFlag("--repo");
  const issueRaw = getFlag("--issue");
  const amount = getFlag("--amount", "25")!;
  const evidenceUrl = getFlag("--evidence-url");
  const evidenceIdempotencyKey = getFlag("--evidence-idempotency-key");

  if (!repo || !issueRaw) {
    console.error("Missing --repo or --issue. Use --help for usage.");
    process.exit(2);
  }
  if (evidenceIdempotencyKey && !evidenceUrl) {
    console.error("--evidence-idempotency-key requires --evidence-url.");
    process.exit(2);
  }

  const issueNumber = Number(issueRaw);
  const issue = await getIssue(repo, issueNumber);
  const plan = makePlan(issue, amount);
  let evidenceSummary: {
    title: string;
    url: string;
    fetchedAt: string | null;
    source: string | null;
    credits: number | null;
    textTruncated: boolean;
  } | null = null;

  if (evidenceUrl) {
    const evidence = await fetchPageEvidence(evidenceUrl, { idempotencyKey: evidenceIdempotencyKey });
    const excerpt = evidence.content.slice(0, 5000);
    plan.content = [
      plan.content,
      "",
      "Supplemental source evidence (Live Web Data; verify against the original page):",
      "Title: " + evidence.title,
      "Source: " + evidence.url,
      "Fetched at: " + (evidence.fetchedAt || "unknown"),
      "Credits used: " + (evidence.credits ?? "unknown"),
      "",
      excerpt,
      evidence.content.length > excerpt.length ? "[Evidence excerpt truncated by GibFlow.]" : ""
    ].filter(Boolean).join("\n");
    evidenceSummary = {
      title: evidence.title,
      url: evidence.url,
      fetchedAt: evidence.fetchedAt,
      source: evidence.source,
      credits: evidence.credits,
      textTruncated: evidence.textTruncated || evidence.content.length > excerpt.length
    };
  }

  const validation = validatePlan(plan);

  console.log(JSON.stringify({
    workflow: "github-issue -> optional Live Web Data evidence -> bounty-plan -> validation -> gibwork-sdk-dry-run",
    validation,
    evidence: evidenceSummary,
    plan,
    gibwork: validation.valid ? dryRunCreateBounty(plan) : null
  }, null, 2));

  if (!validation.valid) process.exit(1);
}

main().catch((error: unknown) => {
  console.error(error instanceof Error ? error.message : String(error));
  process.exit(1);
});