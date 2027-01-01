const MAX_TEXT_BYTES = 2 * 1024 * 1024;
const MAX_PARAGRAPHS = 5000;
const MAX_QUESTIONS = 500;
const MAX_EXCERPTS = 3;
const MAX_SNIPPET_CHARS = 600;
const MAX_LINE_CHARS = 16000;
const MAX_OUTPUT_BYTES = 128 * 1024;
const TOPICS = [
  {
    id: "incident",
    label: "Security incident notice",
    pattern: /\b(?:breach|security incident|security event)\b/i,
  },
  {
    id: "subprocessor",
    label: "Subprocessor notice",
    pattern: /\bsub[- ]?processors?\b/i,
  },
  {
    id: "audit",
    label: "Audit / inspection notice",
    pattern: /\b(?:on[- ]?site|inspection|audit notice|right to audit)\b/i,
  },
];
const NUMBERS = new Map([
  ["one", 1],
  ["two", 2],
  ["three", 3],
  ["four", 4],
  ["five", 5],
  ["six", 6],
  ["seven", 7],
  ["eight", 8],
  ["nine", 9],
  ["ten", 10],
  ["twelve", 12],
  ["fourteen", 14],
  ["fifteen", 15],
  ["twenty-four", 24],
  ["thirty", 30],
  ["forty-eight", 48],
  ["seventy-two", 72],
  ["ninety", 90],
]);

function paragraphs(text) {
  if (
    typeof text !== "string" ||
    Buffer.byteLength(text, "utf8") > MAX_TEXT_BYTES
  ) {
    throw new Error("MSA_TEXT_LIMIT_EXCEEDED_OR_INVALID");
  }
  const rows = text
    .replace(/\r\n?/g, "\n")
    .split("\n")
    .map((row, index) => ({ text: row.trim(), line: index + 1 }))
    .filter((row) => row.text);
  if (rows.length > MAX_PARAGRAPHS)
    throw new Error("MSA_PARAGRAPH_LIMIT_EXCEEDED");
  if (rows.some((row) => row.text.length > MAX_LINE_CHARS))
    throw new Error("MSA_LINE_LIMIT_EXCEEDED_UNSUPPORTED");
  return rows;
}

function uniqueMatches(text, regex) {
  const values = new Set();
  for (const match of text.matchAll(regex)) {
    values.add(match[0].toLowerCase().replace(/\s+/g, " "));
    // More than three distinct matches is already ambiguous. Do not amplify it.
    if (values.size >= 4) break;
  }
  return [...values];
}

function snippet(text) {
  return {
    text: text.slice(0, MAX_SNIPPET_CHARS),
    truncated: text.length > MAX_SNIPPET_CHARS,
  };
}

