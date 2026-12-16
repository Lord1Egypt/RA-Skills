#!/usr/bin/env node
// Free game detector + claim ledger for the free-games-claim skill.
//
// Detection reads public endpoints only (no sign-in):
//   - Epic:  freeGamesPromotions JSON
//   - Steam: store search "free to keep" (specials + maxprice=free)
//   - GOG:   homepage store-state JSON, GIVEAWAY_SECTION
// Claiming is done by the agent through the OpenClaw browser tool (see SKILL.md);
// this script only lists what is pending and records outcomes.
//
// Store knowledge (endpoints, page shapes) was learned from
// spin311/epic-free-games-claim (GPL-3.0); no code was copied.

import { readFile, writeFile, mkdir, rename } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Optional ISO country (e.g. JP, DE). Store regions differ in what is free and
// what is region-locked; unset uses each store's default.
export const COUNTRY = (process.env.FREE_GAMES_COUNTRY || "").trim().toUpperCase();
const countryOk = /^[A-Z]{2}$/.test(COUNTRY);
export const EPIC_API_URL =
  "https://store-site-backend-static-ipv4.ak.epicgames.com/freeGamesPromotions?locale=en-US" +
  (countryOk ? `&country=${COUNTRY}&allowCountries=${COUNTRY}` : "");
export const EPIC_PRODUCT_BASE = "https://store.epicgames.com/en-US";
export const EPIC_FREE_GAMES_URL = "https://store.epicgames.com/en-US/free-games";
export const STEAM_SEARCH_URL =
  "https://store.steampowered.com/search/?sort_by=Price_ASC&maxprice=free&category1=998&specials=1&ndl=1&l=english" +
  (countryOk ? `&cc=${COUNTRY}` : "");
export const GOG_HOMEPAGE_URL = "https://www.gog.com/en/";

const STORES = ["epic", "steam", "gog"];
const OUTCOMES = ["claimed", "owned", "unavailable", "failed", "captcha", "signed-out", "skipped"];
// Outcomes that mean "do not open this again while it stays free".
const SETTLED = new Set(["claimed", "owned", "unavailable", "skipped"]);
const UA =
  "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36";

const here = dirname(fileURLToPath(import.meta.url));
export const STATE_PATH =
  process.env.FREE_GAMES_STATE_PATH || join(here, "..", "state", "claims.json");

// ---------- Epic ----------

function epicSlug(el) {
  const candidates = [
    ...(el?.catalogNs?.mappings ?? []).map((m) => m?.pageSlug),
    ...(el?.offerMappings ?? []).map((m) => m?.pageSlug),
    el?.productSlug,
    el?.urlSlug,
  ];
  for (const raw of candidates) {
    // "foo/home" -> "foo": /p/ takes a single segment.
    const slug = String(raw ?? "").trim().replace(/^\/+|\/+$/g, "").split("/")[0];
    // Mystery-game placeholders carry junk like "[]"; ids are not page slugs.
    if (/^[a-z0-9][a-z0-9-]*$/i.test(slug) && !/^[0-9a-f]{32}$/.test(slug)) return slug;
  }
  return "";
}

function firstOffer(list) {
  return list?.[0]?.promotionalOffers?.[0] ?? null;
}

export function parseEpic(payload, now = new Date()) {
  const elements = payload?.data?.Catalog?.searchStore?.elements ?? [];
  const current = [];
  const upcoming = [];
  for (const el of elements) {
    const isBundle = (el.categories ?? []).some((c) => c?.path === "bundles");
    const slug = epicSlug(el);
    const url = slug ? `${EPIC_PRODUCT_BASE}/${isBundle ? "bundle" : "p"}/${slug}` : EPIC_FREE_GAMES_URL;
    const nowOffer = firstOffer(el.promotions?.promotionalOffers);
    const nextOffer = firstOffer(el.promotions?.upcomingPromotionalOffers);
    const freeNow =
      el.price?.totalPrice?.discountPrice === 0 &&
      nowOffer &&
      new Date(nowOffer.startDate) <= now &&
      new Date(nowOffer.endDate) > now;
    if (freeNow) {
      current.push({ store: "epic", title: el.title, url, start: nowOffer.startDate, end: nowOffer.endDate });
    } else if (nextOffer?.discountSetting?.discountPercentage === 0) {
      upcoming.push({ store: "epic", title: el.title, url, start: nextOffer.startDate, end: nextOffer.endDate });
    }
  }
  const currentTitles = new Set(current.map((g) => g.title));
  return { current, upcoming: upcoming.filter((g) => !currentTitles.has(g.title)) };
}

