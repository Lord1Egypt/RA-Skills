const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const {
  INDUSTRY_L1,
  CONTENT_CATEGORY_NAMES,
  THEMES,
} = require("../scripts/validate/content-square");

const fixturePath = path.join(
  __dirname,
  "fixtures",
  "content-square-whitelist.json",
);

const goPath = path.resolve(
  __dirname,
  "..",
  "..",
  "guaikei",
  "server",
  "app",
  "pugongying",
  "content_square.go",
);

function extractCaseList(goSrc, fnName) {
  const re = new RegExp(
    `func ${fnName}[\\s\\S]*?case "([^"]+(?:", "[^"]+)*)"`,
  );
  const m = goSrc.match(re);
  assert.ok(m, `未能从 Go 解析 ${fnName}`);
  return m[1].split('", "');
}

function loadFixture() {
  assert.ok(fs.existsSync(fixturePath), `缺少包内白名单 fixture: ${fixturePath}`);
  return JSON.parse(fs.readFileSync(fixturePath, "utf8"));
}

describe("JS whitelist vs package fixture (always)", () => {
  it("industry / category / theme exact match fixture", () => {
    const fix = loadFixture();
    assert.deepEqual([...INDUSTRY_L1].sort(), [...fix.industry_l1].sort());
    assert.deepEqual(
      [...CONTENT_CATEGORY_NAMES].sort(),
      [...fix.content_category_names].sort(),
    );
    assert.deepEqual([...THEMES].sort(), [...fix.themes].sort());
  });
});

describe("package fixture vs Go (dev sibling repo, optional)", () => {
  it("fixture stays aligned with content_square.go when present", (t) => {
    if (!fs.existsSync(goPath)) {
      t.skip(`开发机未挂载 Go 仓，跳过活体对照: ${goPath}`);
      return;
    }
    const go = fs.readFileSync(goPath, "utf8");
    const fix = loadFixture();
    const gi = extractCaseList(go, "contentSquareIndustryOK");
    const gc = extractCaseList(go, "contentSquareCategoryOK");
    const gt = extractCaseList(go, "contentSquareThemeOK");
    assert.deepEqual([...fix.industry_l1].sort(), [...gi].sort());
    assert.deepEqual([...fix.content_category_names].sort(), [...gc].sort());
    assert.deepEqual([...fix.themes].sort(), [...gt].sort());
  });
});

describe("blogger-search static enums vs Go (dev sibling repo, optional)", () => {
  const goBloggerPath = path.resolve(
    __dirname,
    "..",
    "..",
    "guaikei",
    "server",
    "app",
    "pugongying",
    "blogger_search.go",
  );
  const goDictPath = path.resolve(
    __dirname,
    "..",
    "..",
    "guaikei",
    "server",
    "app",
    "pugongying",
    "blogger_filter_dict.go",
  );
  const bs = require("../scripts/validate/blogger-search");

  function extractGoStringSet(src, varName) {
    const re = new RegExp(`var ${varName} = map\\[string\\]struct\\{\\}\\{([\\s\\S]*?)\\n\\}`);
    const m = src.match(re);
    assert.ok(m, `未能从 Go 解析 ${varName}`);
    const out = [];
    for (const line of m[1].split(/\r?\n/)) {
      const km = line.match(/"([^"]+)"\s*:/);
      if (km) out.push(km[1]);
    }
    return out;
  }

  it("sort columns, market targets, device/coop enums match blogger_search.go", (t) => {
    if (!fs.existsSync(goBloggerPath)) {
      t.skip(`开发机未挂载 Go 仓，跳过活体对照: ${goBloggerPath}`);
      return;
    }
    const go = fs.readFileSync(goBloggerPath, "utf8");
    assert.deepEqual(
      [...bs.SORT_COLUMNS].sort(),
      extractGoStringSet(go, "bloggerSortColumns").sort(),
    );
    assert.deepEqual(
      [...bs.MARKET_TARGETS].sort(),
      extractGoStringSet(go, "bloggerMarketTargets").sort(),
    );
    assert.deepEqual(
      [...bs.DEVICE_PRICES].sort(),
      extractGoStringSet(go, "bloggerDevicePrices").sort(),
    );
    assert.deepEqual(
      [...bs.DEVICE_BRANDS].sort(),
      extractGoStringSet(go, "bloggerDeviceBrands").sort(),
    );
    // Go 的 bloggerCoopIndustries 含 "不限"（入库前剔除）；Skill 端直接要求不限勿传
    assert.deepEqual(
      [...bs.COOP_INDUSTRIES].sort(),
      extractGoStringSet(go, "bloggerCoopIndustries")
        .filter((x) => x !== "不限")
        .sort(),
    );
  });

  it("canonical filter dict keys match blogger_filter_dict.go", (t) => {
    if (!fs.existsSync(goDictPath)) {
      t.skip(`开发机未挂载 Go 仓，跳过活体对照: ${goDictPath}`);
      return;
    }
    const go = fs.readFileSync(goDictPath, "utf8");
    const consts = {};
    for (const m of go.matchAll(/DictKey\w+\s*=\s*"([^"]+)"/g)) {
      consts[m[0].split("=")[0].trim()] = m[1];
    }
    const block = go.match(/var canonicalFilterDictKeys = \[\]string\{([\s\S]*?)\n\}/);
    assert.ok(block, "未能解析 canonicalFilterDictKeys");
    const goKeys = [];
    for (const line of block[1].split(/\r?\n/)) {
      const m = line.match(/(DictKey\w+)/);
      if (m) goKeys.push(consts[m[1]]);
    }
    assert.deepEqual(bs.FILTER_DICT_KEYS, goKeys);
  });
});
