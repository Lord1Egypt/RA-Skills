// Rules that work the same in every language. Shape of a rule:
//   id         stable name, also the key of its weight in weights.json
//   strength   3 almost always a problem, 2 strong, 1 only a problem when it piles up
//   why, fix   shown to the user, so plain and short
//   find       a global regex, or measure(doc) that returns [{ index, quote }]
//   allow      how many per 300 words are normal and stay unreported
//   lang, onlyIn, notIn   where the rule applies
//   examples   [before, after]: the rule must fire on the first and stay silent on the second
//   fine       human sentences that look similar and must stay silent
export const at = (doc, regex) => [...doc.source.matchAll(regex)].map((m) => ({ index: m.index, quote: m[0] }));
// For patterns that need a sentence or line boundary, check the text before a candidate match instead of
// putting an unbounded lookbehind in the regex. Long runs of whitespace make those lookbehinds quadratic.
export const after = (doc, find, boundary) => [...doc.body.matchAll(find)].filter((m) => boundary.test(doc.body.slice(0, m.index))).map((m) => ({ index: m.index, quote: m[0] }));
const spread = (list) => { const m = list.reduce((a, b) => a + b, 0) / list.length; return Math.sqrt(list.reduce((a, b) => a + (b - m) ** 2, 0) / list.length) / m; };

