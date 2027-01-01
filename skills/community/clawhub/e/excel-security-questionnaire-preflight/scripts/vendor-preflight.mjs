#!/usr/bin/env node
// MIT. Generated thin entry; inspection logic is the canonical CLI below.
import { main } from "./vendor-preflight/bin/vendor-preflight.mjs";
import { safeText } from "./vendor-preflight/src/checker.mjs";

try {
  if (Number(process.versions.node.split(".")[0]) < 22) {
    throw Error("This skill requires Node.js 22 or newer.");
  }
  const args = process.argv.slice(2);
  if (args.some((arg) => arg === "--interactive" || arg.startsWith("--interactive=") ||
    arg === "--output" || arg.startsWith("--output="))) {
    throw Error("The skill entry is read-only: interactive mode and report-file output are disabled.");
  }
  if (!args.length || args.includes("--help") || args.includes("-h")) {
    console.log("Self-contained VendorPreflight skill | Node.js 22+ | read-only\n" +
      "Usage: node SKILL/scripts/vendor-preflight.mjs FILE.xlsx --json\n" +
      "       node SKILL/scripts/vendor-preflight.mjs compare-msa AGREEMENT.txt QUESTIONS.txt --json\n" +
      "Optional XLSX flags: --old-name TEXT, --sheet NAME --question-col B --answer-col C, --first-row N --last-row N\n" +
      "No global CLI, package installation, model call, upload, interactive mode, or report-file output.");
    process.exitCode = args.length ? 0 : 1;
  } else {
    process.exitCode = await main(args);
  }
} catch (error) {
  console.error("Inspection not completed: " + safeText(error.message));
  process.exitCode = 1;
}
