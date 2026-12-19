#!/usr/bin/env node
/**
 * openclaw-skill/scripts/validate-skill.mjs
 *
 * Validates SKILL.md against the ClawHub frontmatter spec before
 * submission. Lint-style — fails fast with a clear message; doesn't
 * try to be comprehensive (ClawHub's server runs the canonical check
 * at publish time).
 *
 * Run via:
 *   node openclaw-skill/scripts/validate-skill.mjs
 *
 * Exits 0 on success, 1 on validation failure.
 *
 * Reference: docs.openclaw.ai/tools/skills + openclaw/clawhub/docs/skill-format.md
 */

import { readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const SKILL_PATH = resolve(__dirname, "..", "SKILL.md");

const errors = [];
const warn = (msg) => console.warn("[warn]", msg);
const fail = (msg) => errors.push(msg);

let raw;
try {
  raw = readFileSync(SKILL_PATH, "utf8");
} catch (err) {
  console.error(`[fatal] Could not read ${SKILL_PATH}:`, err.message);
  process.exit(1);
}

// Extract YAML frontmatter (between the first two `---` lines).
const fmMatch = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
if (!fmMatch) {
  fail("SKILL.md is missing YAML frontmatter (must start with `---` ... `---`).");
} else {
  const fm = fmMatch[1];
  const body = fmMatch[2];

  // Parse with a minimal hand-rolled reader. Top-level keys sit at
  // column 0 and are single-line `key: value` pairs, EXCEPT `metadata`,
  // which OpenClaw reads as a JSON5 flow object spread over the indented
  // lines below it (docs.openclaw.ai/tools/skills). We collect those
  // indented lines and parse them with JSON.parse, which accepts the
  // strict subset OpenClaw's own example uses: quoted keys, no trailing
  // commas, no comments. Anything looser fails here on purpose.
  const fields = {};
  const blocks = {};
  let inBlock = null;
  for (const line of fm.split(/\r?\n/)) {
    const stripped = line.replace(/^\s+/, "");
    if (stripped === "" || stripped.startsWith("#")) continue;

    if (inBlock && /^\s/.test(line)) {
      blocks[inBlock].push(line);
      continue;
    }
    inBlock = null;

    const kv = line.match(/^([a-zA-Z_][\w.-]*)\s*:\s*(.*)$/);
    if (!kv) continue;
    const [, key, value] = kv;
    if (value === "") {
      blocks[key] = [];
      inBlock = key;
      fields[key] = null;
    } else {
      fields[key] = value.trim().replace(/^["']|["']$/g, "");
    }
  }

  // Required fields per ClawHub skill-format spec.
  if (!fields.name) fail("frontmatter is missing required field `name`.");
  else if (!/^[a-z][a-z0-9-]*$/.test(fields.name)) {
    fail(`frontmatter \`name\` must be lowercase + hyphens (got "${fields.name}").`);
  }

  if (!fields.description) fail("frontmatter is missing required field `description`.");
  else if (fields.description.length < 20) {
    warn(`frontmatter \`description\` is very short (${fields.description.length} chars); aim for ≥ 50 for vector-search ranking.`);
  } else if (fields.description.length > 500) {
    warn(`frontmatter \`description\` is long (${fields.description.length} chars); ClawHub may truncate.`);
  }

  // Optional but strongly recommended.
  if (!fields.version) warn("frontmatter has no `version` (semver recommended).");
  else if (!/^\d+\.\d+\.\d+(-[\w.]+)?$/.test(fields.version)) {
    fail(`frontmatter \`version\` should be semver (got "${fields.version}").`);
  }

  if (!fields.homepage) warn("frontmatter has no `homepage` URL.");
  else if (!/^https?:\/\//.test(fields.homepage)) {
    fail(`frontmatter \`homepage\` must be an http(s) URL (got "${fields.homepage}").`);
  }

  // Runtime metadata lives under `metadata.openclaw`. OpenClaw and
  // ClawHub ignore these keys at the top level, so the old shape is an
  // error, not a style choice.
  for (const legacy of ["emoji", "requires", "primaryEnv", "envVars"]) {
    if (legacy in fields) {
      fail(`frontmatter has a top-level \`${legacy}\`; move it under \`metadata.openclaw\` (OpenClaw ignores it at the top level).`);
    }
  }

  if (!("metadata" in fields)) {
    fail("frontmatter is missing `metadata` (runtime metadata goes under `metadata.openclaw`).");
  } else if (fields.metadata !== null) {
    fail("frontmatter `metadata` must be a flow object on the lines below `metadata:`, not an inline value.");
  } else {
    let metadata = null;
    try {
      metadata = JSON.parse(blocks.metadata.join("\n"));
    } catch (err) {
      fail(`frontmatter \`metadata\` is not valid JSON (quoted keys, no trailing commas): ${err.message}`);
    }
    const oc = metadata && typeof metadata === "object" ? metadata.openclaw : undefined;
    if (metadata && (!oc || typeof oc !== "object" || Array.isArray(oc))) {
      fail("frontmatter `metadata` must contain an `openclaw` object.");
    } else if (oc) {
      if (!oc.emoji) warn("`metadata.openclaw.emoji` is not set.");

      if (oc.homepage !== undefined && !/^https?:\/\//.test(String(oc.homepage))) {
        fail(`\`metadata.openclaw.homepage\` must be an http(s) URL (got "${oc.homepage}").`);
      }

      const envs = oc.requires?.env;
      if (envs !== undefined && (!Array.isArray(envs) || envs.some((e) => typeof e !== "string"))) {
        fail("`metadata.openclaw.requires.env` must be an array of strings.");
      }

      if (!oc.primaryEnv && !(Array.isArray(envs) && envs.length)) {
        warn("`metadata.openclaw` declares no `primaryEnv` or `requires.env` — is this skill really credential-free?");
      }
      if (oc.primaryEnv) {
        if (typeof oc.primaryEnv !== "string") {
          fail("`metadata.openclaw.primaryEnv` must be a string.");
        } else if (Array.isArray(envs) && !envs.includes(oc.primaryEnv)) {
          fail(`\`metadata.openclaw.primaryEnv\` ("${oc.primaryEnv}") is not listed in \`requires.env\`.`);
        }
      }

      if (oc.envVars !== undefined) {
        if (!Array.isArray(oc.envVars)) {
          fail("`metadata.openclaw.envVars` must be an array.");
        } else {
          oc.envVars.forEach((v, i) => {
            if (!v || typeof v !== "object" || typeof v.name !== "string" || !v.name) {
              fail(`\`metadata.openclaw.envVars[${i}]\` needs a string \`name\`.`);
              return;
            }
            if (v.required !== undefined && typeof v.required !== "boolean") {
              fail(`\`metadata.openclaw.envVars[${i}].required\` must be a boolean.`);
            }
            if (!v.description) warn(`\`metadata.openclaw.envVars[${i}]\` (${v.name}) has no description.`);
          });
          if (
            typeof oc.primaryEnv === "string" &&
            !oc.envVars.some((v) => v && v.name === oc.primaryEnv)
          ) {
            fail(`\`metadata.openclaw.primaryEnv\` ("${oc.primaryEnv}") has no matching \`envVars\` entry.`);
          }
        }
      }
    }
  }

  // Body sanity checks.
  if (body.trim().length < 200) {
    fail("SKILL.md body is suspiciously short (<200 chars). The body is what guides the model — it should be substantial.");
  }
}

// Print + exit.
if (errors.length === 0) {
  console.log("[ok] SKILL.md frontmatter validates.");
  process.exit(0);
} else {
  console.error("[fail] SKILL.md validation failed:");
  for (const e of errors) console.error("  -", e);
  process.exit(1);
}