// ---------- Steam ----------

function decodeHtml(s) {
  return s
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#0?39;/g, "'")
    .replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(Number(n)));
}

export function parseSteam(html) {
  if (!html.includes('id="search_result_container"')) {
    throw new Error("Steam search page changed: no #search_result_container");
  }
  const current = [];
  const rowRe = /<a\s[^>]*class="[^"]*search_result_row[^"]*"[^>]*>[\s\S]*?<\/a>/g;
  for (const row of html.match(rowRe) ?? []) {
    const href = row.match(/href="([^"]+)"/)?.[1];
    const title = row.match(/<span class="title">([\s\S]*?)<\/span>/)?.[1];
    if (!href || !title) continue;
    const u = new URL(decodeHtml(href), "https://store.steampowered.com");
    current.push({
      store: "steam",
      title: decodeHtml(title.trim()),
      url: `${u.origin}${u.pathname}`,
      appId: row.match(/data-ds-appid="(\d+)"/)?.[1] ?? null,
    });
  }
  return { current, upcoming: [] };
}

// ---------- GOG ----------

export function parseGog(html, now = new Date()) {
  const m = html.match(/<script id="gogcom-store-state" type="application\/json">([\s\S]*?)<\/script>/);
  if (!m) throw new Error("GOG homepage changed: no gogcom-store-state");
  const state = JSON.parse(m[1]);
  const path = (k) => k.split("?")[0];
  let sections = null;
  for (const [k, v] of Object.entries(state)) {
    if (/\/v1\/pages\/[^/]+$/.test(path(k)) && Array.isArray(v?.body?.sections)) {
      sections = v.body.sections;
      break;
    }
  }
  if (!sections) throw new Error("GOG homepage changed: no page sections");
  const id = sections.find((s) => s?.sectionType === "GIVEAWAY_SECTION")?.sectionId;
  if (!id) return { current: [], upcoming: [] };
  const key = Object.keys(state).find((k) => path(k).endsWith(`/sections/${id}`));
  const props = key ? state[key]?.body?.properties : null;
  if (!props) throw new Error("GOG homepage changed: giveaway section without data");
  const product = props.product;
  if (!product) return { current: [], upcoming: [] };
  if (props.endDate && Date.parse(props.endDate) <= now.getTime()) return { current: [], upcoming: [] };
  const slug = product.slug ?? "";
  return {
    current: [
      {
        store: "gog",
        title: product.title || slug,
        url: slug ? `https://www.gog.com/en/game/${slug}` : "https://www.gog.com/",
        end: props.endDate ?? null,
      },
    ],
    upcoming: [],
  };
}

// ---------- fetch ----------

async function get(url, kind) {
  const res = await fetch(url, {
    headers: { "User-Agent": UA, "Accept-Language": "en-US,en;q=0.8", Accept: kind === "json" ? "application/json" : "text/html" },
    signal: AbortSignal.timeout(30_000),
  });
  if (!res.ok) throw new Error(`${url} -> HTTP ${res.status}`);
  return kind === "json" ? res.json() : res.text();
}

export async function detect(stores = STORES) {
  const result = { checkedAt: new Date().toISOString(), current: [], upcoming: [], errors: [] };
  const jobs = {
    epic: async () => parseEpic(await get(EPIC_API_URL, "json")),
    steam: async () => parseSteam(await get(STEAM_SEARCH_URL, "html")),
    gog: async () => parseGog(await get(GOG_HOMEPAGE_URL, "html")),
  };
  await Promise.all(
    stores.map(async (s) => {
      try {
        const r = await jobs[s]();
        result.current.push(...r.current);
        result.upcoming.push(...r.upcoming);
      } catch (e) {
        result.errors.push({ store: s, error: String(e?.message ?? e) });
      }
    }),
  );
  return result;
}

// ---------- ledger ----------

