#!/usr/bin/env node
// Compares a text before and after editing, and reports every fact that changed.
//   node facts.mjs before.md after.md [--json]
// Exit code: 0 nothing changed, 2 something needs a look, 1 wrong usage.
//
// "changed" means a number, name, date, link, quote, citation or piece of code is gone or new.
// "check" means the fact is still there but what is said about it may have moved:
// a hedge, bound, precision marker or obligation was dropped or altered ("fastest 8s" became "only 8s",
// "must" became "should", "12%" became "about 12%"), or a number now counts something else.
import { readFileSync } from "node:fs";
import { isMain } from "./cli.mjs";

const words = (s) => s.split("|");
const anyOf = (list) => new RegExp(`(?<![\\p{L}\\p{N}-])(?:${list})(?![\\p{L}\\p{N}-])`, "giu");

const MULTIPLIER = { hundred: 1e2, ratus: 1e2, thousand: 1e3, ribu: 1e3, rb: 1e3, k: 1e3, million: 1e6, juta: 1e6, jt: 1e6, m: 1e6, billion: 1e9, miliar: 1e9, milyar: 1e9, bn: 1e9, trillion: 1e12, triliun: 1e12 };
const SPELLED = Object.fromEntries([
  ...words("zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve").map((w, i) => [w, i]),
  ...words("nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas").map((w, i) => [w, i]),
]);
const QUALIFIER = {
  about: "about|around|roughly|approximately|some|circa|~|≈|sekitar|kira-kira|kurang lebih|kisaran",
  average: "average|on average|rata-rata|rata rata",
  fastest: "fastest|quickest|best case|best-case|paling cepat|tercepat",
  slowest: "slowest|worst case|worst-case|paling lambat|terlambat|terlama",
  only: "only|just|merely|as little as|hanya|cuma|cuman",
  "more than": "over|more than|at least|above|exceeding|no fewer than|>|≥|>=|lebih dari|di atas|sedikitnya|setidaknya|paling sedikit|minimal|melebihi",
  "less than": "under|less than|fewer than|below|up to|at most|almost|nearly|maximum|max|highest|<|≤|<=|kurang dari|di bawah|hampir|paling banyak|maksimal|hingga",
};
const QUALIFIER_CJK = {
  about: "大约|约",
  average: "平均",
  fastest: "最快",
  slowest: "最慢",
  only: "只需",
  "more than": "至少|最少|不低于|不少于",
  "less than": "最多|至多|最高|不超过|不高于",
};
// Markers can matter without a digit next to them ("about a dozen", "apply at least once", "must", "建议").
// Each group keeps synonyms together, so swapping "about" for "around" does not look like a change.
const MARKERS = {
  about: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:about|around|roughly|approximately|circa|sekitar|kira-kira|kurang lebih|kisaran)(?![\p{L}\p{N}-])\s+(?=(?:a\s+)?(?:dozen|half|\d|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|thousand|million|dozens|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas|seratus|seribu|sejuta))|(?:大约|约)\s*(?=[\d一二三四五六七八九十百千万亿半两])/giu },
  average: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:average|on average|rata-rata|rata rata)(?![\p{L}\p{N}-])|平均/giu },
  fastest: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:fastest|quickest|best case|best-case|paling cepat|tercepat)(?![\p{L}\p{N}-])|最快/giu },
  slowest: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:slowest|worst case|worst-case|paling lambat|terlambat|terlama)(?![\p{L}\p{N}-])|最慢/giu },
  only: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:only|just|merely|as little as|hanya|cuma|cuman)(?![\p{L}\p{N}-])|只需/giu },
  exact: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:exactly|exact|precisely|persis|tepatnya)(?![\p{L}\p{N}-])|恰好|正好/giu },
  lower: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:at least|at minimum|no fewer than|minimal|minimum|lebih dari|di atas|sedikitnya|setidaknya|paling sedikit|melebihi)(?![\p{L}\p{N}-])|至少|最少|不低于|不少于/giu },
  upper: { kind: "qualifier", re: /(?<![\p{L}\p{N}-])(?:at most|no more than|up to|maximum|maximal|highest|maksimal|hingga|paling banyak)(?![\p{L}\p{N}-])|最多|至多|最高|不超过|不高于/giu },
  obligation: { kind: "modality", re: /(?<![\p{L}\p{N}-])(?:must|shall|required|mandatory|have to|has to|had to|need to|needs to|wajib|harus|mesti|diwajibkan)(?![\p{L}\p{N}-])|必须|务必/giu },
  recommendation: { kind: "modality", re: /(?<![\p{L}\p{N}-])(?:should|recommended|recommend|advisable|advised|disarankan|sebaiknya|seharusnya|dianjurkan)(?![\p{L}\p{N}-])|建议|应该|应当/giu },
};
const QUALIFIER_GROUPS = ["about", "average", "fastest", "slowest", "only", "exact", "lower", "upper"];
const DATE_WORDS = /(?<![\p{L}\p{N}])(?:January|February|March|April|May(?![ \t]+(?:I|we|you|he|she|it|they|there|this|that|be|have|need|want|seem|sound|look|feel|become)\b)|June|July|August|September|October|November|December|Januari|Februari|Maret|Mei|Juni|Juli|Agustus|Oktober|Desember|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|Senin|Selasa|Rabu|Kamis|Jumat|Sabtu|Minggu)(?![\p{L}\p{N}])|(?:上|下|这|本)?(?:星期|周|礼拜)[一二三四五六日天]|(?:(?:\d{4})\s*年\s*)?\d{1,2}\s*月(?:\s*\d{1,2}\s*[日号號])?/gu;
const CERTAINTY = {
  hedge: "may|might|could|can(?! be seen)|possibly|perhaps|probably|likely|unlikely|appears?|seems?|suggests?|suggested|indicates?|estimated|reportedly|allegedly|suspected|tends?|preliminary|mungkin|barangkali|bisa jadi|kemungkinan|diduga|diperkirakan|cenderung|tampaknya|sepertinya|kelihatannya|berpotensi|(?<!(?:diharapkan|berharap|harapan|semoga|agar|supaya)[^.!?\\n]{0,80})dapat(?! di(?:ketahui|lihat|simpulkan|katakan))|konon|disebut-sebut|mengindikasikan",
  absolute: "always|never|proves?|proven|guarantees?|guaranteed|certainly|definitely|undoubtedly|clearly shows|every|all|none|selalu|pasti|terbukti|membuktikan|menjamin|dijamin|jelas menunjukkan|semua|seluruh|setiap",
  cause: "causes?|caused|leads? to|led to|results? in|resulted in|because of|due to|drives?|menyebabkan|disebabkan|mengakibatkan|akibat|berkat|membuat",
  link: "associated with|association|correlat\\w+|linked to|related to|coincid\\w+|berkorelasi|korelasi|berkaitan|terkait|berhubungan|bersamaan dengan",
  role: "led(?! (?:to|by|nowhere))|leading the|managed(?! to)|headed|directed|oversaw|supervised|spearheaded|memimpin|mengelola|mengepalai|membawahi|mengomandoi|bertanggung jawab atas",
  negation: "not|no|never|without|cannot|\\w+n['’]t|neither|nor|tidak|bukan|belum|tanpa|nggak|enggak|gak|tak|jangan",
};
// Chinese has no spaces between words, so word-boundary regexes miss markers inside a sentence.
const CJK_CERTAINTY = {
  hedge: /可能|也许|或许|似乎|看起来|初步|估计|推测|倾向于/g,
  absolute: /一定|肯定|必然|绝对|显然|证明|保证|所有|全部|每个|从不|永远|绝不/g,
  cause: /导致|造成|引起|因为|由于|使得/g,
  link: /相关|关联|有关|伴随/g,
  role: /负责|领导|管理|带领|主持/g,
  negation: /没有|不是|不会|不能|不要|不用|不得|未曾|并未|无法|并非|禁止|避免|缺乏|缺少|没(?!有|错)|不(?!过|错|少|断|仅|只|但|论|管|光|久|同|如|妨|愧)|未(?!来|必)|无(?!论|数|比|尽)|非(?!常|凡)/g,
};

