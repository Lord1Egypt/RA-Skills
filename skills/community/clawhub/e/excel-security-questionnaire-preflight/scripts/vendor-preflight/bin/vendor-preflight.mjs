#!/usr/bin/env node
import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createInterface } from "node:readline/promises";
import { checkWorkbook, LIMITS, safeText } from "../src/checker.mjs";
import { compareMsaTexts } from "../src/msa.mjs";
import { readLocalFile } from "../src/local-files.mjs";

function help() {
  console.log(
    "VendorPreflight — offline, read-only XLSX hygiene checker\n\n" +
      "Usage: vendor-preflight FILE.xlsx [--old-name TEXT ...] [--json] [--output REPORT.json]\n" +
      "       vendor-preflight compare-msa AGREEMENT.txt QUESTIONS.txt [--json] [--output REPORT.json]\n" +
      "Optional blank-answer mapping (all three required):\n" +
      "  --sheet NAME --question-col A --answer-col B [--first-row 2] [--last-row 300]\n" +
      "Interactive local use: vendor-preflight --interactive\n\n" +
      "No model, network, uploads, clean-up or workbook writeback. Reports omit cell/metadata values.\n" +
      "Free unlimited runs; resource and supported-format limits still apply.\n" +
      "Supported dropdown options and supplied MSA excerpts are returned; review reports before sharing.\n" +
      "Without a question/answer mapping, blank-answer coverage is NOT assessed.\n" +
      "Exit: 0 no listed warnings; 2 review warnings; 1 could not inspect.\n" +
      "Full evidence/contract review: https://vendorpreflight.com",
  );
}
export async function readLocalWorkbook(filename) {
  const absolute = path.resolve(filename);
  const { bytes } = await readLocalFile(absolute, {
    allowedRoots: [path.dirname(absolute)],
    extensions: [".xlsx"],
    maxBytes: LIMITS.compressed,
  });
  return bytes;
}
function human(report) {
  const lines = [
    "VendorPreflight | offline read-only report",
    "Workbook: " + report.filename,
    "Blank answers: " + report.coverage.blankAnswers,
    "Old-name scan: " + report.coverage.oldNames,
    `Hygiene heuristic: ${report.hygiene.grade} (${report.hygiene.score}/100; not a safety certificate)`,
    "",
  ];
  for (const [key, items] of Object.entries(report.findings)) {
    lines.push(key + ": " + items.length);
    for (const item of items.slice(0, 30)) {
      lines.push(
        "  - " +
          (typeof item === "string"
            ? item
            : item.location ||
              [item.sheet || item.part, item.cell || item.kind || item.reason]
                .filter(Boolean)
                .join(": ")),
      );
    }
    if (items.length > 30)
      lines.push("  Additional locations are available in JSON output.");
  }
  lines.push("", report.note, "https://vendorpreflight.com");
  return lines.join("\n");
}
function unquoteDragged(value) {
  let file = value.trim();
  if (
    (file.startsWith('"') && file.endsWith('"')) ||
    (file.startsWith("'") && file.endsWith("'"))
  )
    file = file.slice(1, -1);
  return file.replace(/\\([ ()'"\[\]{}&;!])/g, "$1");
}
async function interactive(options) {
  const readline = createInterface({
    input: process.stdin,
    output: process.stdout,
  });
  try {
    console.log(
      "完全离线，不上传、不调用模型、不修改原表。将 .xlsx 文件拖到此窗口后按回车。",
    );
    options.file = unquoteDragged(await readline.question("文件："));
    const old = await readline.question("需要查找的旧客户名（可留空）：");
    if (old.trim()) options.oldNames = [old.trim()];
    const sheet = await readline.question(
      "若需检查空答案，请输入工作表准确名称；直接回车只查卫生项：",
    );
    if (sheet.trim()) {
      const questionColumn = await readline.question("题目列字母（例如 B）：");
      const answerColumn = await readline.question("答案列字母（例如 C）：");
      const first = await readline.question("首个题目行号（例如 2）：");
      const last = await readline.question("最后题目行号（例如 300）：");
      options.mapping = {
        sheet: sheet.trim(),
        questionColumn: questionColumn.trim(),
        answerColumn: answerColumn.trim(),
        firstRow: Number(first),
        lastRow: Number(last),
      };
    }
    const root = path.resolve(
      path.dirname(fileURLToPath(import.meta.url)),
      "..",
    );
    options.output = path.join(
      root,
      "reports",
      "preflight-" + new Date().toISOString().replace(/[:.]/g, "-") + ".json",
    );
    options.interactive = true;
  } finally {
    readline.close();
  }
}
async function compareMsaCommand(args) {
  const filenames = [];
  let json = false;
  let output = null;
  for (let index = 0; index < args.length; index++) {
    const argument = args[index];
    if (argument === "--help" || argument === "-h") {
      help();
      return 0;
    }
    if (argument === "--json") {
      json = true;
      continue;
    }
    if (argument === "--output") {
      if (!args[index + 1]) throw Error("Missing JSON output path.");
      output = path.resolve(args[++index]);
      continue;
    }
    if (argument.startsWith("-"))
      throw Error("Unknown MSA option " + safeText(argument));
    filenames.push(path.resolve(argument));
  }
  if (filenames.length !== 2)
    throw Error("Select one MSA .txt and one questionnaire .txt.");
  const texts = [];
  for (const filename of filenames) {
    const { bytes } = await readLocalFile(filename, {
      allowedRoots: [path.dirname(filename)],
      extensions: [".txt"],
      maxBytes: 2 * 1024 * 1024,
    });
    texts.push(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
  }
  const report = compareMsaTexts(...texts);
  const serialized = JSON.stringify(report, null, 2) + "\n";
  if (output) {
    if (
      filenames.includes(output) ||
      path.extname(output).toLowerCase() !== ".json"
    ) {
      throw Error(
        "The output must be a new .json report, separate from every input.",
      );
    }
    await fs.writeFile(output, serialized, { flag: "wx", mode: 0o600 });
    console.error("Local JSON report: " + safeText(output));
  }
  console.log(
    json
      ? serialized.trimEnd()
      : [
          "VendorPreflight | supplied-text MSA comparison (not a legal judgment)",
          `Compared questions: ${report.comparedQuestionCount}`,
          `Wording differences: ${report.differenceCount}`,
          `Unchecked / partial questions: ${report.uncheckedCount}`,
          ...report.comparisons.map(
            (row) => `Line ${row.line}: ${row.topic}: ${row.status}`,
          ),
          ...report.limitations,
        ].join("\n"),
  );
  return report.status === "UNCHECKED" ||
    report.differenceCount ||
    report.uncheckedCount
    ? 2
    : 0;
}

export async function main(args) {
  if (args[0] === "compare-msa") return compareMsaCommand(args.slice(1));
  const options = { oldNames: [], mapping: null };
  const mapped = {};
  for (let i = 0; i < args.length; i++) {
    const flag = args[i];
    if (flag === "--help" || flag === "-h") {
      help();
      return 0;
    }
    if (flag === "--json") {
      options.json = true;
      continue;
    }
    if (flag === "--interactive") {
      options.interactive = true;
      continue;
    }
    if (!flag.startsWith("-")) {
      if (options.file)
        throw Error("Only one workbook can be inspected per run.");
      options.file = flag;
      continue;
    }
    const value = args[++i];
    if (value === undefined) throw Error("Missing value for " + safeText(flag));
    if (flag === "--old-name") options.oldNames.push(value);
    else if (flag === "--output") options.output = path.resolve(value);
    else if (flag === "--sheet") mapped.sheet = value;
    else if (flag === "--question-col") mapped.questionColumn = value;
    else if (flag === "--answer-col") mapped.answerColumn = value;
    else if (flag === "--first-row") mapped.firstRow = Number(value);
    else if (flag === "--last-row") mapped.lastRow = Number(value);
    else throw Error("Unknown option " + safeText(flag));
  }
  if (options.interactive) await interactive(options);
  else if (Object.keys(mapped).length) {
    if (!mapped.sheet || !mapped.questionColumn || !mapped.answerColumn)
      throw Error(
        "Blank checks require --sheet, --question-col and --answer-col.",
      );
    options.mapping = mapped;
  }
  if (!options.file) {
    help();
    return 1;
  }
  const file = path.resolve(options.file),
    bytes = await readLocalWorkbook(file);
  const report = checkWorkbook(bytes, {
    mapping: options.mapping,
    oldNames: options.oldNames,
    filename: path.basename(file),
  });
  const json = JSON.stringify(report, null, 2) + "\n";
  if (options.output) {
    const output = path.resolve(options.output);
    if (output === file || path.extname(output).toLowerCase() !== ".json")
      throw Error(
        "The output must be a new .json report, separate from the workbook.",
      );
    if (options.interactive)
      await fs.mkdir(path.dirname(output), { recursive: true, mode: 0o700 });
    await fs.writeFile(output, json, { flag: "wx", mode: 0o600 });
    console.error("Local JSON report: " + safeText(output));
  }
  console.log(options.json ? json.trimEnd() : human(report));
  const f = report.findings;
  return [
    "blankAnswers",
    "invalidDropdowns",
    "uncheckedValidations",
    "comments",
    "metadata",
    "hiddenSheets",
    "hiddenRows",
    "hiddenColumns",
    "oldNameMatches",
    "placeholderMatches",
    "externalLinks",
    "unsupportedParts",
    "unwritableAnswers",
  ].some((key) => f[key].length)
    ? 2
    : 0;
}
if (
  process.argv[1] &&
  (await fs.realpath(process.argv[1]).catch(() => null)) ===
    fileURLToPath(import.meta.url)
) {
  main(process.argv.slice(2))
    .then((code) => {
      process.exitCode = code;
    })
    .catch((error) => {
      console.error("Inspection not completed: " + safeText(error.message));
      process.exitCode = 1;
    });
}
