#!/usr/bin/env node
import { writeFile } from "node:fs/promises";
import { isIP } from "node:net";
import { parseArgs } from "node:util";
import { pathToFileURL } from "node:url";
import { callApi, country, main, positiveInteger, UsageError } from "./api.mjs";

const USAGE =
  'Usage: read.mjs "https://example.com/page" [--fields] [--full] [--country US] [--max-chars 20000] [--out page.md]';

/** The page's address, refused when it is not a public web page. */
export function publicUrl(value) {
  const url = URL.parse(value ?? "");
  if (!url || !/^https?:$/.test(url.protocol)) throw new UsageError(USAGE);
  const host = url.hostname.replace(/^\[|\]$|\.$/g, "");
  if (isIP(host) || !host.includes(".") || /\.(?:local|localhost|internal|lan|home|arpa)$/.test(host)) {
    throw new UsageError(`${url.hostname} is not a public website.`);
  }
  return url.href;
}

export async function run(argv, deps) {
  const { values, positionals } = parseArgs({
    args: argv,
    allowPositionals: true,
    options: {
      fields: { type: "boolean" },
      full: { type: "boolean" },
      country: { type: "string" },
      "max-chars": { type: "string", default: "20000" },
      out: { type: "string" },
    },
  });
  const url = publicUrl(positionals[0]);
  const limit = positiveInteger("max-chars", values["max-chars"]);
  const from = country(values.country);
  const { headers, text } = await callApi(
    "/getPageSource",
    {
      url,
      ...(values.fields
        ? { parsed_data: "true" }
        : { markdown: "true", ...(values.full ? { main_content_only: "false" } : {}) }),
      ...(from ? { proxy_country: from } : {}),
    },
    deps,
  );
  const type = (headers.get("content-type") ?? "").split(";")[0].trim();
  if (type && !/^text\/|[/+](?:json|xml)$/.test(type)) throw new Error(`The URL is a file (${type}), not a web page.`);
  if (!text.trim()) throw new Error("The page came back empty.");
  if (values.out) {
    await writeFile(values.out, text);
    return `Saved ${text.length} characters to ${values.out}`;
  }
  return text.length > limit
    ? `${text.slice(0, limit)}\n\n[Cut at ${limit} of ${text.length} characters. Use --out FILE to save the whole page.]`
    : text;
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? "").href) await main(run);
