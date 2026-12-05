// `--find` v2 (0.5.0). BM25 over tool names, slugs and descriptions, fused with
// the task matcher in get-route.mjs by reciprocal rank fusion (k=60). Offline:
// it reads references/route-index.json, which CI builds (scripts/build-route-index.mjs).
// Property words (free, keyless) add a small boost and never drop a tool. The
// word "mcp" is a small boost only, never a filter. The old ranker stays in
// get-route.mjs (findRoute) and is reachable with `--find-legacy`.
import { readFile } from "node:fs/promises";
import { findTasks, stem } from "./get-route.mjs";

export const BM25_K1 = 1.2;
export const BM25_B = 0.75;
export const RRF_K = 60;
export const PROPERTY_BOOST = 0.002;
export const CATALOG_EDGE_WEIGHT = 0.5;
export const CARD_BYTE_SOFT_CAP = 520;
// Confidence flag (0.5.0, soft mode). The best card is always returned. A card is flagged
// low_confidence when none of these hold:
//   1. the task matcher scored an alias, phrase or brand hit (>= FLOOR_MATCHER_SCORE);
//   2. the query names a catalogued tool (every word of the tool name is in the query);
//   3. one of the top BM25 tools matches >= FLOOR_MIN_TERMS distinct query words that are
//      informative (idf >= FLOOR_MIN_IDF, so "and", "api", "with" do not count).
// A single stray word ("book", "smart", "delivery") that happens to sit in some vendor
// description is not evidence. Values tuned on the dev set only (expected.json plus negatives-dev.json).
export const FLOOR_MATCHER_SCORE = 400;
export const FLOOR_MIN_TERMS = 2;
export const FLOOR_MIN_IDF = 2.5;
export const FLOOR_TOP_DOCS = 5;
export const ROUTE_INDEX_SCHEMA = "agentready-route-index/1";

export function tokenize(value) {
  return String(value || "")
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((token) => token.length > 1)
    .map((token) => stem(token));
}

export function validateRouteIndex(index) {
  if (!index || index.schema !== ROUTE_INDEX_SCHEMA) throw new Error("unsupported route index schema");
  for (const key of ["docs", "tools", "tasks", "edges"]) {
    if (!Array.isArray(index[key])) throw new Error("route index is missing " + key);
  }
  if (!index.df || typeof index.df !== "object") throw new Error("route index is missing df");
  return index;
}

export async function loadRouteIndex(url = new URL("../references/route-index.json", import.meta.url)) {
  return validateRouteIndex(JSON.parse(await readFile(url, "utf8")));
}

export function indexViews(index) {
  const toolBySlug = new Map(index.tools.map((tool) => [tool.slug, tool]));
  const taskById = new Map(index.tasks.map((task) => [task.id, task]));
  const edgesByTool = new Map();
  const edgesByTask = new Map();
  for (const edge of index.edges) {
    if (!edgesByTool.has(edge.slug)) edgesByTool.set(edge.slug, []);
    edgesByTool.get(edge.slug).push(edge);
    if (!edgesByTask.has(edge.task)) edgesByTask.set(edge.task, []);
    edgesByTask.get(edge.task).push(edge);
  }
  return { toolBySlug, taskById, edgesByTool, edgesByTask };
}

export function bm25Rank(index, phrase) {
  const terms = tokenize(phrase);
  const ranked = [];
  for (const doc of index.docs) {
    let score = 0;
    for (const term of terms) {
      const tf = doc.tf[term] || 0;
      if (!tf) continue;
      const df = index.df[term] || 0;
      const idf = Math.log(1 + (index.N - df + 0.5) / (df + 0.5));
      const denom = tf + BM25_K1 * (1 - BM25_B + BM25_B * (doc.dl / (index.avgdl || 1)));
      score += idf * (tf * (BM25_K1 + 1)) / denom;
    }
    if (score > 0) ranked.push({ slug: doc.slug, score });
  }
  ranked.sort((a, b) => b.score - a.score || a.slug.localeCompare(b.slug));
  return ranked;
}

