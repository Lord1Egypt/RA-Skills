#!/usr/bin/env node
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";
import { callApi, country, main, positiveInteger, UsageError } from "./api.mjs";

const USAGE =
  'Usage: search.mjs "query" [--count 5] [--country US] [--language en] [--freshness day|week|month|year] ' +
  "[--after YYYY-MM-DD] [--before YYYY-MM-DD] [--site a.com,-b.com] [--json]";
const FRESHNESS_DAYS = { day: 1, week: 7, month: 30, year: 365 };

function date(name, value) {
  if (value === undefined) return undefined;
  const parsed = new Date(`${value}T00:00:00Z`);
  const valid = /^\d{4}-\d{2}-\d{2}$/.test(value) && !Number.isNaN(parsed.getTime());
  if (!valid || !parsed.toISOString().startsWith(value)) throw new UsageError(`--${name} must be a date, YYYY-MM-DD.`);
  return value;
}

function sites(value = "") {
  const all = value.split(",").map((site) => site.trim().toLowerCase()).filter(Boolean);
  if (all.some((site) => !/^-?[a-z0-9.-]+\.[a-z][a-z0-9-]*$/.test(site))) {
    throw new UsageError("--site takes domains, e.g. example.com,-example.org");
  }
  const clean = (site) => site.replace(/^-/, "").replace(/^www\./, "");
  return {
    include: all.filter((site) => !site.startsWith("-")).map(clean),
    exclude: all.filter((site) => site.startsWith("-")).map(clean),
  };
}

/** The Google query: the user's words plus the date and site options as search operators. */
export function buildQuery(query, options, now = new Date()) {
  if (options.freshness && !FRESHNESS_DAYS[options.freshness]) {
    throw new UsageError("--freshness must be day, week, month or year.");
  }
  if (options.freshness && (options.after || options.before)) {
    throw new UsageError("Use either --freshness or --after/--before, not both.");
  }
  const { include, exclude } = sites(options.site);
  const after = options.freshness
    ? new Date(now.getTime() - FRESHNESS_DAYS[options.freshness] * 86_400_000).toISOString().slice(0, 10)
    : date("after", options.after);
  const before = date("before", options.before);
  return [
    query,
    include.length > 1 ? `(${include.map((site) => `site:${site}`).join(" OR ")})` : include.map((site) => `site:${site}`)[0],
    ...exclude.map((site) => `-site:${site}`),
    after && `after:${after}`,
    before && `before:${before}`,
  ]
    .filter(Boolean)
    .join(" ");
}

/** Whether a result is on the asked sites. Google itself ignores `site:` in some answers. */
function onSites(url, { include, exclude }) {
  const host = URL.parse(url)?.hostname ?? "";
  const isOn = (site) => host === site || host.endsWith(`.${site}`);
  return !exclude.some(isOn) && (include.length === 0 || include.some(isOn));
}

export function formatResults(serp, count, site) {
  const filter = sites(site);
  const results = (serp.organic ?? []).filter(({ url }) => /^https?:/.test(url ?? "") && onSites(url, filter));
  if (!results.length) return "No results.";
  return results
    .slice(0, count)
    .map(({ title, url, date: published, description }, index) =>
      [`${index + 1}. ${title || url}`, `   ${url}`, `   ${[published, description].filter(Boolean).join(" - ")}`]
        .filter((line) => line.trim())
        .join("\n"),
    )
    .join("\n\n");
}

export async function run(argv, deps) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      count: { type: "string", default: "5" },
      country: { type: "string" },
      language: { type: "string" },
      freshness: { type: "string" },
      after: { type: "string" },
      before: { type: "string" },
      site: { type: "string" },
      json: { type: "boolean" },
    },
  });
  const query = positionals.join(" ").trim();
  if (!query) throw new UsageError(USAGE);
  const count = positiveInteger("count", values.count);
  const from = country(values.country);
  const response = await callApi(
    "/serpApi",
    {
      keyword: buildQuery(query, values),
      // Without it some results carry their site's home page instead of the page Google found.
      full_urls: "true",
      ...(from ? { proxy_country: from } : {}),
      ...(values.language ? { language: values.language } : {}),
    },
    deps,
  );
  const serp = JSON.parse(response.text);
  return values.json ? JSON.stringify(serp, null, 2) : formatResults(serp, count, values.site);
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(run);
