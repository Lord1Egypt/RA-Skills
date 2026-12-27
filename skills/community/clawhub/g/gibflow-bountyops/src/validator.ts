import type { BountyPlan } from "./types.js";

export type ValidationResult = {
  valid: boolean;
  errors: string[];
  warnings: string[];
};

export function validatePlan(plan: BountyPlan): ValidationResult {
  const errors: string[] = [];
  const warnings: string[] = [];

  if (!plan.title.trim()) errors.push("title is required");
  if (!plan.content.trim()) errors.push("content is required");
  let sourceIssueIsCanonical = false;
  try {
    const sourceUrl = new URL(plan.sourceIssue);
    const match = sourceUrl.pathname.match(/^\/([^/]+)\/([^/]+)\/issues\/([1-9]\d*)$/);
    const repositoryFromUrl = match ? `${match[1]}/${match[2]}` : "";

    sourceIssueIsCanonical =
      sourceUrl.protocol === "https:" &&
      sourceUrl.hostname === "github.com" &&
      sourceUrl.host === "github.com" &&
      sourceUrl.username === "" &&
      sourceUrl.password === "" &&
      sourceUrl.port === "" &&
      sourceUrl.search === "" &&
      sourceUrl.hash === "" &&
      match !== null &&
      repositoryFromUrl.toLowerCase() === plan.sourceRepository.toLowerCase() &&
      Number.isSafeInteger(plan.issueNumber) &&
      plan.issueNumber > 0 &&
      Number(match[3]) === plan.issueNumber;
  } catch {
    sourceIssueIsCanonical = false;
  }

  if (!sourceIssueIsCanonical) {
    errors.push("sourceIssue must be the canonical HTTPS GitHub issue URL matching sourceRepository and issueNumber");
  }
  if (!/^\d+(\.\d+)?$/.test(plan.amount) || Number(plan.amount) <= 0) {
    errors.push("amount must be a positive decimal string");
  }
  if (plan.amount !== "0" && Number(plan.amount) > 1000) {
    warnings.push("amount is above 1000; verify the intended reward before any live action");
  }
  if (plan.tags.length === 0) warnings.push("no tags were generated");

  return { valid: errors.length === 0, errors, warnings };
}