// "1.250,5", "1,250.5" and "1250.5" all become 1250.5
export function toNumber(raw) {
  const s = raw.replace(/[\s\u00a0\u202f]/g, "");
  const last = Math.max(s.lastIndexOf("."), s.lastIndexOf(","));
  if (last < 0) return Number(s);
  const seps = s.match(/[.,]/g), mixed = new Set(seps).size > 1;
  const grouped = /^\d{1,3}([.,]\d{3})+$/.test(s) && !s.startsWith("0");
  if (!mixed && grouped) return Number(s.replace(/[.,]/g, ""));
  return Number(`${s.slice(0, last).replace(/[.,]/g, "")}.${s.slice(last + 1)}`);
}

// Shares of the words of one sentence that come back in another
const content = (s) => new Set(s.toLowerCase().match(/\p{L}{4,}|\d+(?:[.,]\d+)*/gu) ?? []);
const shared = (a, b) => { const x = content(a), y = content(b); return x.size ? [...x].filter((w) => y.has(w)).length / x.size : 0; };
const claims = (t) => t.replace(/\s+/g, " ").split(/(?<!\b(?:et al|dkk|vs|hlm|hal|pp?|No|Dr))(?<=[.!?]["”)]?) (?=["“(]?\p{Lu})/u);

// Pulls one kind of token out of the text and blanks it, so that it is not read again as another kind
function take(state, regex, make = (m) => m[0]) {
  const found = [];
  state.text = state.text.replace(regex, (...m) => {
    const v = make(m);
    if (v == null) return m[0];
    found.push(v);
    return " ".repeat(m[0].length);
  });
  return found;
}

function qualifierBefore(before) {
  for (const [name, list] of Object.entries(QUALIFIER)) if (new RegExp(`(?:^|[^\\p{L}])${list}(?:\\s(?:the|a|an|sampai))?\\s*$`, "iu").test(before)) return name;
  for (const [name, list] of Object.entries(QUALIFIER_CJK)) if (new RegExp(`(?:${list})\\s*$`, "u").test(before)) return name;
  return "";
}
function qualifierAfter(after) {
  const m = after.match(/^\s*(左右|上下|以内|以下|以上)/u);
  if (!m) return "";
  return /左右|上下/.test(m[1]) ? "about" : /以内|以下/.test(m[1]) ? "less than" : "more than";
}

export function extract(source) {
  const state = { text: source.replace(/^\uFEFF/, "").replace(/\r/g, "") };
  const out = {};
  out.code = [...take(state, /```[^\n]*\n[\s\S]*?```/g, (m) => m[0].trim()), ...take(state, /`[^`\n]+`/g)];
  out.link = take(state, /\b(?:https?:\/\/|www\.|doi:\s?10\.)[^\s<>"”)\]]+|\b[\w.+-]+@[\w-]+\.[\w.]+/gi, (m) => m[0].replace(/[.,;:!?]+$/, ""));
  out.citation = [
    ...take(state, /\\(?:cite|ref|eqref)\w*(?:\[[^\]]*\])*\{[^}]+\}/g),
    ...take(state, /\[(?:\d+(?:\s?[-–,;]\s?\d+)*|@[^\]]+)\]/g, (m) => m[0].replace(/\s/g, "").replace(/–/g, "-")),
    ...take(state, /\((?:[^()]*?\p{Lu}[^()]*?,?\s)?(?:\d{4}[a-z]?|n\.d\.|t\.t\.)(?:,\s*(?:p|pp|hlm|hal)\.?\s*[\d–-]+)?(?:;[^()]*)?\)/gu, (m) => (/\p{Lu}[\p{L}'’-]+[^()]*\d{4}/u.test(m[0]) ? m[0].replace(/\s+/g, " ") : null)),
  ];
  out.quote = [...state.text.matchAll(/“([^”]{12,}?)”|"([^"\n]{12,}?)"/g)].map((m) => (m[1] ?? m[2]).replace(/\s+/g, " ").replace(/[.,]$/, "").trim()).filter((q) => q.split(" ").length >= 3);
  out.date = take(state, DATE_WORDS, (m) => m[0].replace(/\s+/g, " ").trim().toLowerCase());

  const version = take(state, /(?<![\p{L}\p{N}])v?\d+(?:\.\d+){2,}(?:-[\w.]+)?(?![\p{N}])/gu, (m) => (/^\d{1,3}(\.\d{3})+$/.test(m[0]) ? null : m[0]));
  version.push(...take(state, /(?<![\p{L}\p{N}])\p{Lu}[\p{L}\p{N}]*-\p{N}+(?:\.\p{N}+)*(?![\p{L}\p{N}])/gu)); // COVID-19, SHA-1
  out.marker = Object.fromEntries(Object.entries(MARKERS).map(([k, { re }]) => [k, [...state.text.matchAll(re)].map((m) => m[0].replace(/\s+/g, " ").trim().toLowerCase())]));
  out.number = [];
  const numberRe = /(?<![\p{L}\p{N}_])(rp\.?|usd|idr|us\$|s\$|\$|€|£)?\s?([-−]?(?:\d+(?:[.,\u00a0\u202f]\d+)*|\.\d+)(?:e[-+]?\d+)?)(\s?%|\s(?:percent|persen)\b|\s?(?:hundred|thousand|million|billion|trillion|ratus|ribu|juta|miliar|milyar|triliun|rb|jt|bn|[km])(?![\p{L}\p{N}]))?/giu;
  for (const m of state.text.matchAll(numberRe)) {
    const tail = (m[3] ?? "").trim().toLowerCase(), percent = /^(%|percent|persen)$/.test(tail);
    const digits = m[2].replace("−", "-"), value = (/e/i.test(digits) ? Number(digits) : toNumber(digits.replace(/^-/, "")) * (digits.startsWith("-") && /[\s(]$/.test(state.text.slice(0, m.index) || " ") ? -1 : 1)) * (percent ? 1 : MULTIPLIER[tail] ?? 1);
    const before = state.text.slice(Math.max(0, m.index - 24), m.index + (m[1]?.length ?? 0)).replace(/(rp\.?|usd|idr|us\$|s\$|\$|€|£)\s?$/i, "");
    const after = state.text.slice(m.index + m[0].length, m.index + m[0].length + 60);
    out.number.push({
      raw: m[0].trim(), digits, value: Number(value.toPrecision(12)), unit: percent ? "%" : (m[1] ?? "").replace(/\.$/, "").toLowerCase(),
      qualifier: qualifierBefore(before) || qualifierAfter(after),
      noun: (after.match(/^[\s-]*(?:(?:of|the|a|an|in|dari|para)\s+)*([\p{L}]{3,})/u)?.[1] ?? "").toLowerCase(),
    });
  }
  state.text = state.text.replace(numberRe, (m) => " ".repeat(m.length));
  // Names: capitalised in the middle of a sentence, or written in a way ordinary words are not (SATUSEHAT, GitHub, COVID-19)
  const names = new Set(version), body = state.text.replace(/^#+ .*$/gm, (h) => `. ${h.replace(/^#+ /, "").replace(/(?<=\s)\p{Lu}(?=\p{Ll})/gu, (c) => c.toLowerCase())}`);
  const Word = "\\p{Lu}(?:[\\p{L}\\p{N}'’&-]|\\.(?=[\\p{L}\\p{N}]))*";
  for (const m of body.matchAll(new RegExp(`(?<=[\\p{L}\\p{N},;:)’'"”] ["“(]?|\\()${Word}(?: (?:of|and|de|bin|van|von)(?= \\p{Lu})| ${Word})*`, "gu"))) {
    const n = m[0].replace(/[.'’-]+$/, "").replace(/['’]s$/, "");
    if (n.length > 1 && !/^(I['’]\w+|Anda)$/.test(n)) names.add(n);
  }
  for (const m of body.matchAll(/(?<![\p{L}\p{N}])(?:\p{Lu}{2,}[\p{L}\p{N}]*(?:-\p{N}+)?|\p{L}+\p{Ll}\p{Lu}[\p{L}\p{N}]*)(?![\p{L}])/gu)) names.add(m[0]);
  out.name = [...names];
  out.certainty = Object.fromEntries(Object.entries(CERTAINTY).map(([k, list]) => [k, [
    ...(state.text.match(anyOf(list)) ?? []).map((w) => w.toLowerCase()),
    ...(CJK_CERTAINTY[k] ? [...state.text.matchAll(CJK_CERTAINTY[k])].map((m) => m[0].toLowerCase()) : []),
  ]]));
  return out;
}

const flat = (s) => s.toLowerCase().replace(/[’‘]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, " ");

export function compare(before, after) {
  const a = extract(before), b = extract(after), textA = flat(before), textB = flat(after), items = [];
  const add = (level, kind, message, from, to) => items.push({ level, kind, message, ...(from !== undefined && { from }), ...(to !== undefined && { to }) });

  for (const kind of ["code", "link", "citation", "quote", "date"]) {
    for (const x of new Set(a[kind])) if (!b[kind].some((y) => flat(y) === flat(x)) && !(kind !== "code" && textB.includes(flat(x)))) add("changed", kind, `${kind} is gone or altered`, x);
    for (const y of new Set(b[kind])) if (!a[kind].some((x) => flat(x) === flat(y)) && !textA.includes(flat(y))) add("changed", kind, `${kind} was not in the original`, undefined, y);
  }

  const spelled = (t) => new Set([...flat(t).matchAll(/\p{L}+/gu)].map((m) => SPELLED[m[0]]).filter((v) => v !== undefined));
  const [spelledA, spelledB] = [spelled(before), spelled(after)], seen = new Set();
  for (const x of a.number) {
    const same = b.number.filter((y) => y.value === x.value);
    const key = `${x.value}|${x.unit}|${x.qualifier}|${x.noun}`;
    if (seen.has(key)) continue;
    seen.add(key);
    if (!same.length) { if (!spelledB.has(x.value)) add("changed", "number", "number is gone or altered", x.raw); continue; }
    if (x.unit && !same.some((y) => y.unit === x.unit) && !textB.includes(flat(x.raw))) add("check", "number", "unit or currency changed", x.raw, same[0].raw);
    const marks = (n) => n.digits.replace(/[^.,]/g, "");
    if (marks(x) && same.every((y) => marks(y) && marks(y) !== marks(x))) add("check", "number", "the decimal or thousands mark changed", x.raw, same[0].raw);
    if (!same.some((y) => y.qualifier === x.qualifier)) add("check", "number", `"${x.qualifier || "exact"}" became "${same[0].qualifier || "exact"}"`, x.raw, same[0].raw);
    if (x.noun && !textB.includes(x.noun) && same.every((y) => y.noun && !textA.includes(y.noun))) continue; // a synonym, not a swap
    if (x.noun && same.every((y) => y.noun && y.noun !== x.noun && textA.includes(y.noun)) && a.number.some((z) => z.value !== x.value && same.some((y) => y.noun === z.noun))) add("check", "number", "number now stands with another thing", `${x.raw} ${x.noun}`, `${same[0].raw} ${same[0].noun}`);
  }
  for (const y of b.number) if (!a.number.some((x) => x.value === y.value) && !spelledA.has(y.value)) add("changed", "number", "number was not in the original", undefined, y.raw);

  const known = (n, text) => text.includes(flat(n)) || n.split(" ").every((w) => w.length < 3 || text.includes(flat(w)));
  for (const n of a.name) if (!known(n, textB)) add("changed", "name", "name is gone or altered", n);
  for (const n of b.name) if (!known(n, textA)) add("changed", "name", "name was not in the original", undefined, n);

  // A citation that stands in a sentence made of other claims now supports something its source may not say
  const [saidA, saidB] = [claims(before), claims(after)];
  for (const c of new Set(a.citation)) {
    const from = saidA.find((s) => flat(s).includes(flat(c))), to = saidB.find((s) => flat(s).includes(flat(c))); if (!from || !to) continue;
    const bare = (s) => flat(s).replace(flat(c), " "), own = shared(bare(from), bare(to));
    if (own < 0.25 && saidA.some((s) => s !== from && shared(bare(s), bare(to)) >= 0.5)) add("check", "citation", "the citation now stands with another claim", c, to);
  }

  const count = (side, k) => side.certainty[k].length, listed = (side, k) => [...new Set(side.certainty[k])].join(", ") || "none";
  const lost = (k) => { const left = [...b.certainty[k]]; return a.certainty[k].filter((w) => { const i = left.indexOf(w); if (i < 0) return true; left.splice(i, 1); return false; }).join(", "); };
  if (count(b, "hedge") < count(a, "hedge")) add("check", "certainty", "a hedge is gone, so the claim may now sound surer", lost("hedge"));
  if (count(b, "absolute") > count(a, "absolute")) add("check", "certainty", "more absolute words than the original", listed(a, "absolute"), listed(b, "absolute"));
  if (count(b, "link") < count(a, "link") && count(b, "cause") > count(a, "cause")) add("check", "certainty", "a link may have become a cause", listed(a, "link"), listed(b, "cause"));
  if (count(b, "role") > count(a, "role")) add("check", "role", "a bigger role than the original gives", listed(a, "role"), listed(b, "role"));
  if (count(b, "negation") !== count(a, "negation")) add("check", "negation", "the number of negations changed", `${count(a, "negation")}`, `${count(b, "negation")}`);

  const seenTokens = (side, groups) => [...new Set(groups.flatMap((k) => side.marker[k]))].join(", ");
  const lostQ = QUALIFIER_GROUPS.filter((k) => b.marker[k].length < a.marker[k].length);
  const addedQ = QUALIFIER_GROUPS.filter((k) => b.marker[k].length > a.marker[k].length);
  if (lostQ.length && addedQ.length) add("check", "qualifier", "a precision or expectation marker changed", seenTokens(a, lostQ), seenTokens(b, addedQ));
  else if (lostQ.length) add("check", "qualifier", "a qualifier or precision marker is gone", seenTokens(a, lostQ));
  else if (addedQ.length) add("check", "qualifier", "a qualifier or precision marker was added", undefined, seenTokens(b, addedQ));
  const obA = a.marker.obligation.length, obB = b.marker.obligation.length, recA = a.marker.recommendation.length, recB = b.marker.recommendation.length;
  if (obA > obB && recB > recA) add("check", "modality", "an obligation became a recommendation", seenTokens(a, ["obligation"]), seenTokens(b, ["recommendation"]));
  else if (obB > obA && recA > recB) add("check", "modality", "a recommendation became an obligation", seenTokens(a, ["recommendation"]), seenTokens(b, ["obligation"]));
  else {
    if (obB < obA) add("check", "modality", "a requirement marker is gone", seenTokens(a, ["obligation"]));
    if (obB > obA) add("check", "modality", "a requirement marker was added", undefined, seenTokens(b, ["obligation"]));
    if (recB < recA) add("check", "modality", "a recommendation marker is gone", seenTokens(a, ["recommendation"]));
    if (recB > recA) add("check", "modality", "a recommendation marker was added", undefined, seenTokens(b, ["recommendation"]));
  }
  return { changed: items.filter((x) => x.level === "changed").length, check: items.filter((x) => x.level === "check").length, items };
}

if (isMain(import.meta.url)) {
  const args = process.argv.slice(2), json = args.includes("--json"), files = args.filter((x) => !x.startsWith("--"));
  if (files.length !== 2) { console.error("Usage: node facts.mjs before.md after.md [--json]"); process.exit(1); }
  const r = compare(...files.map((f) => readFileSync(f, "utf8")));
  if (json) console.log(JSON.stringify(r, null, 2));
  else {
    console.log(r.items.length ? `${r.changed} changed, ${r.check} to check` : "No fact changed.");
    for (const x of r.items) console.log(`  [${x.level}] ${x.message}: ${[x.from, x.to].filter((v) => v !== undefined).map((v) => JSON.stringify(v.length > 90 ? `${v.slice(0, 87)}...` : v)).join(" -> ")}`);
  }
  process.exitCode = r.items.length ? 2 : 0;
}
