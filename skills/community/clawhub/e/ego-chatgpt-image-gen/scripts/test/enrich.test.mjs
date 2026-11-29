import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { DOMAINS, domainIds } from "../lib/domains.mjs";
import {
  IMAGE_PREFIX,
  MAX_WORDS,
  MIN_WORDS,
  assemblePrompt,
  enrich,
  wordCount,
} from "../lib/pure.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const references = path.resolve(here, "../../references");
const ORDER = ["Subject:", "Composition:", "Environment:", "Light:", "Details:", "Style:", "Palette:", "Constraints:"];

function assertOrder(prompt) {
  let cursor = -1;
  for (const label of ORDER) {
    const at = prompt.indexOf(label);
    assert.ok(at > cursor, label);
    cursor = at;
  }
}

test("every shipped domain has a reference except the universal engine", () => {
  for (const id of domainIds()) {
    if (id === "general") {
      assert.equal(fs.existsSync(path.join(references, "general.md")), false);
      continue;
    }
    const file = path.join(references, `${id}.md`);
    const text = fs.readFileSync(file, "utf8");
    assert.match(text, /codex-imagegen 1\.0\.4/);
    assert.equal(DOMAINS[id].id, id);
    assert.equal(Object.keys(DOMAINS[id].axes).length, 6);
  }
  assert.match(fs.readFileSync(path.join(references, "_template.md"), "utf8"), /六轴要点/);
});

test("a short idea expands inside 60 to 120 English words and keeps section order", () => {
  for (const id of domainIds()) {
    const result = enrich({ idea: "a ceramic cup", domain: id === "general" ? "" : id });
    assert.equal(result.ok, true, id);
    assert.equal(result.domain, id);
    if (id === "diagram") {
      assert.equal(result.generate, false);
      assert.equal(result.prompt, "");
      assert.equal(result.message, "");
      assert.match(result.svg_notes, /SVG/);
      continue;
    }
    assert.equal(result.generate, true);
    assert.ok(result.words >= MIN_WORDS && result.words <= MAX_WORDS, `${id} ${result.words}`);
    assert.equal(wordCount(result.prompt), result.words);
    assert.match(result.prompt, /Subject: a ceramic cup\./);
    assert.match(result.message, new RegExp(`^${IMAGE_PREFIX}`));
    assert.match(result.message, /a ceramic cup/);
    assertOrder(result.prompt);
  }
});

test("user subject, style, and palette are kept and domain defaults are not substituted", () => {
  const result = enrich({
    idea: "雨夜东京的骑手",
    domain: "editorial-illustration",
    style: "risograph print",
    palette: "olive and cream",
    aspect: "9:16",
    constraints: ["keep the bell"],
  });
  assert.equal(result.ok, true);
  assert.match(result.prompt, /Subject: 雨夜东京的骑手\./);
  assert.match(result.prompt, /Style: risograph print\./);
  assert.match(result.prompt, /Palette: olive and cream\./);
  assert.match(result.prompt, /Frame 9:16\./);
  assert.match(result.prompt, /keep the bell/);
  assert.doesNotMatch(result.prompt, /flat medium/);
  assert.doesNotMatch(result.prompt, /deep field/);
  assert.doesNotMatch(result.prompt, /Frame 16:9/);
  assert.ok(result.words >= MIN_WORDS && result.words <= MAX_WORDS);
});

test("domain keywords pick a file and an explicit domain wins", () => {
  assert.equal(enrich({ idea: "a refund flowchart" }).domain, "diagram");
  assert.equal(enrich({ idea: "发布流程图" }).generate, false);
  assert.equal(enrich({ idea: "a timeline of refunds", domain: "photo" }).domain, "photo");
  assert.equal(enrich({ idea: "a timeline of refunds", domain: "photo" }).generate, true);
  assert.equal(enrich({ idea: "food photography of ramen" }).domain, "food-photography");
  assert.equal(enrich({ idea: "product photo of a speaker" }).domain, "product-shot");
  assert.equal(enrich({ idea: "a landing page for a radio" }).domain, "ui-mockup");
  assert.equal(enrich({ idea: "a children's book about a fox" }).domain, "children-book-illustration");
  assert.equal(enrich({ idea: "editorial illustration of a server" }).domain, "editorial-illustration");
  assert.equal(enrich({ idea: "室内阅读室" }).domain, "architecture-interior");
  assert.equal(enrich({ idea: "a flat logo of a paper bird" }).domain, "logo");
  assert.equal(enrich({ idea: "night photography of a rider" }).domain, "photo");
  assert.equal(enrich({ idea: "a red bicycle" }).domain, "general");
  assert.match(enrich({ idea: "a flat logo of a paper bird" }).directions, /SVG/);
});

test("ui mockups allow short labels and other domains forbid in-image text", () => {
  const ui = enrich({ idea: "a podcast landing page", domain: "ui-mockup" });
  assert.match(ui.prompt, /Short interface labels are allowed/);
  assert.doesNotMatch(ui.prompt, /No text, no letters/);
  const photo = enrich({ idea: "a rider", domain: "photo" });
  assert.match(photo.prompt, /No text, no letters, and no words/);
});

test("bad enrichment input fails before a prompt is invented", () => {
  assert.equal(enrich({}).code, "missing-idea");
  assert.equal(enrich({ idea: "   " }).code, "missing-idea");
  assert.equal(enrich({ idea: "cup", domain: "nope" }).code, "unknown-domain");
  assert.equal(enrich({ idea: "cup", aspect: "wide" }).code, "bad-aspect");
  assert.equal(enrich({ idea: "cup", style: "x".repeat(81) }).code, "bad-input");
  assert.equal(enrich({ idea: "x".repeat(241) }).code, "bad-input");
  assert.equal(enrich({
    idea: "cup",
    constraints: ["a", "b", "c", "d", "e"],
  }).code, "too-many-constraints");
});

test("the fitter reports prompts that cannot land in range", () => {
  const tiny = {
    defaultStyle: "flat",
    defaultPalette: "ink",
    defaultFrame: "Frame 1:1.",
    composition: "x",
    environment: "y",
    light: "z",
    details: "w",
    constraint: "No text.",
  };
  const short = assemblePrompt({
    idea: "cup",
    domain: tiny,
    style: "",
    palette: "",
    aspect: "",
    constraints: [],
  });
  assert.equal(short.ok, false);
  assert.equal(short.code, "prompt-length");
  const long = assemblePrompt({
    idea: "cup",
    domain: { ...tiny, constraint: "No text. ".repeat(80) },
    style: "",
    palette: "",
    aspect: "",
    constraints: [],
  });
  assert.equal(long.ok, false);
  assert.equal(long.code, "prompt-too-long");
  assert.ok(long.words > MAX_WORDS);
});