export function gameKey(store, url) {
  try {
    const u = new URL(url);
    if (store === "epic") {
      const m = u.pathname.match(/\/(p|bundle)\/([^/]+)/);
      if (m) return `epic:${m[1]}/${m[2]}`;
    }
    if (store === "steam") {
      const m = u.pathname.match(/\/(app|sub|bundle)\/(\d+)/);
      if (m) return `steam:${m[1]}/${m[2]}`;
    }
    return `${store}:${u.hostname}${u.pathname.replace(/\/+$/, "")}`;
  } catch {
    return `${store}:${url}`;
  }
}

export async function loadLedger(path = STATE_PATH) {
  try {
    return JSON.parse(await readFile(path, "utf8"));
  } catch (e) {
    if (e.code === "ENOENT") return { version: 1, games: {} };
    throw e;
  }
}

async function saveLedger(ledger, path = STATE_PATH) {
  await mkdir(dirname(path), { recursive: true });
  const tmp = `${path}.tmp`;
  await writeFile(tmp, JSON.stringify(ledger, null, 2) + "\n");
  await rename(tmp, path);
}

export function annotate(games, ledger) {
  return games.map((g) => {
    const entry = ledger.games[gameKey(g.store, g.url)];
    return entry ? { ...g, key: gameKey(g.store, g.url), last: entry.outcome, lastAt: entry.at, attempts: entry.attempts } : { ...g, key: gameKey(g.store, g.url) };
  });
}

export function pendingOf(current, ledger, maxAttempts = 3) {
  return annotate(current, ledger).filter((g) => !SETTLED.has(g.last) && (g.attempts ?? 0) < maxAttempts);
}

// ---------- CLI ----------

function parseArgs(argv) {
  const [cmd, ...rest] = argv;
  const opts = {};
  for (let i = 0; i < rest.length; i++) {
    const a = rest[i];
    if (!a.startsWith("--")) continue;
    const k = a.slice(2);
    const v = rest[i + 1] && !rest[i + 1].startsWith("--") ? rest[++i] : true;
    opts[k] = v;
  }
  return { cmd, opts };
}

function storesOpt(opts) {
  if (!opts.stores || opts.stores === true) return STORES;
  const list = String(opts.stores).split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
  const bad = list.filter((s) => !STORES.includes(s));
  if (bad.length) throw new Error(`unknown store(s): ${bad.join(", ")}`);
  return list;
}

const USAGE = `usage:
  free_games.mjs list    [--stores epic,steam,gog]   current + upcoming, with ledger status
  free_games.mjs pending [--stores ...] [--max-attempts 3]   what still needs a claim attempt
  free_games.mjs record  --store <s> --url <u> --outcome <${OUTCOMES.join("|")}> [--title t] [--note n]
  free_games.mjs ledger                              dump the ledger`;

async function main() {
  const { cmd, opts } = parseArgs(process.argv.slice(2));
  const out = (o) => process.stdout.write(JSON.stringify(o, null, 2) + "\n");
  if (cmd === "list" || cmd === "pending") {
    const ledger = await loadLedger();
    const r = await detect(storesOpt(opts));
    if (cmd === "list") {
      out({ ...r, current: annotate(r.current, ledger), upcoming: annotate(r.upcoming, ledger) });
    } else {
      out({ checkedAt: r.checkedAt, pending: pendingOf(r.current, ledger, Number(opts["max-attempts"] ?? 3)), errors: r.errors });
    }
    if (r.errors.length) process.exitCode = 2;
    return;
  }
  if (cmd === "record") {
    const { store, url, outcome } = opts;
    if (!STORES.includes(store) || !url || !OUTCOMES.includes(outcome)) {
      console.error(USAGE);
      process.exit(64);
    }
    const ledger = await loadLedger();
    const key = gameKey(store, url);
    const prev = ledger.games[key] ?? { attempts: 0 };
    const isAttempt = ["failed", "captcha"].includes(outcome);
    ledger.games[key] = {
      store,
      url,
      title: opts.title && opts.title !== true ? opts.title : prev.title ?? null,
      outcome,
      note: opts.note && opts.note !== true ? opts.note : undefined,
      at: new Date().toISOString(),
      attempts: (prev.attempts ?? 0) + (isAttempt ? 1 : 0),
    };
    await saveLedger(ledger);
    out({ key, ...ledger.games[key] });
    return;
  }
  if (cmd === "ledger") {
    out(await loadLedger());
    return;
  }
  console.error(USAGE);
  process.exit(cmd ? 64 : 0);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  main().catch((e) => {
    console.error(e?.stack ?? String(e));
    process.exit(1);
  });
}