// Reciprocal rank fusion. On an exact tie the id that appears earlier in `prefer`
// wins (the task matcher's order), then ids sort alphabetically. Without this a tie
// is decided by the alphabet and can overrule a strong alias hit.
export function rrf(lists, prefer = []) {
  const scores = new Map();
  for (const list of lists) {
    list.forEach((id, i) => scores.set(id, (scores.get(id) || 0) + 1 / (RRF_K + i + 1)));
  }
  const rank = (id) => { const i = prefer.indexOf(id); return i < 0 ? Infinity : i; };
  return [...scores.entries()].sort((a, b) => b[1] - a[1] || rank(a[0]) - rank(b[0]) || String(a[0]).localeCompare(String(b[0])));
}

export function propertyHints(phrase) {
  const q = String(phrase || "").toLowerCase();
  return {
    mcp: /\bmcp\b/.test(q),
    keyless: /keyless|without a key|no api key|without an api key/.test(q),
    free: /\bfree\b/.test(q) && !/unknown/.test(q),
    exclude: (q.match(/alternative to ([a-z0-9][a-z0-9 .-]*?) for /) || [])[1] || "",
  };
}

function propertyHits(tool, want) {
  let n = 0;
  if (want.mcp && tool.mcp) n += 1;
  if (want.keyless && (tool.auth || []).includes("keyless")) n += 1;
  if (want.free && tool.free_tier === "yes") n += 1;
  return n;
}

// Fallback when the task matcher finds nothing: score tasks by the edges of the top tools.
function taskRankFromTools(views, toolRank) {
  const acc = new Map();
  for (const row of toolRank.slice(0, 20)) {
    for (const edge of views.edgesByTool.get(row.slug) || []) {
      const weight = edge.provenance === "start_here" ? 1 : CATALOG_EDGE_WEIGHT;
      acc.set(edge.task, (acc.get(edge.task) || 0) + row.score * weight);
    }
  }
  return [...acc.entries()]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([id]) => id);
}

function idfOf(index, term) {
  const df = index.df[term] || 0;
  return Math.log(1 + (index.N - df + 0.5) / (df + 0.5));
}

export function confidenceSignals(index, phrase, matcher, toolRank) {
  const terms = [...new Set(tokenize(phrase))];
  const matcherScore = matcher[0]?.score ?? 0;
  const termSet = new Set(terms);
  const named = index.tools.find((tool) => {
    const nameTokens = tokenize(tool.name);
    return nameTokens.length > 0 && String(tool.name).length >= 4 && nameTokens.every((t) => termSet.has(t));
  });
  let bestTerms = 0;
  for (const row of toolRank.slice(0, FLOOR_TOP_DOCS)) {
    const doc = index.docs.find((d) => d.slug === row.slug);
    const n = doc ? terms.filter((t) => doc.tf[t] && idfOf(index, t) >= FLOOR_MIN_IDF).length : 0;
    bestTerms = Math.max(bestTerms, n);
  }
  const reasons = [];
  if (matcherScore >= FLOOR_MATCHER_SCORE) reasons.push("task_matcher");
  if (named) reasons.push("names_tool:" + named.slug);
  if (bestTerms >= FLOOR_MIN_TERMS) reasons.push("bm25_terms");
  return { confident: reasons.length > 0, reasons, matcher_score: matcherScore, named_tool: named?.slug || null, bm25_informative_terms: bestTerms };
}

export const LOW_CONFIDENCE_HINT = "weak match: check alternates or run search.mjs";

