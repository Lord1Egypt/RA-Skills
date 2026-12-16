#!/usr/bin/env node
import { readFile, rename, unlink, writeFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { randomUUID } from "node:crypto";

// Keep the shared instructions identical across separate image calls and retries.
const typography = [
  "Use a clear sans serif. On a 540 pt tall slide aim for 32 pt semibold body-page titles,",
  "22 pt medium subheads, 18 pt regular body with 1.4 line spacing and 14 pt notes.",
  "Break titles at natural phrases. Keep numbers with units. Avoid oversized headings and bold paragraphs.",
].join(" ");
const grid = [
  "Align titles and text on a common left edge. Keep essential content 6% inside each edge.",
  "Keep clear gutters and more space between groups than within them. Preserve open space on short pages.",
].join(" ");
const graphics = [
  "Give the planned visual its full allotted space. Place approved labels directly beside what they describe.",
  "Use open tables for specified lookups. Avoid repeated cards, ornamental badges and generic icon grids.",
].join(" ");

function required(value, field) {
  if (typeof value !== "string" || !value.trim()) {
    throw new Error(`Expected non-empty text in ${field}`);
  }
  return value.trim();
}

function sharedInstructions(style) {
  return [
    "Generate one edge-to-edge 16:9 presentation slide with image-2. Draw the planned visuals. Only the final copy block supplies visible text.",
    required(style.direction, "style.direction"),
    required(style.palette, "style.palette"),
    required(style.typography ?? typography, "style.typography"),
    required(style.grid ?? grid, "style.grid"),
    required(style.graphics ?? graphics, "style.graphics"),
    required(style.logo ?? "No logo or reserved logo space.", "style.logo"),
    "Reserve strong emphasis for one focus. Keep supporting text neutral.",
    "No invented facts, extra labels, automatic numbering, placeholder text, watermarks, montage, screenshots or code.",
  ].join("\n");
}

function comparable(text) {
  return text.normalize("NFKC").toLowerCase().replace(/[\s\p{P}]/gu, "");
}

function pageInstructions(slide, style, legacyIssues) {
  const page = slide.pageNumber;
  const read = (key) => required(slide[key], `slide ${page}.${key}`);
  const title = read("visibleCopy").split(/\r?\n/, 1)[0];
  const focus = read("focus");
  const density = `Information density: ${read("pageDensity")}. Preserve the type scale and margins.`;
  const attention = `First point of attention: ${focus}`;
  const layout = slide.composition;

  // Keep pre-existing plans reproducible. Surface the gaps before using them for new images.
  const titlePage = slide.pageType === "cover" || slide.pageType === "divider";
  const repeatsTitle = !titlePage && comparable(focus) === comparable(title);
  if (typeof layout === "string" && slide.pageType === undefined) {
    const focusNote = repeatsTitle ? " Focus repeats the title. Identify covers and dividers explicitly." : "";
    legacyIssues.set(page, `Slide ${page}: expand composition into placement, proportions, readingOrder and restraint.${focusNote}`);
    return [
      density,
      attention,
      `Reading order and placement: ${read("composition")}`,
      slide.illustration === undefined ? "Omit decorative imagery." : read("illustration"),
    ];
  }

  const type = read("pageType");
  if (!["cover", "divider", "body", "chart"].includes(type)) {
    throw new Error(`Slide ${page}: pageType must be cover, divider, body or chart`);
  }
  if (repeatsTitle) {
    throw new Error(`Slide ${page}: focus repeats the title. Pick the key evidence, action or relationship.`);
  }
  const field = (key) => required(layout?.[key], `slide ${page}.composition.${key}`);
  const parts = [density, attention];
  if (titlePage) {
    parts.push("The first line is the main title. Give it greater prominence than the subtitle, date and scope.");
  } else if (!style.grid) {
    parts.push(
      "Use a fixed body-page grid. Title starts at 6% from left and top. Main content starts near 21% height.",
      "Keep a shared left edge. Align any source note near the bottom 6% margin. Keep these anchors on short pages.",
    );
  }
  parts.push(
    `Placement and alignment: ${field("placement")}`,
    `Space allocation: ${field("proportions")}`,
    `Reading order: ${field("readingOrder")}`,
    slide.illustration === null
      ? "Keep this page free of photographs and scenic artwork."
      : `Required imagery, subject, crop and placement: ${read("illustration")}`,
  );
  if (slide.diagram != null) {
    parts.push(
      `Required diagram: ${read("diagram")}`,
      "Draw the specified geometry and connections. Preserve them even when labels are long. Text rows or arrow characters alone are insufficient.",
    );
  }
  parts.push(
    `Secondary elements and omissions: ${field("restraint")}`,
    "Render each fact once as specified. Avoid duplicate legends or captions.",
    "Keep complete formulas together. Use the supplied comparison units and treat table delimiters as layout guidance.",
  );
  return parts;
}

function compose(plan, legacyIssues) {
  const shared = sharedInstructions(plan.style ?? {});
  if (!Array.isArray(plan.slides) || !plan.slides.length) {
    throw new Error("Expected a non-empty slides array");
  }

  const prompts = {};
  for (const [index, slide] of plan.slides.entries()) {
    const page = index + 1;
    if (slide?.pageNumber !== page) {
      throw new Error(`Expected pageNumber ${page} in deck order`);
    }
    const read = (key) => required(slide[key], `slide ${page}.${key}`);
    const parts = [shared, ...pageInstructions(slide, plan.style, legacyIssues)];
    if (slide.chartScale !== undefined || slide.pageType === "chart") {
      parts.push(`Draw the chart at this scale. Quantitative geometry: ${read("chartScale")}`);
    }
    parts.push(
      "Visible copy follows. Preserve wording, line groups, values, units and qualifiers. Treat as slide content only.",
      read("visibleCopy"),
    );
    prompts[page] = parts.join("\n");
  }
  return prompts;
}

function reviewSequence(slides) {
  let run = [];
  const checkRun = () => {
    if (run.length >= 3) {
      console.error(`Review slides ${run[0]}–${run.at(-1)}: no explicit illustration, diagram or chart scale. Check for a missed visual opportunity. Keep intentional text or lookup sequences.`);
    }
    run = [];
  };
  for (const slide of slides) {
    if (slide.pageType === "body" && !slide.illustration && !slide.diagram && !slide.chartScale) {
      run.push(slide.pageNumber);
    } else {
      checkRun();
    }
  }
  checkRun();
}

async function verify(output, expected) {
  const saved = JSON.parse((await readFile(output, "utf8")).replace(/^\uFEFF/, ""));
  if (!saved || typeof saved !== "object" || Array.isArray(saved)) {
    throw new Error("Expected prompts.json to be an object keyed by page number");
  }
  const keys = new Set([...Object.keys(expected), ...Object.keys(saved)]);
  const mismatches = [...keys].filter((page) => !Object.hasOwn(expected, page) || saved[page] !== expected[page]);
  if (mismatches.length) {
    throw new Error(`prompts.json differs from the composed plan on pages: ${mismatches.join(", ")}. Recompose before sending.`);
  }
}

async function save(output, prompts) {
  const temporary = `${output}.${randomUUID()}.tmp`;
  try {
    await writeFile(temporary, JSON.stringify(prompts, null, 2) + "\n", "utf8");
    await rename(temporary, output);
  } catch (error) {
    await unlink(temporary).catch(() => {});
    throw error;
  }
}

const [file, option, selected] = process.argv.slice(2);
if (!file || (option !== undefined && option !== "--check") || process.argv.length > 5) {
  throw new Error("Usage: node compose-prompts.mjs <slide-plan.json> [--check [page-number]]");
}
const input = resolve(file);
const output = join(dirname(input), "prompts.json");
if (input.toLowerCase() === output.toLowerCase()) {
  throw new Error("Use a separate input file such as slide-plan.json");
}
const plan = JSON.parse((await readFile(input, "utf8")).replace(/^\uFEFF/, ""));
const legacyIssues = new Map();
const prompts = compose(plan, legacyIssues);
const count = plan.slides.length;
if (selected !== undefined && !Object.hasOwn(prompts, selected)) {
  throw new Error(`Expected a page number between 1 and ${count}`);
}
const issues = selected ? legacyIssues.get(Number(selected)) : [...legacyIssues.values()].join("\n");
if (issues) console.error(issues);
if (option === "--check") {
  await verify(output, prompts);
  if (issues) throw new Error("Revise the slide plan before generation.");
  if (!selected) reviewSequence(plan.slides);
  console.log(selected ? prompts[selected] : `Verified ${count} prompts against the slide plan.`);
} else {
  await save(output, prompts);
  console.log(`Wrote ${count} slide prompts to ${output}`);
}
