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
