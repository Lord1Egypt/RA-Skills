import { test } from "node:test";
import assert from "node:assert/strict";
import { parseEpic, parseSteam, parseGog, gameKey, pendingOf } from "../scripts/free_games.mjs";

const now = new Date("2026-12-14T00:00:00Z");
const offer = (start, end, pct = 0) => [{ promotionalOffers: [{ startDate: start, endDate: end, discountSetting: { discountPercentage: pct } }] }];

test("epic: splits current and upcoming, fixes slugs", () => {
  const payload = {
    data: { Catalog: { searchStore: { elements: [
      { title: "Now Free", price: { totalPrice: { discountPrice: 0 } }, productSlug: "now-free/home",
        promotions: { promotionalOffers: offer("2026-12-10T16:00:00Z", "2026-12-17T16:00:00Z"), upcomingPromotionalOffers: [] } },
      { title: "Bundle", categories: [{ path: "bundles" }], price: { totalPrice: { discountPrice: 0 } },
        catalogNs: { mappings: [{ pageSlug: "big-bundle" }] },
        promotions: { promotionalOffers: offer("2026-12-10T16:00:00Z", "2026-12-17T16:00:00Z") } },
      { title: "Mystery", productSlug: "[]", price: { totalPrice: { discountPrice: 1000 } },
        promotions: { promotionalOffers: [], upcomingPromotionalOffers: offer("2026-12-17T16:00:00Z", "2026-12-18T16:00:00Z") } },
      { title: "Discount only", productSlug: "half", price: { totalPrice: { discountPrice: 500 } },
        promotions: { promotionalOffers: offer("2026-12-10T16:00:00Z", "2026-12-17T16:00:00Z", 50) } },
    ] } } },
  };
  const r = parseEpic(payload, now);
  assert.deepEqual(r.current.map((g) => g.url), [
    "https://store.epicgames.com/en-US/p/now-free",
    "https://store.epicgames.com/en-US/bundle/big-bundle",
  ]);
  assert.equal(r.upcoming.length, 1);
  assert.equal(r.upcoming[0].url, "https://store.epicgames.com/en-US/free-games");
});

test("steam: parses rows and strips snr query", () => {
  const html = `<div id="search_result_container"><div id="search_resultsRows">
    <a href="https://store.steampowered.com/app/123/Foo_Bar/?snr=1_7_7" data-ds-appid="123" class="search_result_row ds_collapse_flag">
      <span class="title">Foo &amp; Bar</span></a></div></div>`;
  const r = parseSteam(html);
  assert.deepEqual(r.current, [{ store: "steam", title: "Foo & Bar", url: "https://store.steampowered.com/app/123/Foo_Bar/", appId: "123" }]);
  assert.deepEqual(parseSteam('<div id="search_result_container"></div>').current, []);
  assert.throws(() => parseSteam("<html></html>"));
});

test("gog: reads giveaway section", () => {
  const state = {
    "https://x/v1/pages/home?l=en": { body: { sections: [{ sectionType: "GIVEAWAY_SECTION", sectionId: "s1" }] } },
    "https://x/v1/pages/home/sections/s1?l=en": { body: { properties: { endDate: "2026-12-20T00:00:00Z", product: { slug: "dead_age_2", title: "Dead Age 2" } } } },
  };
  const html = `<script id="gogcom-store-state" type="application/json">${JSON.stringify(state)}</script>`;
  const r = parseGog(html, now);
  assert.equal(r.current[0].url, "https://www.gog.com/en/game/dead_age_2");
  const expired = parseGog(html, new Date("2027-01-01T00:00:00Z"));
  assert.equal(expired.current.length, 0);
  assert.throws(() => parseGog("<html></html>"));
});

test("ledger: settled outcomes and attempt cap drop games from pending", () => {
  const games = [
    { store: "epic", url: "https://store.epicgames.com/en-US/p/a" },
    { store: "epic", url: "https://store.epicgames.com/en-US/p/b" },
    { store: "steam", url: "https://store.steampowered.com/app/9/X/" },
    { store: "gog", url: "https://www.gog.com/en/game/c" },
  ];
  const ledger = { games: {
    [gameKey("epic", games[0].url)]: { outcome: "claimed", attempts: 0 },
    [gameKey("epic", games[1].url)]: { outcome: "failed", attempts: 3 },
    [gameKey("steam", games[2].url)]: { outcome: "signed-out", attempts: 0 },
  } };
  assert.equal(gameKey("epic", "https://store.epicgames.com/ja/p/a?lang=en-US"), "epic:p/a");
  assert.deepEqual(pendingOf(games, ledger).map((g) => g.store), ["steam", "gog"]);
});
