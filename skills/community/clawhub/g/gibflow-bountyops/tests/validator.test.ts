import assert from "node:assert/strict";
import { makePlan } from "../src/planner.js";
import { validatePlan } from "../src/validator.js";
import type { GitHubIssue } from "../src/types.js";

const issue: GitHubIssue = {
  number: 12,
  title: "Add request validation",
  body: "Validate issue input before creating a bounty plan.",
  html_url: "https://github.com/acme/project/issues/12",
  labels: [{ name: "bug" }],
  repository: { full_name: "acme/project" }
};

const validPlan = makePlan(issue, "25");
assert.equal(validatePlan(validPlan).valid, true);

const invalidAmount = { ...validPlan, amount: "0" };
assert.equal(validatePlan(invalidAmount).valid, false);
assert.ok(validatePlan(invalidAmount).errors.some((error) => error.includes("amount")));

const invalidSource = { ...validPlan, sourceIssue: "not-a-url" };
assert.equal(validatePlan(invalidSource).valid, false);

const lookalikeHost = {
  ...validPlan,
  sourceIssue: "https://github.com.attacker.example/acme/project/issues/12"
};
assert.equal(validatePlan(lookalikeHost).valid, false);

const mismatchedRepository = {
  ...validPlan,
  sourceIssue: "https://github.com/attacker/project/issues/12"
};
assert.equal(validatePlan(mismatchedRepository).valid, false);

const mismatchedIssueNumber = {
  ...validPlan,
  sourceIssue: "https://github.com/acme/project/issues/13"
};
assert.equal(validatePlan(mismatchedIssueNumber).valid, false);

const queryStringSource = {
  ...validPlan,
  sourceIssue: "https://github.com/acme/project/issues/12?redirect=example.com"
};
assert.equal(validatePlan(queryStringSource).valid, false);

const credentialedSource = {
  ...validPlan,
  sourceIssue: "https://attacker@github.com/acme/project/issues/12"
};
assert.equal(validatePlan(credentialedSource).valid, false);

const emptyTitle = { ...validPlan, title: "" };
assert.equal(validatePlan(emptyTitle).valid, false);

const highAmount = { ...validPlan, amount: "1001" };
const highAmountResult = validatePlan(highAmount);
assert.equal(highAmountResult.valid, true);
assert.ok(highAmountResult.warnings.length > 0);

console.log("validator tests passed");