function buildCard(task, alternates, tools, lowConfidence = false) {
  const card = {
    task: task ? { id: task.id, label: task.label } : null,
    alternates: alternates.slice(0, 2).map((row) => ({ id: row.id, label: row.label })),
    tools: tools.slice(0, 5).map((tool) => ({ slug: tool.slug, name: tool.name })),
  };
  if (lowConfidence) {
    card.low_confidence = true;
    card.hint = LOW_CONFIDENCE_HINT;
  }
  if (Buffer.byteLength(JSON.stringify(card)) > CARD_BYTE_SOFT_CAP) {
    card.tools = card.tools.map((tool) => ({ slug: tool.slug }));
  }
  return card;
}

// Returns { card, bytes, debug }. `card` is what an agent reads.
export function answerCard(index, inventory, phrase) {
  const views = indexViews(index);
  const want = propertyHints(phrase);
  let matcher = [];
  try {
    matcher = findTasks(phrase, inventory, 8);
  } catch {
    matcher = [];
  }
  const toolRank = bm25Rank(index, phrase);
  const fromTools = taskRankFromTools(views, toolRank);
  const matcherIds = matcher.map((row) => row.id);
  const taskIds = rrf([matcherIds, fromTools], matcherIds).map(([id]) => id);
  const pickedId = taskIds[0] || null;
  const lookup = (id) => views.taskById.get(id) || { id, label: id };
  const picked = pickedId ? lookup(pickedId) : null;
  const alternates = taskIds.slice(1, 3).map(lookup);

  const bm25Order = toolRank.map((row) => row.slug);
  const edgeOrder = (pickedId ? views.edgesByTask.get(pickedId) || [] : [])
    .slice()
    .sort((a, b) => {
      const ap = a.provenance === "start_here" ? 0 : 1;
      const bp = b.provenance === "start_here" ? 0 : 1;
      return ap - bp || bm25Order.indexOf(a.slug) - bm25Order.indexOf(b.slug);
    })
    .map((edge) => edge.slug);
  const pool = new Set([...edgeOrder, ...bm25Order.slice(0, 15)]);
  const fusedTools = rrf([bm25Order.filter((slug) => pool.has(slug)), edgeOrder]);
  const exclude = want.exclude.replace(/\s+/g, "-");
  const tools = [];
  for (const [slug, score] of fusedTools) {
    const tool = views.toolBySlug.get(slug);
    if (!tool) continue;
    if (exclude && (tool.slug.includes(exclude) || tool.name.toLowerCase().includes(want.exclude))) continue;
    tools.push({ ...tool, score: score + propertyHits(tool, want) * PROPERTY_BOOST });
  }
  tools.sort((a, b) => b.score - a.score || a.slug.localeCompare(b.slug));
  const confidence = confidenceSignals(index, phrase, matcher, toolRank);
  const card = buildCard(picked, alternates, tools, !confidence.confident && Boolean(picked || tools.length));
  return {
    card,
    confidence,
    bytes: Buffer.byteLength(JSON.stringify(card)),
    debug: {
      matcher: matcher.map((row) => ({ id: row.id, score: row.score })),
      bm25_top: toolRank.slice(0, 8).map((row) => ({ slug: row.slug, score: Number(row.score.toFixed(3)) })),
      from_tools: fromTools.slice(0, 5),
      fused_tasks: taskIds.slice(0, 5),
      fallback_task_from_tool_edges: matcher.length === 0 && Boolean(picked),
      confidence,
      hints: want,
      index: { built_at: index.built_at, tools: index.N, edges: index.edges.length },
    },
  };
}

// CLI result for `--find`. "lookup" always carries the best card; a weak match adds
// `low_confidence: true` and a hint. "unavailable" only when nothing matched at all.
export function findCard(phrase, inventory, index, { debug = false } = {}) {
  const { card, bytes, debug: dbg } = answerCard(index, inventory, phrase);
  const found = Boolean(card.task) || card.tools.length > 0;
  const out = found
    ? { status: "lookup", ...card }
    : {
        status: "unavailable",
        reason: "no_task_match",
        query: phrase,
        hint: "try a shorter generic intent, or search.mjs; do not guess a task ID",
        ...card,
      };
  return debug ? { ...out, bytes, debug: dbg } : out;
}