function fields(text) {
  const timeframes = uniqueMatches(
    text,
    /\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|fourteen|fifteen|twenty[- ]four|thirty|forty[- ]eight|seventy[- ]two|ninety)(?:\s*\(\d+\))?\s+(?:business\s+|calendar\s+)?(?:hours?|days?|weeks?)\b/gi,
  );
  const triggers = uniqueMatches(
    text,
    /\b(?:confirmed (?:security )?(?:incident|breach)|suspected (?:security )?(?:event|incident|breach)|upon (?:confirmation|discovery)|after (?:confirmation|discovery)|becoming aware|before (?:adding|appointing|engaging)|prior (?:written )?(?:notice|approval)|unannounced)\b/gi,
  );
  const recipients = uniqueMatches(
    text,
    /\b(?:designated security contact|primary account administrator|all (?:customer )?end[- ]users|regulators?|supervisory authorit(?:y|ies)|affected individuals|customer(?:'s)? (?:security|legal) (?:contact|team)|customer)\b/gi,
  );
  return { timeframe: timeframes, trigger: triggers, recipient: recipients };
}

function normalizeTime(text) {
  const match =
    /^(\d+|[a-z -]+?)(?:\s*\((\d+)\))?\s+(?:(business|calendar)\s+)?(hours?|days?|weeks?)$/.exec(
      text,
    );
  if (!match) return null;
  const raw = match[1].replaceAll(" ", "-");
  const amount = /^\d+$/.test(raw) ? Number(raw) : NUMBERS.get(raw);
  if (amount === undefined || (match[2] && Number(match[2]) !== amount))
    return null;
  if (match[3] === "business")
    return `${amount}:business:${match[4].replace(/s$/, "")}`;
  const factor = match[4].startsWith("hour")
    ? 1
    : match[4].startsWith("day")
      ? 24
      : 168;
  return `${amount * factor}:calendar-hours`;
}

/** Compare only explicit supplied text. No evidence verdict or legal interpretation. */
export function compareMsaTexts(msaText, questionnaireText) {
  const msa = paragraphs(msaText);
  const questions = paragraphs(questionnaireText);
  const comparisons = [];
  const byTopic = new Map(TOPICS.map((topic) => [topic.id, []]));
  for (const paragraph of msa) {
    for (const topic of TOPICS)
      if (topic.pattern.test(paragraph.text))
        byTopic.get(topic.id).push(paragraph);
  }
  let outputBytes = 4096;
  const addComparison = (row) => {
    outputBytes += Buffer.byteLength(JSON.stringify(row), "utf8") + 2;
    if (outputBytes > MAX_OUTPUT_BYTES)
      throw new Error(
        "MSA_OUTPUT_LIMIT_EXCEEDED_UNSUPPORTED; use fewer questions or narrower excerpts",
      );
    comparisons.push(row);
  };
  for (const entry of questions) {
    const question = entry.text;
    const topics = TOPICS.filter((topic) => topic.pattern.test(question));
    if (
      !topics.length ||
      !/\b(?:notice|notify|notification|inform|within|hours?|days?|weeks?|approval)\b/i.test(
        question,
      )
    )
      continue;
    if (comparisons.length >= MAX_QUESTIONS)
      throw new Error("MSA_QUESTION_LIMIT_EXCEEDED_UNSUPPORTED");
    const uniqueCandidates = new Map();
    for (const topic of topics) {
      for (const paragraph of byTopic.get(topic.id))
        uniqueCandidates.set(paragraph.line, paragraph);
    }
    const candidates = [...uniqueCandidates.values()].sort(
      (a, b) => a.line - b.line,
    );
    const topic = topics.map((entry) => entry.label).join(" / ");
    const shownCandidates = candidates.slice(0, MAX_EXCERPTS);
    const questionSnippet = snippet(question);
    const excerptSnippets = shownCandidates.map((candidate) =>
      snippet(candidate.text),
    );
    const display = {
      line: entry.line,
      topic,
      questionnaireText: questionSnippet.text,
      questionnaireTextTruncated: questionSnippet.truncated,
      msaExcerpts: excerptSnippets.map((item) => item.text),
      msaExcerptLines: shownCandidates.map((item) => item.line),
      msaExcerptTruncated: excerptSnippets.map((item) => item.truncated),
      candidateCount: candidates.length,
      omittedCandidateCount: Math.max(
        0,
        candidates.length - shownCandidates.length,
      ),
    };
    if (topics.length !== 1 || candidates.length !== 1) {
      addComparison({
        ...display,
        status: "UNCHECKED",
        reason: !candidates.length
          ? "No matching supplied MSA paragraph"
          : "Multiple possible topics or MSA paragraphs; choose a specific excerpt",
        differences: [],
      });
      continue;
    }
    const ask = fields(question);
    const governing = fields(candidates[0].text);
    const differences = [];
    const uncheckedFields = [];
    for (const key of ["timeframe", "trigger", "recipient"]) {
      if (ask[key].length !== 1 || governing[key].length !== 1) {
        uncheckedFields.push(key);
        continue;
      }
      const left =
        key === "timeframe" ? normalizeTime(ask[key][0]) : ask[key][0];
      const right =
        key === "timeframe"
          ? normalizeTime(governing[key][0])
          : governing[key][0];
      if (left === null || right === null) uncheckedFields.push(key);
      else if (left !== right)
        differences.push({
          field: key,
          questionnaire: ask[key][0],
          msa: governing[key][0],
        });
    }
    addComparison({
      ...display,
      questionnaireFields: ask,
      msaFields: governing,
      differences,
      uncheckedFields,
      status: differences.length
        ? "WORDING_DIFFERENCE"
        : uncheckedFields.length
          ? "UNCHECKED"
          : "MATCHED_EXTRACTED_FIELDS",
    });
  }
  const result = {
    mode: "OFFLINE_READ_ONLY",
    comparisonType: "SUPPLIED_TEXT_NOTIFICATION_WORDING_ONLY",
    status: comparisons.length ? "COMPARED" : "UNCHECKED",
    comparedQuestionCount: comparisons.length,
    differenceCount: comparisons.filter((row) => row.differences.length).length,
    uncheckedCount: comparisons.filter(
      (row) => row.status === "UNCHECKED" || row.uncheckedFields?.length,
    ).length,
    comparisons,
    outputLimits: {
      maxQuestionCount: MAX_QUESTIONS,
      maxShownCandidates: MAX_EXCERPTS,
      maxSnippetCharacters: MAX_SNIPPET_CHARS,
      maxOutputBytes: MAX_OUTPUT_BYTES,
    },
    limitations: [
      "English notice wording only; no legal, compliance, enforceability or evidence verdict.",
      "Only explicit timeframes, recipients and triggers are compared; absent or ambiguous fields remain unchecked.",
      "Multiple possible source paragraphs are not guessed. Formulae, PDFs, OCR and legal cross-references are not interpreted.",
      "Returned excerpts are supplied document text. An MCP host may transmit tool output to its configured model provider.",
      "Displayed snippets may be truncated and at most three candidates are shown; real candidate counts and original line numbers are retained. Over-budget requests fail explicitly as unsupported.",
    ],
  };
  if (Buffer.byteLength(JSON.stringify(result), "utf8") > MAX_OUTPUT_BYTES) {
    throw new Error(
      "MSA_OUTPUT_LIMIT_EXCEEDED_UNSUPPORTED; use fewer questions or narrower excerpts",
    );
  }
  return result;
}
