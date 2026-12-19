// Shared by search.mjs and read.mjs. No dependencies: Node's own fetch and argument parser.
const API = "https://api.scrapeunblocker.com";
const VERSION = "0.1.1";
const SIGNUP =
  "https://www.scrapeunblocker.com/?utm_source=openclaw&utm_medium=integration&utm_campaign=openclaw-skill";

export class UsageError extends Error {}

/** POST to the API. The parameters go in the query string. */
export async function callApi(path, params, { fetchImpl = fetch, retryDelayMs = 3000 } = {}) {
  const key = (process.env.SCRAPEUNBLOCKER_API_KEY || process.env.SCRAPEUNBLOCKER_KEY || "").trim();
  if (!key) {
    throw new UsageError(
      `SCRAPEUNBLOCKER_API_KEY is not set. Sign up free (500 requests): ${SIGNUP} ` +
        "AI agent? With your user's OK, get a key at https://agents.scrapeunblocker.com",
    );
  }
  const send = async () => {
    const response = await fetchImpl(`${API}${path}?${new URLSearchParams(params)}`, {
      method: "POST",
      headers: {
        "X-ScrapeUnblocker-Key": key,
        "User-Agent": `openclaw-scrapeunblocker/${VERSION} (openclaw-skill; node ${process.versions.node})`,
      },
      signal: AbortSignal.timeout(150_000),
    });
    return { status: response.status, headers: response.headers, text: await response.text() };
  };
  let response = await send();
  // 429: the plan's concurrent requests are all in use. Wait once, then try again.
  if (response.status === 429) {
    await new Promise((resolve) => setTimeout(resolve, retryDelayMs));
    response = await send();
  }
  const origin = Number(response.headers.get("x-origin-status")) || 0;
  if (origin >= 400) {
    throw new Error(`HTTP ${origin} from the site itself. Retrying will not change this; check the URL.`);
  }
  if (response.status !== 200) throw new Error(describeError(response));
  return response;
}

function describeError({ status, headers, text }) {
  const body = text.replace(/\s+/g, " ").trim().slice(0, 300);
  const code = headers.get("x-su-error-code");
  if (status === 403 && code) return `ScrapeUnblocker does not serve this request (403 ${code}). Retrying will not change this.`;
  if (status === 403) return "The site refused the page this time (403, not billed). Trying once more may work.";
  if (status === 429) return "The plan's concurrent request limit is in use (429). Try again in a moment.";
  if (status >= 500) return `The page could not be loaded (${status}, not billed). Try again. ${body}`.trim();
  return `ScrapeUnblocker API error ${status}: ${body}`;
}

export function country(value) {
  if (!value) return undefined;
  const code = value.trim().toUpperCase();
  if (!/^[A-Z]{2}$/.test(code)) throw new UsageError("--country must be a two-letter country code, e.g. US.");
  return code === "UK" ? "GB" : code;
}

export function positiveInteger(name, value) {
  const number = Number(value);
  if (!Number.isInteger(number) || number < 1) throw new UsageError(`--${name} must be a positive whole number.`);
  return number;
}

/** Run a command line: print its result, or its error on stderr with exit code 1 (2 for wrong usage). */
export async function main(run) {
  try {
    console.log(await run(process.argv.slice(2)));
  } catch (error) {
    const timedOut = error?.name === "TimeoutError";
    console.error(`Error: ${timedOut ? "ScrapeUnblocker did not answer in time. Try again." : error.message}`);
    process.exitCode = error instanceof UsageError || error?.code?.startsWith?.("ERR_PARSE_ARGS") ? 2 : 1;
  }
}
