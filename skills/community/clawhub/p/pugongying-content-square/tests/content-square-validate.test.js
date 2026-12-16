const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  assertContentSquareOptions,
  INDUSTRY_L1,
  CONTENT_CATEGORY_NAMES,
  THEMES,
  boardHas,
} = require("../scripts/validate/content-square");

function ok(raw) {
  return assertContentSquareOptions(raw);
}

function fail(raw, msgPart) {
  assert.throws(
    () => assertContentSquareOptions(raw),
    (err) => {
      assert.ok(err instanceof Error);
      if (msgPart) assert.match(err.message, msgPart);
      return true;
    },
  );
}

describe("assertContentSquareOptions — happy paths", () => {
  it("defaults type to 1 when omitted/0", () => {
    assert.equal(ok({}).type, 1);
    assert.equal(ok({ type: 0 }).type, 1);
  });

  it("accepts all eight boards with minimal args", () => {
    for (let type = 1; type <= 8; type++) {
      const raw = { type, limit: 10 };
      if (type === 1) raw.category = "内容类目#美食";
      else if (type === 3 || type === 6) raw.industry = "彩妆/香水/美妆工具";
      else raw.industry = "美妆个护";
      assert.equal(ok(raw).type, type);
    }
  });

  it("accepts documented SKILL examples", () => {
    const cases = [
      { type: 1, category: "内容类目#美食", note_type: 2, limit: 10 },
      { type: 1, category: "所属行业#美妆", limit: 10 },
      { type: 2, industry: "美妆个护", limit: 10 },
      { type: 2, industry: "美妆个护", placement: 1, note_type: 2, theme: "测评类", limit: 10 },
      { type: 3, industry: "彩妆/香水/美妆工具", marketing_target: 3, note_type: 1, sort: 9, limit: 10 },
      { type: 4, industry: "母婴", author_type: 2, price_kind: 1, price_min: 10000, price_max: 50000, limit: 10 },
      { type: 4, industry: "母婴", fans_min: 100000, fans_max: 500000, limit: 10 },
      { type: 4, industry: "母婴", sort: 13, limit: 10 },
      { type: 5, industry: "家居家装", content_type: 1, time: 7, sort: 3, limit: 10 },
      { type: 6, industry: "美容护肤/美体/精油", sort: 11, limit: 10 },
      { type: 7, industry: "食品饮料", placement: 3, note_type: 2, limit: 10 },
      { type: 8, industry: "3C数码", sub_biz_type: 1, limit: 10 },
    ];
    for (const c of cases) {
      const out = ok(c);
      assert.equal(out.type, c.type);
      assert.equal(out.limit, c.limit);
    }
  });

  it("accepts content_type -1 (用户笔记)", () => {
    assert.equal(ok({ type: 2, industry: "美妆个护", content_type: -1 }).content_type, -1);
  });

  it("trims string fields", () => {
    const out = ok({ type: 2, industry: "  美妆个护  ", theme: " 开箱 " });
    assert.equal(out.industry, "美妆个护");
    assert.equal(out.theme, "开箱");
  });
});

