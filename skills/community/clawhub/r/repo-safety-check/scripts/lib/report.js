'use strict';
// Turns findings into the text report or the --json report. Both go through the same final masking.

const { maskEmailsIn, safeText, plural } = require('./util');

const ORDER = { high: 0, look: 1, tidy: 2 };
const LABEL = { high: 'High', look: 'Worth a look', tidy: 'Tidy-up' };

function cleanFinding(f) {
  return {
    severity: LABEL[f.severity],
    check: f.check,
    ...(f.confidence ? { confidence: f.confidence } : {}),
    what: maskEmailsIn(safeText(f.title, 400)),
    where: (f.where || []).map((w) => maskEmailsIn(safeText(w, 400))),
    fix: maskEmailsIn(safeText(f.fix, 900)),
    _rank: ORDER[f.severity],
  };
}

function buildReport({ version, results, notChecked, scanner, problems }) {
  const repositories = results.map((r) => {
    const findings = r.findings.map(cleanFinding).sort((a, b) => a._rank - b._rank);
    const count = (label) => findings.filter((f) => f.severity === label).length;
    const counts = { high: count('High'), worthALook: count('Worth a look'), tidyUp: count('Tidy-up') };
    const status = r.failed ? 'not checked' : counts.high || counts.worthALook ? 'needs attention' : 'looks fine';
    return {
      name: safeText(r.name, 150),
      url: r.url || null,
      status,
      counts,
      findings: findings.map(({ _rank, ...rest }) => rest),
      advice: (r.advice || []).map((n) => maskEmailsIn(safeText(n, 900))),
      notes: (r.notes || []).map((n) => maskEmailsIn(safeText(n, 400))),
    };
  });
  const checked = repositories.filter((r) => r.status !== 'not checked');
  const attention = checked.filter((r) => r.status === 'needs attention').length;
  const fine = checked.length - attention;
  const failed = repositories.length - checked.length;
  let text = `${plural(checked.length, 'repository', 'repositories')} checked: ${attention} ${attention === 1 ? 'needs' : 'need'} attention, ${fine} ${fine === 1 ? 'looks' : 'look'} fine`;
  if (failed) text += `, ${failed} could not be checked`;
  return {
    tool: 'repo-safety-check',
    version,
    readOnly: true,
    secretScanner: scanner,
    summary: { checked: checked.length, needAttention: attention, lookFine: fine, couldNotCheck: failed, text: text + '.' },
    repositories,
    problems: (problems || []).map((p) => maskEmailsIn(safeText(p, 400))),
    notChecked,
  };
}

/** Word-wrap `text`; the first line starts with `first`, the others with `rest`. */
function block(first, rest, text, width = 100) {
  const words = String(text).split(/ +/).filter(Boolean);
  const lines = [];
  let line = first;
  let empty = true;
  for (const w of words) {
    if (!empty && (line + " " + w).length > width) { lines.push(line); line = rest + w; }
    else { line = empty ? line + w : line + " " + w; }
    empty = false;
  }
  lines.push(line);
  return lines.join("\n");
}

function renderText(report) {
  const out = [];
  out.push(`repo-safety-check ${report.version}: read-only, nothing was changed.`);
  out.push("");
  out.push(report.summary.text);
  if (report.secretScanner.engine !== "gitleaks") {
    out.push("");
    out.push(block("", "", "Note: gitleaks is not installed, so secrets were looked for with a small built-in list of key formats. That is weaker and will miss things. Install gitleaks (macOS: brew install gitleaks; others: https://github.com/gitleaks/gitleaks#installing) and run again."));
  }
  for (const p of report.problems) out.push("", block("Problem: ", "  ", p));
  for (const repo of report.repositories) {
    out.push("");
    const c = repo.counts;
    const tally = repo.status === "not checked" ? "" : ` (${c.high} high, ${c.worthALook} worth a look, ${c.tidyUp} tidy-up)`;
    out.push(`== ${repo.name}: ${repo.status}${tally} ==`);
    if (repo.url) out.push(repo.url);
    let last = "";
    let n = 0;
    for (const f of repo.findings) {
      if (f.severity !== last) { out.push("", `  ${f.severity.toUpperCase()}`); last = f.severity; }
      n++;
      out.push(block(`  ${n}. `, "     ", f.what));
      f.where.forEach((w, i) => out.push(block(i === 0 ? "     Where: " : "            ", "            ", w)));
      out.push(block("     Fix:   ", "            ", f.fix));
    }
    if (!repo.findings.length && repo.status !== "not checked") out.push("", "  Nothing found.");
    for (const a of repo.advice) out.push("", block("  ", "  ", a));
    if (repo.notes.length) {
      out.push("");
      for (const note of repo.notes) out.push(block("  Note: ", "        ", note));
    }
  }
  out.push("");
  out.push("Not checked:");
  for (const item of report.notChecked) out.push(block("  - ", "    ", item));
  return out.join("\n") + "\n";
}

module.exports = { buildReport, renderText, LABEL };
