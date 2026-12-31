#!/usr/bin/env node
import { readFileSync } from "node:fs";
import { parseArgs } from "node:util";
import { BLACK, FAMILIES, LARGE, MONTHS, MOODS, TEXT, WHITE, closeness, contrast, css, cut, grounds, label, library, link, pick, place, ratio, readHex, readable } from "./wada.mjs";

const HELP = `Find color combinations in Sanzo Wada's Haishoku Sokan.

node pick.mjs --near "#0E7C66"          what goes with a brand color, with that color in the closest paint's place
node pick.mjs --mood calm,light         by mood: ${Object.keys(MOODS).join(", ")}
node pick.mjs --family green            with a green in it: ${FAMILIES.join(", ")}
node pick.mjs --month july              the six cards for a month
node pick.mjs --with lilac              combinations with a color from the book
node pick.mjs --show four-color-2       one combination in full, with CSS (also by its number in the modern book: --show 242)
                                        add --near "#0E7C66" to see it with your own color in place

Any of these can be combined, and narrowed down:
  --colors 3      how many colors, 2 to 7 (8 on one plate)
  --text          only where two of its own colors are readable on each other (4.5:1)
  --limit 8       how many to show
  --seed 12       repeat an earlier draw
  --json          the same as JSON`;

const stop = message => {
  console.error(message);
  process.exit(1);
};

const read = name => readFileSync(new URL(`../references/${name}.csv`, import.meta.url), "utf8");
const book = library(read("colors"), read("combinations"));

function options() {
  try {
    return parseArgs({
      options: {
        near: { type: "string" },
        mood: { type: "string" },
        month: { type: "string" },
        with: { type: "string", multiple: true },
        family: { type: "string" },
        colors: { type: "string" },
        text: { type: "boolean" },
        limit: { type: "string", default: "8" },
        seed: { type: "string" },
        show: { type: "string" },
        json: { type: "boolean" },
        help: { type: "boolean" },
      },
    }).values;
  } catch (error) {
    return stop(`${error.message}\n\n${HELP}`);
  }
}

function whole(text, name, low, high) {
  const value = Number(text);
  return Number.isInteger(value) && value >= low && value <= high ? value : stop(`--${name} takes a whole number from ${low} to ${high}, not "${text}".`);
}

function color(text) {
  const wanted = text.trim().toLowerCase();
  const found = book.colors.filter(c => [c.id, c.english.toLowerCase(), c.japanese, c.reading].includes(wanted));
  if (found.length === 1) return found[0].id;
  if (found.length > 1) return stop(`"${text}" is the name of two colors. Use one of: ${found.map(c => `${c.id} (${c.japanese}, ${c.hex})`).join(", ")}.`);
  const alike = book.colors.filter(c => c.id.includes(wanted.replaceAll(" ", "-"))).map(c => c.id);
  return stop(`The book has no color called "${text}".${alike.length ? ` Did you mean ${alike.join(", ")}?` : " All names are in references/colors.csv."}`);
}

function monthNumber(text) {
  const at = MONTHS.findIndex(name => name.toLowerCase().startsWith(text.trim().toLowerCase()) && text.trim().length >= 3);
  return at >= 0 ? at + 1 : whole(text, "month", 1, 12);
}

function moodNames(text) {
  const names = text.split(",").map(name => name.trim().toLowerCase()).filter(Boolean);
  const unknown = names.filter(name => !(name in MOODS));
  return unknown.length ? stop(`Unknown mood: ${unknown.join(", ")}. Choose from ${Object.keys(MOODS).join(", ")}.`) : names;
}

function familyName(text) {
  const name = text.trim().toLowerCase();
  return FAMILIES.includes(name) ? name : stop(`Unknown family: ${text}. Choose from ${FAMILIES.join(", ")}.`);
}

function find(text) {
  const wanted = text.trim().toLowerCase().replaceAll(" ", "-");
  return book.combinations.find(c => c.id === wanted || String(c.number) === wanted) ?? stop(`There is no combination "${text}". Use an id such as four-color-2 or card-38, or a number from 1 to 348.`);
}

const pairText = ({ colors: [a, b], ratio: value }) => `${a.name} and ${b.name} ${ratio(value)}`;
const asData = pair => ({ colors: pair.colors.map(k => k.hex), ratio: cut(pair.ratio), added: pair.added });

function pairsOf(combination) {
  const all = readable(combination, LARGE);
  return { text: all.filter(p => p.ratio >= TEXT), large: all.filter(p => p.ratio < TEXT) };
}
const title = c => `${c.id}${c.number ? ` (no. ${c.number} in the modern book)` : c.month ? ` (${MONTHS[c.month - 1]})` : ""}`;

function plain(c) {
  const { text, large } = pairsOf(c);
  return {
    id: c.id,
    label: label(c),
    modern_number: c.number,
    month: c.month,
    url: link(c),
    colors: c.colors.map(k => ({ id: k.id, english: k.english, japanese: k.japanese, hex: k.hex, place: k.place, share: k.share, ...(c.stand ? { use: k.brand ?? k.hex } : {}) })),
    ...(c.stand ? { your_color_replaces: c.stand.id, distance: Number(c.distance.toFixed(1)) } : {}),
    moods: Object.fromEntries(Object.entries(c.moods).map(([mood, value]) => [mood, Math.round(value * 100)])),
    readable: text.map(asData),
    large_text_only: large.map(asData),
  };
}

