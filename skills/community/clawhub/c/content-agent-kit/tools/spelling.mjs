#!/usr/bin/env node
// Pattern-based spelling and mechanics checker for English and Indonesian text.
//   node tools/spelling.mjs <file...> [--json]
// It has no full dictionary. Pattern hits are deterministic and conservative; a clean result is not proofreading.
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const pairs = (raw) => raw.trim().split(/\s+/).map((entry) => entry.split(":")).filter(([a, b]) => a && b);
const BAKU = Object.fromEntries(pairs(`
  analisa:analisis resiko:risiko beresiko:berisiko aktifitas:aktivitas efektifitas:efektivitas
  kreatifitas:kreativitas produktifitas:produktivitas praktek:praktik ijin:izin sekedar:sekadar
  jaman:zaman obyek:objek subyek:subjek kwalitas:kualitas sistim:sistem apotik:apotek nasehat:nasihat
  merubah:mengubah dirubah:diubah antri:antre hutang:utang karir:karier kadaluarsa:kedaluwarsa
  detil:detail propinsi:provinsi nopember:November respon:respons cabe:cabai hakekat:hakikat
  trampil:terampil diagnosa:diagnosis difinisi:definisi metoda:metode milyar:miliar milyard:miliar
  tehnik:teknik tehnologi:teknologi jadual:jadwal rejeki:rezeki standarisasi:standardisasi
  mempengaruhi:memengaruhi mensukseskan:menyukseskan mentaati:menaati mempopulerkan:memopulerkan
  memperoduksi:memproduksi menghimbau:mengimbau komplit:komplet konkrit:konkret personil:personel
  kwitansi:kuitansi frekwensi:frekuensi managemen:manajemen prosentase:persentase sekertaris:sekretaris
  pebruari:Februari berfikir:berpikir pemikirin:pemikiran difikirkan:dipikirkan
`));
const ENGLISH = Object.fromEntries(pairs(`
  recieve:receive seperate:separate definately:definitely occured:occurred occurence:occurrence
  accomodate:accommodate acheive:achieve begining:beginning beleive:believe enviroment:environment
  goverment:government independant:independent neccessary:necessary priviledge:privilege
  publically:publicly recomend:recommend succesful:successful successfull:successful
  transfered:transferred untill:until wich:which teh:the informations:information researches:research
  softwares:software advices:advice feedbacks:feedback equipments:equipment maintainance:maintenance
  interoperabilty:interoperability blockhain:blockchain productivy:productivity
`).map(([wrong, right]) => [wrong, right === "a|lot" ? "a lot" : right]));
const PLACES = "mana|sini|situ|sana|atas|bawah|dalam|luar|depan|belakang|samping|antara|tengah|rumah|kantor|laptop|layar|komentar|Indonesia|Jakarta|tempat|negara|dunia|internet|akhir|awal|pojok|tahun|bulan|titik|halaman|slide|bagian|folder|repo|mata|tangan|jalan|kota|desa|sekolah|pasar|bursa|feed|LinkedIn";
const POLA = [
  ["split_preposition", new RegExp(`\\b(di|ke)(${PLACES})\\b(?!kan|i\\b)`, "g"), (m) => `${m[1]} ${m[2]}`],
  ["join_di_prefix", /\bdi (buat|pakai|lihat|baca|tulis|render|ambil|kirim|simpan|bagikan|hitung|ukur|jual|beli|kerjakan|gunakan|sebut|sebutkan|jelaskan|ubah|hapus|terbitkan|cek|uji|bandingkan|temukan|terapkan|larang|lakukan)\b/gi, (m) => `di${m[1]}`],
  ["split_pun", /\b(apa|siapa|kapan|mana|berapa|satu|saya|gue|kami|itu)pun\b/gi, (m) => `${m[1]} pun`],
  ["two_words", /\b(kerjasama|terimakasih|tanggungjawab|orangtua|dimana|kemana|darimana|disamping itu)\b/gi, (m) => ({ kerjasama: "kerja sama", terimakasih: "terima kasih", tanggungjawab: "tanggung jawab", orangtua: "orang tua", dimana: "di mana", kemana: "ke mana", darimana: "dari mana", "disamping itu": "di samping itu" })[m[1].toLowerCase()] || m[1]],
  ["one_word", /\b(antar negara|antar kota|antar rumah|non teknis|non profit|pasca panen|multi bahasa|sub bagian|wira usaha)\b/gi, (m) => m[1].replace(/ /g, "")],
  ["rupiah_spacing", /\bRp\.? (\d)/g, (m) => `Rp${m[1]}`],
  ["percent_spacing", /\b(\d+(?:[.,]\d+)?) %/g, (m) => `${m[1]}%`],
  ["repeated_word", /\b(\p{L}{2,}) \1\b/giu, (m) => m[1]],
  ["space_before_punctuation", /\p{L} [,;?!](?=\s|$)/gu, () => "remove the space"],
  ["double_space", /\S {2,}(?=\S)/g, () => "use one space"],
  ["a_before_vowel", /\ba (?=(?:apple|agent|algorithm|analyst|answer|audit|electronic|error|example|expert|hour|idea|image|important|industry|interesting|issue|online|open|option|outdated|MRI|EHR|EU)\b)\w+/g, (m) => m[0].replace(/^(a) /, "$1n ")],
  ["discuss_about", /\bdiscuss(ed|ing|es)? about\b/gi, (m) => `discuss${m[1] || ""}`],
];
const REPEAT_ALLOWED = new Set(["masing", "tiba", "kadang", "that", "had", "hati", "rata", "sama", "satu", "lain", "macam", "jalan"]);
const ENGLISH_FALSE_FRIENDS = new Set(["teh"]);