export default [
  {
    id: "leftover-placeholder", strength: 3,
    why: "A placeholder was never filled in.", fix: "Fill it in or remove it. Ask the author if the detail is unknown.",
    find: /\[(?!isi:|fill in:)(?:your|insert|add|company|name|date|link|title|nama|tanggal|masukkan|isi|perusahaan|posisi|jabatan)\b[^\]\n]{0,50}\](?!\()|\blorem ipsum\b/gi,
    examples: [["Dear [Hiring Manager's Name],\nI saw [Company Name] is hiring.", "Dear Ms Putri,\nI saw Karsa Logistics is hiring."], ["Hormat saya,\n[Nama Lengkap]", "Hormat saya,\nDimas Arya"]],
    fine: ["See [the guide](https://example.org) first.", "The array is indexed as [i].", "It arrives on [fill in: delivery date]."], // our own gaps are listed by check.mjs
  },
  {
    id: "leftover-markup", strength: 3,
    why: "Export residue from a chatbot is still in the text.", fix: "Delete it, and check that the source it pointed to is real.",
    measure: (doc) => at(doc, /:contentReference\[[^\]]*\](?:\{[^}]*\})?|\boaicite\b|\bturn\d+(?:search|view|news|image)\d+\b|[?&]utm_source=(?:chatgpt\.com|openai|copilot\.com|perplexity)|<\/?antml?[:\w]*>|\[cite(?:_start|: ?\d[^\]]*)\]|【\d+[^】]*】/g),
    examples: [["The law changed in 2024 :contentReference[oaicite:2]{index=2}.", "The law changed in 2024."], ["Source: https://example.org/a?utm_source=chatgpt.com", "Source: https://example.org/a"]],
    fine: ["Turn 0 of the search starts at the root."],
  },
  {
    id: "emoji-bullets", strength: 2, notIn: ["academic", "code"],
    why: "Emoji stand in for bullet points, one per line.", fix: "Use plain bullets, or sentences if there are only two or three points.",
    measure: (doc) => { const hits = at(doc, /^[ \t]*(?:[-*•]\s*)?(?:(?![\u00a9\u00ae\u2122#*\d])\p{Extended_Pictographic}\uFE0F?|[✓✔→➡])[ \t]+\S[^\n]{0,60}/gmu); return hits.length >= 2 ? hits : []; },
    examples: [["🚀 Launch faster\n💡 Think bigger\n✅ Ship more", "Teams launch about a week earlier with it."]],
    fine: ["Selamat ulang tahun, Bu Rina 🎂"],
  },
  {
    id: "bold-label-bullets", strength: 2,
    why: "Every bullet opens with a bold label and a colon, a default chatbot layout.", fix: "Write prose, or keep bullets only where the reader will look things up.",
    measure: (doc) => { const hits = at(doc, /^[ \t]*(?:[-*•]|\d+[.)])[ \t]+\*\*[^*\n]{2,50}(?::\*\*|\*\*:)[^\n]*/gm); return hits.length >= 3 ? hits : []; },
    examples: [["- **Speed:** it is fast\n- **Safety:** it is safe\n- **Scale:** it grows", "It answers in 40 ms, and one server was enough for 2,000 users."]],
    fine: ["- **--json**: print JSON"],
  },
  {
    id: "hashtag-pile", strength: 2, onlyIn: ["general", "content", "product"],
    why: "More than three hashtags.", fix: "Keep at most three that a reader would really follow.",
    measure: (doc) => { const hits = at(doc, /(?<=^|\s)#[\p{L}][\p{L}\d_]+/gu); return hits.length > 3 ? hits.slice(3) : []; },
    examples: [["We moved offices. #Growth #Leadership #Mindset #Success #Team", "We moved offices. #Bandung"]],
    fine: ["Fixes #12 and #15."],
  },
  {
    id: "bold-scatter", strength: 1, notIn: ["code"],
    why: "Bold is scattered through running text.", fix: "Keep bold for the one thing a skimming reader must not miss.",
    measure: (doc) => { const hits = at(doc, /(?<!^[ \t]*(?:[-*•]|\d+[.)])[ \t]+)(?<!^[ \t]*)\*\*[^*\n]{2,60}\*\*/gm); return hits.length > 2 * Math.max(1, doc.words / 200) ? hits : []; },
    examples: [["We use **clear goals** and **strong habits** to build **real trust** with every **single client** we meet.", "We call every client in the first week. **Nobody waits longer than a day.**"]],
    fine: ["Press **Save** before you close the window."],
  },
  {
    id: "same-opening", strength: 2, notIn: ["code"],
    why: "Three or more sentences in a row open with the same words.", fix: "Put the shared part once and list the rest.",
    measure: (doc) => {
      const hits = [], key = (s) => (s.text.match(/[\p{L}'’]+/gu) ?? []).slice(0, 2).join(" ").toLowerCase(); let run = [];
      for (const s of [...doc.sentences, { text: "" }]) { if (run.length && key(s) && key(s) === key(run[0])) run.push(s); else { if (run.length >= 3) hits.push({ index: run[0].index, quote: run.map((r) => r.text).join(" ") }); run = key(s).includes(" ") ? [s] : []; } }
      return hits;
    },
    examples: [["You get clear reports. You get fast answers. You get full control.", "You get a report every Monday and an answer within a day."], ["Kamu bisa atur jadwal. Kamu bisa pantau stok. Kamu bisa kirim laporan.", "Jadwal, stok, dan laporan diatur dari satu layar."]],
  },
  {
    id: "comment-label", strength: 2, onlyIn: ["code"],
    why: "A label in a decorated ruler, a habit of generated files.", fix: "Delete it, or split the file if it needs chapters. Keep it if the project does this everywhere.",
    measure: (doc) => at({ source: doc.text }, /^[^\S\n]*([=\-─━═*#~])\1{2,} ?\p{L}[^\n]*?\1{3,}[^\S\n]*$/gmu),
    examples: [["// ---------- Helpers ----------\nconst a = 1;", "// Helpers for dates, shared with the worker\nconst a = 1;"]],
    fine: ["# -*- coding: utf-8 -*-\nx = 1", "//------------------------------\n// Requirements\n//------------------------------\nconst a = 1;"],
  },
  {
    id: "comment-emoji", strength: 2, onlyIn: ["code"],
    why: "Emoji as decoration in a comment.", fix: "Write it in words, or delete it.",
    find: /(?![\u00a9\u00ae\u2122#*\d✔✘✓✗])\p{Extended_Pictographic}/gu,
    examples: [["// 🚀 Performance\nrun();", "// Runs in one pass because the list can hold a million rows\nrun();"]],
  },
  {
    id: "bold-title", strength: 2, onlyIn: ["content"],
    why: "A bold title sits on top of a post or a message. Most apps show the asterisks.", fix: "Delete it, or make it the first sentence.",
    measure: (doc) => at(doc, /^\s*\*\*[^*\n]{3,90}\*\*[^\n\p{L}]{0,6}(?=\n)/gu),
    examples: [["**Gue Resmi Berhenti Gym**\n\nBulan kedua gue cuma dateng sekali.", "Bulan kedua gue cuma dateng sekali."]],
    fine: ["**Tutup** hari Senin."],
  },
  {
    id: "emoji-line-ends", strength: 1, onlyIn: ["general", "content", "product"],
    why: "Line after line closes with an emoji.", fix: "Keep the ones the writer would use, and check older posts to see where they put them.",
    measure: (doc) => { const hits = at(doc, /[^\n]{0,60}(?![\u00a9\u00ae\u2122#*\d])\p{Extended_Pictographic}[\uFE0F\p{Emoji_Modifier}]*(?=[\s*]*(?:\n|$))/gu); return hits.length >= 2 ? hits : []; },
    examples: [["Kopinya dingin 😭\nHujannya awet 🌧️\nUdah ah 🙃", "Kopinya dingin, hujannya awet."]],
    fine: ["Selamat ulang tahun, Bu Rina 🎂"],
  },
  {
    id: "even-rhythm", strength: 1, notIn: ["code"],
    why: "Nearly all sentences are the same length.", fix: "Let the content decide: a short sentence for the point, a longer one where reasons belong together.",
    measure: (doc) => (doc.sentences.length >= 8 && spread(doc.sentences.map((s) => s.words)) < 0.32 ? [{ quote: `${doc.sentences.length} sentences of about ${Math.round(doc.sentences.reduce((a, s) => a + s.words, 0) / doc.sentences.length)} words` }] : []),
    examples: [["The team met on Monday to plan. The plan was shared with all staff. The staff gave their notes by noon. The notes were added to the plan. The plan was sent to the client. The client signed it the next day. The work began in the same week. The first part was done by Friday.", "The team met on Monday to plan. Staff sent notes by noon, we added them, and the client signed the next day. Work began that week. By Friday the first part was done."]],
  },
  {
    id: "triads", strength: 1, allow: 1,
    why: "Lists of three keep coming back.", fix: "Name the one or two that matter, or as many as there really are.",
    find: /(?<!, )(?<!\p{L})[\p{Ll}-]+, [\p{Ll}-]+,? (?:and|dan|serta) [\p{Ll}-]+/gu,
    examples: [["It is fast, simple, and secure. Teams plan, build, and ship together. You get clarity, focus, and control.", "It is fast and needs no server. Teams that used it shipped weekly."]],
    fine: ["We grow rice, corn and beans."],
  },
  {
    id: "ux-vague-error", strength: 2, onlyIn: ["ux"],
    why: "A vague error says nothing about what failed or what to do.", fix: "Name what failed, with the known cause or value, and the next step.",
    find: /\b(?:oops|ups|something went wrong|terjadi kesalahan|terjadi error|unknown error|kesalahan tidak diketahui)\b/gi,
    examples: [["Oops! Something went wrong. Please try again later.", "Couldn't upload the file: it is larger than 25 MB. Choose a smaller file."], ["Ups! Terjadi kesalahan. Silakan coba lagi nanti.", "Gagal mengunggah berkas: ukurannya melebihi batas 25 MB."]],
    fine: ["Couldn't upload the file: it is larger than 25 MB.", "Gagal menyimpan: stok tersisa 3, diminta 5."],
  },
  {
    id: "ux-generic-retry", strength: 1, onlyIn: ["ux"],
    why: "A retry nudge hides what happened and often repeats the same failure.", fix: "Say what to change or fix, or when a retry will actually work.",
    find: /\b(?:please )?try again(?: later)?\b|\bsilakan coba lagi(?: nanti)?\b|\bmohon coba lagi\b/gi,
    examples: [["Upload failed. Please try again later.", "Upload failed: the limit is 25 MB. Choose a smaller file."], ["Gagal. Silakan coba lagi nanti.", "Gagal mengunggah: batas ukuran 25 MB. Pilih berkas yang lebih kecil."]],
    fine: ["Connection lost. Retry when you are back online.", "Coba lagi setelah pukul 10.00."],
  },
  {
    id: "prompt-boilerplate", strength: 2, onlyIn: ["prompt"],
    why: "Boilerplate praise describes no task, audience or boundary.", fix: "Replace it with a role, the task, the constraints and the output contract.",
    find: /\b(?:world-class (?:ai )?(?:assistant|expert)|helpful ai assistant|comprehensive,? (?:empathetic|high-quality|engaging|accurate)|high-quality answers|provide comprehensive|it is important to (?:always )?be polite)\b|\b(?:asisten ai yang (?:luar biasa|serba bisa)|jawaban yang (?:komprehensif|berkualitas tinggi)|pastikan anda memberikan|luar biasa dan serba bisa|mohon pastikan anda)\b/gi,
    examples: [["You are a world-class, helpful AI assistant. Please ensure you provide comprehensive, high-quality answers.", "You answer billing questions for Acme from the supplied docs. Cite the page title."], ["Anda adalah asisten AI yang luar biasa dan serba bisa. Mohon pastikan Anda memberikan jawaban yang komprehensif dan berkualitas tinggi.", "Anda mengklasifikasikan tiket ke billing, teknis, pengiriman atau lainnya dan membalas hanya dengan JSON."]],
    fine: ["You are a support agent for Acme. Answer from the supplied docs."],
  },
  {
    id: "data-causal-overclaim", strength: 2, onlyIn: ["data"],
    why: "It claims a cause from numbers that only show a link.", fix: "Say what rose or fell and what else changed; claim cause only when the design can show it.",
    find: /\b(?:proving that|proves that|is the (?:key |main |primary )?driver of|directly caused|membuktikan bahwa|merupakan faktor utama|faktor utama yang mendorong|menyebabkan langsung)\b/gi,
    examples: [["Retention jumped after onboarding launched, proving that the new flow drives long-term loyalty.", "Retention rose after onboarding launched, but a campaign also ran that month, so we cannot credit onboarding alone."], ["Penjualan naik setelah diskon akhir pekan, membuktikan bahwa strategi diskon merupakan faktor utama lonjakan penjualan.", "Penjualan naik setelah diskon akhir pekan. Dua toko baru juga dibuka bulan itu, jadi sebabnya belum bisa dipastikan."]],
    fine: ["A randomised trial showed the onboarding flow raised retention by 4 points."],
  },
  {
    id: "education-generic-praise", strength: 2, onlyIn: ["education"],
    why: "Generic praise gives the student nothing to act on.", fix: "Name the evidence and one next step; keep warmth honest.",
    find: /\b(?:great job|excellent work|solid effort|very insightful|very creative|well-written|luar biasa|bagus sekali|sangat kreatif|sangat bagus|pekerjaan yang baik)\b/gi,
    examples: [["Great job! Your essay was very insightful and well-written. Solid effort.", "Paragraph 2 states the claim and cites both sources. Add a topic sentence to paragraph 3 before 14 March."], ["Luar biasa! Esaimu sangat kreatif dan bagus sekali.", "Paragraf kedua menjelaskan penyebab dengan jelas. Tambahkan satu kalimat yang mengaitkan kesimpulan ke tesis sebelum 14 Maret."]],
    fine: ["Your conclusion answers the research question and cites both sources."],
  },
  {
    id: "formal-boilerplate", strength: 2, onlyIn: ["formal"],
    why: "Formula padding delays the actual notice.", fix: "Open with the matter, the date and the action.",
    find: /\b(?:sehubungan dengan hal tersebut|bersama ini kami sampaikan bahwa|in connection with the above matter|we hereby wish to inform you|your kind attention and cooperation|mohon perhatian dan kerja samanya)\b/gi,
    examples: [["In connection with the above matter, we hereby wish to inform you that the meeting room will close on 14 December 2026.", "The meeting room will be closed on 14 December 2026 for maintenance."], ["Sehubungan dengan hal tersebut, bersama ini kami sampaikan bahwa kantor tutup pada 17 Desember.", "Kantor tutup pada 17 Desember untuk perbaikan listrik."]],
    fine: ["Kantor pelayanan tutup pada 17 sampai 19 Desember untuk perbaikan listrik."],
  },
];

// Reports a kind of word only when it is dense: at least "rate" per 100 words and at least "least" of them
export const dense = (regex, rate, least) => (doc) => { const m = [...doc.body.matchAll(regex)]; return doc.words >= 50 && m.length >= least && (m.length * 100) / doc.words >= rate ? [{ index: m[0].index, quote: [...new Set(m.map((x) => x[0].toLowerCase()))].slice(0, 12).join(", ") }] : []; };
// Colons inside sentences. Labels in lists and tables are not sentences
export const colons = (doc) => [...doc.body.matchAll(/^(?![ \t]*(?:[|>*-]|\d+[.)]|#)).*$/gm)].flatMap((l) => [...l[0].matchAll(/[^.!?\n]{0,40}\p{Ll}: \p{Ll}[^.!?\n]{0,30}/gu)].map((m) => ({ index: l.index + m.index, quote: m[0].trim() })));
const SKIP = new Set("a an the this that these those it its is are be to of in on for from with and or as by at into if we our each all any new through using now then first finally variable function method module value list array object result data here".split(" "));
const SAME = { __proto__: null, loop: /\b(?:for|while|each|map)\b/, iterate: /\b(?:for|while|each|map)\b/, check: /\bif\b/, initialize: /=/, define: /=/, declare: /=/, create: /=/, set: /=/, get: /=/, fetch: /=/, store: /=/, update: /=/, zero: /\b0\b/, increment: /\+[+=]/, add: /\+|push|append/, call: /\(/ };
const stem = (w) => w.toLowerCase().replace(/(?:ies|ing|es|ed|s|e)$/, "");
// One-line comments whose words nearly all come back in the line of code below. Doc comments and longer blocks are left alone
export function echoes(doc) {
  if (/\.(?:md|markdown|rst|txt)$/i.test(doc.file)) return []; // a # there is a heading
  const lines = doc.source.split("\n"), one = /^\s*(?:\/\/|#)(?![/!#:])\s*([A-Za-z].*?)\s*$/, hits = []; let from = 0;
  lines.forEach((l, i) => {
    const index = from, said = l.match(one)?.[1], next = lines[i + 1] ?? ""; from += l.length + 1;
    if (!said || !next.trim() || /^\s*(?:\/\/|#|\/?\*)/.test(next) || one.test(lines[i - 1] ?? "") || /[`(:]|because|since|avoid|otherwise|todo|http/i.test(said)) return;
    const all = said.match(/[A-Za-z][\w']*/g), words = all.map((w) => w.toLowerCase()).filter((w) => !SKIP.has(w)); if (all.length < 2 || all.length > 10 || !words.length) return;
    const code = new Set((next.replace(/([a-z\d])([A-Z])/g, "$1 $2").match(/[A-Za-z]+/g) ?? []).map(stem));
    if (words.filter((w) => code.has(stem(w)) || SAME[w]?.test(next)).length / words.length >= 0.75) hits.push({ index, quote: said });
  });
  return hits;
}