function lines(c, moods) {
  const { text, large } = pairsOf(c);
  const own = text.filter(p => !p.added);
  const added = text.filter(p => p.added);
  const yours = text.some(p => p.yours) ? [] : large.filter(p => p.yours);
  return [
    `${title(c)} ${link(c)}`,
    `  ${c.colors.map(k => `${k.brand ? `your ${k.brand} in place of ${k.english}` : `${k.english} ${k.hex}`}${k.share ? ` ${k.share}%` : ""}`).join(", ")}`,
    ...(moods.length ? [`  ${moods.map(mood => `${mood} ${Math.round(c.moods[mood] * 100)} of 100`).join(", ")}`] : []),
    `  readable: ${own.length ? own.slice(0, 4).map(pairText).join(", ") : "no two of its own colors"}`,
    ...(own.length || !added.length ? [] : [`  with White ${WHITE} or Black ${BLACK} added: ${added.slice(0, 4).map(pairText).join(", ")}`]),
    ...(yours.length ? [`  only for large text and icons: ${yours.slice(0, 3).map(pairText).join(", ")}`] : []),
  ].join("\n");
}

const onColor = some => some.map(k => `${k.name} ${ratio(k.ratio)}`).join(", ");

function full(c) {
  const all = grounds(c);
  return [
    `${label(c)}${c.number ? `, no. ${c.number} in A Dictionary of Color Combinations` : ""}`,
    link(c),
    "",
    ...c.colors.map(k => `- ${k.place ? `${k.place}: ` : ""}${k.brand ? `your ${k.brand} in place of ` : ""}${k.english} ${k.japanese} (${k.reading}) ${k.hex} oklch(${k.oklch})${k.share ? `, ${k.share}% of the strip` : ""}`),
    "",
    "What is readable on each color (normal text needs 4.5:1, large text and icons 3:1):",
    ...all.map(({ color, text, large }) => `- on ${color.brand ? "your color" : color.english}: ${[text.length && onColor(text), large.length && `only large ${onColor(large)}`].filter(Boolean).join("; ") || "nothing"}`),
    ...(all.some(g => [...g.text, ...g.large].some(k => !k.added)) ? [] : ["Its own colors are not readable on each other, not even as large text."]),
    `White ${WHITE} and Black ${BLACK} come from the same book and may be added.`,
    ...(all.some(g => g.text.length) ? [] : ["Normal text is readable on none of them. Use them for large shapes, and set text beside them."]),
    "",
    css(c),
  ].join("\n");
}

function summary(total, shown, { near, moods, seed, ranked }) {
  if (!total) return "Nothing fits. Take one condition away.";
  const first = moods.length ? `, the most ${moods.join(" and ")} first` : near ? ", the closest paint first" : "";
  const drawn = `${shown} shown at random. Run it again for others, or repeat these with --seed ${seed}`;
  return [
    `${total} ${total === 1 ? "fits" : "fit"}${ranked && total > 1 ? first : ""}${shown === total ? "" : `, ${ranked ? `${shown} shown` : drawn}`}.`,
    ...(near ? ["Contrast is computed with your color in its place."] : []),
    ...(moods.length ? [`On the mood scale, 100 is the most ${moods.join(" or ")} in the book.`] : []),
  ].join(" ");
}

const given = options();
const near = given.near ? readHex(given.near) ?? stop(`--near takes a hex value such as "#0E7C66", not "${given.near}". For a color from the book use --with.`) : null;
if (given.help || !["near", "mood", "family", "month", "with", "show", "colors", "text"].some(name => given[name])) {
  console.log(HELP);
} else if (given.show) {
  const found = near ? place(find(given.show), near) : find(given.show);
  console.log(given.json ? JSON.stringify(plain(found), null, 1) : full(found));
} else {
  const moods = given.mood ? moodNames(given.mood) : [];
  const seed = given.seed ? whole(given.seed, "seed", 1, 9999) : 1 + Math.floor(Math.random() * 9999);
  const limit = whole(given.limit, "limit", 1, 436);
  const { total, results, closest, ranked } = pick(book, {
    near,
    has: (given.with ?? []).map(color),
    family: given.family ? familyName(given.family) : null,
    count: given.colors ? whole(given.colors, "colors", 2, 8) : null,
    month: given.month ? monthNumber(given.month) : null,
    moods,
    text: given.text,
    limit,
    seed,
  });
  if (given.json) {
    console.log(JSON.stringify({ total, seed: ranked ? undefined : seed, closest: closest?.map(c => ({ id: c.color.id, hex: c.color.hex, distance: Number(c.distance.toFixed(1)) })), results: results.map(plain) }, null, 1));
  } else {
    console.log(
      [
        ...(closest ? [`Closest paints in the book to ${near}:`, ...closest.map(({ color: k, distance }) => `- ${k.english} ${k.japanese} ${k.hex}, ${closeness(distance)} (${distance.toFixed(1)} ΔE)`), "", `Your color and White ${WHITE}: ${ratio(contrast(near, WHITE))}. Your color and Black ${BLACK}: ${ratio(contrast(near, BLACK))}.`, ""] : []),
        summary(total, results.length, { near, moods, seed, ranked }),
        ...results.map(c => `\n${lines(c, moods)}`),
        ...(near && total ? ["", `One of them in full, with your color in place: node scripts/pick.mjs --show ${results[0].id} --near "${near}"`] : []),
      ].join("\n"),
    );
  }
}