export function checkSpelling(source) {
  const raw = String(source ?? "").replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
  const text = raw
    .replace(/```[\s\S]*?```/g, (block) => block.replace(/[^\n]/g, " "))
    .replace(/`[^`\n]*`/g, "\u0001")
    .replace(/<(script|style)[\s\S]*?<\/\1>/gi, (block) => block.replace(/[^\n]/g, " "))
    .replace(/<!--[\s\S]*?-->/g, (block) => block.replace(/[^\n]/g, " "))
    .replace(/<[^>]+>/g, "\u0002")
    .replace(/&[a-z]+;/gi, "\u0001")
    .replace(/https?:\/\/\S+/g, "\u0001")
    .replace(/\]\([^)]*\)/g, "]");
  const findings = [];
  const lines = text.split("\n");
  lines.forEach((line, index) => {
    const skipSpacing = /[|]/.test(line);
    const add = (rule, found, suggestion) => findings.push({ line: index + 1, rule, found: found.trim(), suggestion });
    for (const word of line.matchAll(/[\p{L}]+/gu)) {
      const lower = word[0].toLowerCase();
      const right = (Object.hasOwn(BAKU, lower) && BAKU[lower]) || (!ENGLISH_FALSE_FRIENDS.has(lower) && Object.hasOwn(ENGLISH, lower) && ENGLISH[lower]);
      if (right && right.toLowerCase() !== lower && line[word.index - 1] !== "#") add("spelling", word[0], right);
    }
    for (const [rule, regex, fix] of POLA) {
      if (skipSpacing && /space/.test(rule)) continue;
      for (const match of line.matchAll(regex)) {
        if (rule === "split_preposition" && match[0].toLowerCase() === "keluar") continue;
        if (rule === "repeated_word" && (REPEAT_ALLOWED.has(match[1].toLowerCase()) || /<br|\n/.test(match[0]))) continue;
        if (rule === "double_space" && /^\s*([-*|\d]|$)/.test(line)) continue;
        add(rule, match[0], fix(match));
      }
    }
  });
  const hashtags = [...new Set([...text.matchAll(/(?:^|\s)#([\p{L}\d_]*\p{L}[\p{L}\d_]*)/gu)].map((match) => match[1]))].map((tag) => ({
    tag,
    words: tag.replace(/([\p{Ll}\d])(\p{Lu})/gu, "$1 $2").replace(/(\p{Lu})(\p{Lu}\p{Ll})/gu, "$1 $2"),
  }));
  for (const tag of hashtags) {
    for (const word of tag.words.toLowerCase().split(" ")) {
      const right = (!ENGLISH_FALSE_FRIENDS.has(word) && Object.hasOwn(ENGLISH, word) && ENGLISH[word]) || (Object.hasOwn(BAKU, word) && BAKU[word]);
      if (right) findings.push({ line: 0, rule: "hashtag_spelling", found: `#${tag.tag}`, suggestion: right });
    }
  }
  return { findings, hashtags };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  const json = args.includes("--json");
  const files = args.filter((arg) => !arg.startsWith("--"));
  if (!files.length) {
    console.error("Usage: node tools/spelling.mjs <file...> [--json]");
    process.exit(1);
  }
  let foundAny = false;
  const results = [];
  for (const file of files) {
    const result = checkSpelling(readFileSync(file, "utf8"));
    foundAny ||= result.findings.length > 0;
    results.push({ file, ...result });
    if (!json) {
      console.log(`${result.findings.length ? `${result.findings.length} finding${result.findings.length === 1 ? "" : "s"}` : "ok"} ${file}`);
      for (const finding of result.findings) console.log(`  ${finding.line ? `line ${finding.line}, ` : ""}${finding.rule}: "${finding.found}" -> ${finding.suggestion}`);
      if (result.hashtags.length) console.log(`  Hashtag words: ${result.hashtags.map((tag) => tag.words).join(" | ")}`);
    }
  }
  if (json) console.log(JSON.stringify(results.length === 1 ? results[0] : results, null, 2));
  process.exitCode = foundAny ? 2 : 0;
}
