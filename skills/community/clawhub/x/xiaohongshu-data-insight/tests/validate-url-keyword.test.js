const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  extractXiaohongshuUrl,
  isDetailUrl,
  isCommentUrl,
  isProfileUrl,
  normalizeUrl,
  assertExpiredAt,
} = require("../src/validate/url");
const {
  normalizeKeyword,
  isKeywordValid,
  assertSearchOptions,
  assertIntegerRange,
} = require("../src/validate/keyword");

const noteId = "6a0123456789abcdef012345";

describe("extractXiaohongshuUrl", () => {
  it("extracts explore url from share text", () => {
    const u = extractXiaohongshuUrl(
      `看这篇 https://www.xiaohongshu.com/explore/${noteId}?xsec_token=abc 嗯`,
    );
    assert.ok(u && u.includes(`/explore/${noteId}`));
  });

  it("strips trailing CJK quotes", () => {
    const u = extractXiaohongshuUrl(
      `链接「https://www.xiaohongshu.com/explore/${noteId}」`,
    );
    assert.ok(u && u.includes(`/explore/${noteId}`));
    assert.ok(!u.includes("」"));
  });
});

describe("url kind gates", () => {
  it("detail/comment accept explore id and reject profile", () => {
    const explore = `https://www.xiaohongshu.com/explore/${noteId}`;
    const profile = `https://www.xiaohongshu.com/user/profile/${noteId}`;
    assert.equal(isDetailUrl(explore), true);
    assert.equal(isCommentUrl(explore), true);
    assert.equal(isDetailUrl(profile), false);
    assert.equal(isProfileUrl(profile), true);
    assert.equal(isProfileUrl(explore), false);
  });

  it("normalizeUrl keeps explore path", () => {
    const explore = `https://www.xiaohongshu.com/explore/${noteId}`;
    assert.equal(normalizeUrl(explore), explore);
  });

  it("assertExpiredAt accepts day count and rejects unix-like", () => {
    assert.equal(assertExpiredAt(undefined), undefined);
    assert.equal(assertExpiredAt("30"), 30);
    assert.throws(() => assertExpiredAt("1700000000"));
  });
});

describe("keyword", () => {
  it("normalizes whitespace", () => {
    assert.equal(normalizeKeyword("  露营   装备  "), "露营 装备");
  });

  it("rejects link-like / special chars", () => {
    assert.equal(isKeywordValid("https://www.xiaohongshu.com"), false);
    assert.equal(isKeywordValid("bad<"), false);
    assert.equal(isKeywordValid("露营"), true);
  });

  it("assertSearchOptions rejects illegal enum, accepts defaults", () => {
    assert.throws(() => assertSearchOptions(0, 9, 0, 10));
    assert.deepEqual(assertSearchOptions(2, 2, 2, 20), [2, 2, 2, 20]);
  });

  it("assertIntegerRange bounds", () => {
    assert.equal(assertIntegerRange(0, 0, 10000, "limit"), 0);
    assert.throws(() => assertIntegerRange(-1, 0, 10000, "limit"));
  });
});