describe("assertContentSquareOptions — rejects", () => {
  it("rejects invalid type", () => {
    fail({ type: 9 }, /type/);
    fail({ type: -1 }, /type/);
  });

  it("rejects secondary # industry on L1 boards", () => {
    fail({ type: 2, industry: "母婴#母婴出行" }, /二级|#/);
  });

  it("rejects # on ecommerce industry (stricter than Go length-only)", () => {
    fail({ type: 3, industry: "彩妆/香水/美妆工具#套装" }, /二级|#/);
    fail({ type: 6, industry: "美容护肤#精油" }, /二级|#/);
  });

  it("rejects industry on board 1; category elsewhere", () => {
    fail({ type: 1, industry: "美妆个护" }, /industry/);
    fail({ type: 2, category: "内容类目#美食" }, /category/);
  });

  it("rejects bad category format / name", () => {
    fail({ type: 1, category: "美食" }, /category/);
    fail({ type: 1, category: "内容类目#不存在的类目" }, /category/);
    fail({ type: 1, category: "内容类目#美妆#整体妆容" }, /category/);
  });

  it("rejects board-specific sorts", () => {
    fail({ type: 1, sort: 9 }, /sort/);
    fail({ type: 1, sort: 12 }, /sort/);
    fail({ type: 2, sort: 9 }, /sort/);
    fail({ type: 5, sort: 13 }, /sort/);
  });

  it("rejects board-scoped filters", () => {
    fail({ type: 2, author_type: 1 }, /author_type/);
    fail({ type: 1, placement: 1 }, /placement/);
    fail({ type: 4, placement: 1 }, /placement/);
    fail({ type: 2, marketing_target: 3 }, /marketing_target/);
    fail({ type: 4, content_type: 1 }, /content_type/);
    fail({ type: 2, sub_biz_type: 1 }, /sub_biz_type/);
    fail({ type: 1, theme: "开箱" }, /theme/);
    fail({ type: 3, theme: "开箱" }, /theme/);
  });

  it("rejects price / fans misuse", () => {
    fail({ type: 2, price_kind: 1, price_min: 1, price_max: 2 }, /创作者报价|报价/);
    fail({ type: 4, price_kind: 1, price_min: 0, price_max: 0 }, /创作者报价|报价/);
    fail({ type: 4, price_kind: 1, price_min: 100, price_max: 50 }, /创作者报价|报价/);
    fail({ type: 2, fans_min: 1, fans_max: 10 }, /创作者粉丝|粉丝/);
    fail({ type: 4, fans_min: 100, fans_max: 10 }, /创作者粉丝|粉丝/);
  });

  it("rejects bad time / limit / note_type / theme", () => {
    fail({ type: 2, industry: "美妆个护", time: 1 }, /time/);
    fail({ type: 2, industry: "美妆个护", limit: 1001 }, /limit/);
    fail({ type: 2, industry: "美妆个护", note_type: 3 }, /note_type/);
    fail({ type: 2, industry: "美妆个护", theme: "不存在题材" }, /theme/);
  });

  it("rejects unknown L1 industry", () => {
    fail({ type: 2, industry: "随便写的行业" }, /industry/);
  });

  it("rejects keyword longer than 200 runes", () => {
    fail({ type: 2, industry: "美妆个护", keyword: "字".repeat(201) }, /200/);
  });

  it("rejects non-integer numeric fields", () => {
    fail({ type: 2, industry: "美妆个护", placement: 1.5 }, /placement.*整数/);
    fail({ type: 2, industry: "美妆个护", limit: 10.5 }, /limit.*整数/);
    fail({ type: 4, industry: "母婴", fans_min: 1.2, fans_max: 10 }, /fans_min.*整数/);
    fail({ type: 2, industry: "美妆个护", sort: 1.5 }, /sort.*整数/);
    fail({ type: 2.5, industry: "美妆个护" }, /type/);
  });
});

describe("whitelist parity helpers", () => {
  it("INDUSTRY_L1 has 25 entries", () => {
    assert.equal(INDUSTRY_L1.size, 25);
  });

  it("CONTENT_CATEGORY_NAMES has 28 entries", () => {
    assert.equal(CONTENT_CATEGORY_NAMES.size, 28);
  });

  it("THEMES has 21 entries", () => {
    assert.equal(THEMES.size, 21);
  });

  it("boardHas matches Go contentSquareBoardHas", () => {
    assert.equal(boardHas(4, "content_type"), false);
    assert.equal(boardHas(1, "content_type"), true);
    assert.equal(boardHas(4, "placement"), false);
    assert.equal(boardHas(2, "placement"), true);
    assert.equal(boardHas(3, "theme"), false);
    assert.equal(boardHas(4, "theme"), true);
  });
});
