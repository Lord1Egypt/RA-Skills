const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  resolveProfileUrl,
  resolveVideoUrl,
} = require("../scripts/validate/url");
const {
  normalizeKeyword,
  keywordError,
  assertSearchOptions,
  assertIntegerRange,
  assertChoice,
} = require("../scripts/validate/keyword");
const { normalizeSearchRegion } = require("../scripts/validate/region");

const profileUrl = "https://www.tiktok.com/@username";
const videoUrl = "https://www.tiktok.com/@username/video/1234567890123456789";
const awemeId = "1234567890123456789";

describe("resolveProfileUrl / resolveVideoUrl", () => {
  it("profile accepts @user, username, and canonical url", () => {
    assert.equal(resolveProfileUrl("username"), profileUrl);
    assert.equal(resolveProfileUrl("@username"), profileUrl);
    assert.equal(resolveProfileUrl(profileUrl), profileUrl);
  });

  it("profile rejects video url and aweme_id", () => {
    assert.throws(() => resolveProfileUrl(videoUrl), /视频链接/);
    assert.throws(() => resolveProfileUrl(awemeId), /aweme_id/);
  });

  it("video accepts /video/id and numeric aweme_id", () => {
    assert.equal(resolveVideoUrl(videoUrl), videoUrl);
    assert.equal(resolveVideoUrl(awemeId), awemeId);
  });

  it("video rejects profile url and username", () => {
    assert.throws(() => resolveVideoUrl(profileUrl), /博主主页/);
    assert.throws(() => resolveVideoUrl("username"), /用户名或主页/);
  });
});

describe("keyword", () => {
  it("normalizes whitespace", () => {
    assert.equal(normalizeKeyword("  AI   model  "), "AI model");
  });

  it("keywordError returns string reason, empty when valid", () => {
    assert.equal(keywordError("AI"), "");
    assert.match(keywordError("bad<"), /不能包含/);
    assert.match(keywordError("https://www.tiktok.com"), /不能是链接/);
    assert.match(keywordError(""), /不能为空/);
  });

  it("keyword length 1-100 (unicode code points)", () => {
    assert.equal(keywordError("A".repeat(100)), "");
    assert.match(keywordError("A".repeat(101)), /1-100/);
  });

  it("assertSearchOptions: sort 0/1, time includes 90/180, limit 1-10000", () => {
    assert.deepEqual(assertSearchOptions(0, 0, 10), [0, 0, 10]);
    assert.deepEqual(assertSearchOptions(1, 90, 1), [1, 90, 1]);
    assert.deepEqual(assertSearchOptions(0, 180, 10000), [0, 180, 10000]);
    assert.throws(() => assertSearchOptions(2, 0, 10));
    assert.throws(() => assertSearchOptions(0, 2, 10));
    assert.throws(() => assertSearchOptions(0, 0, 0));
  });

  it("assertIntegerRange / assertChoice bounds", () => {
    assert.equal(assertIntegerRange(1, 1, 10000, "limit"), 1);
    assert.throws(() => assertIntegerRange(0, 1, 10000, "limit"));
    assert.equal(assertChoice(0, [0, 1], "sort"), 0);
    assert.throws(() => assertChoice(2, [0, 1], "sort"));
  });
});

describe("normalizeSearchRegion", () => {
  it("empty stays empty (do not default to US)", () => {
    assert.equal(normalizeSearchRegion(""), "");
    assert.equal(normalizeSearchRegion("  "), "");
    assert.equal(normalizeSearchRegion(undefined), "");
  });

  it("uppercases and accepts ISO alpha-2 countries", () => {
    assert.equal(normalizeSearchRegion("us"), "US");
    assert.equal(normalizeSearchRegion("GB"), "GB");
    assert.equal(normalizeSearchRegion("HK"), "HK");
    assert.equal(normalizeSearchRegion("JP"), "JP");
  });

  it("aliases UK to GB", () => {
    assert.equal(normalizeSearchRegion("UK"), "GB");
    assert.equal(normalizeSearchRegion("uk"), "GB");
  });

  it("rejects informal or malformed codes", () => {
    assert.throws(() => normalizeSearchRegion("XX"), /ISO 3166-1/);
    assert.throws(() => normalizeSearchRegion("EU"), /ISO 3166-1/);
    assert.throws(() => normalizeSearchRegion("ZZ"), /ISO 3166-1/);
    assert.throws(() => normalizeSearchRegion("USA"), /ISO 3166-1/);
    assert.throws(() => normalizeSearchRegion("U"), /ISO 3166-1/);
  });
});
