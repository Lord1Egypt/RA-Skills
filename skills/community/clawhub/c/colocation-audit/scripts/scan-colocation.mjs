#!/usr/bin/env node

import { formatTextReport, parseArgs, scanColocation } from "./scan-colocation-lib.mjs";

async function main() {
  const args = parseArgs(process.argv.slice(2));

  if (args.help) {
    process.stdout.write(
      [
        "Usage: node scan-colocation.mjs [path=.][--config file][--format text|json][--fail-on none|warn|error][--include-tests]",
        "",
        "Examples:",
        "  node scan-colocation.mjs",
        "  node scan-colocation.mjs apps/mobile-bff",
        "  node scan-colocation.mjs apps/mobile-bff --format json",
      ].join("\n"),
    );
    process.stdout.write("\n");
    return;
  }

  const report = await scanColocation({
    configPath: args.configPath,
    cwd: process.cwd(),
    failOn: args.failOn,
    format: args.format,
    includeTests: args.includeTests,
    inputPath: args.inputPath,
  });

  if (args.format === "json") {
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`);
  } else {
    process.stdout.write(`${formatTextReport(report)}\n`);
  }

  const shouldFail =
    (args.failOn === "warn" &&
      (report.summary.warnCount > 0 || report.summary.errorCount > 0)) ||
    (args.failOn === "error" && report.summary.errorCount > 0);

  process.exitCode = shouldFail ? 1 : 0;
}

main().catch((error) => {
  process.stderr.write(`${error instanceof Error ? error.message : String(error)}\n`);
  process.exitCode = 1;
});
