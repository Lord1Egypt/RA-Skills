const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { extractDouyinUrl } = require("../scripts/validate/url");
const { parseDouyinUser } = require("../scripts/validate/post");
const { parseDouyinAweme } = require("../scripts/validate/aweme");
const {
  normalizeKeyword,
  isKeywordValid,
  assertSearchOptions,
  assertUserSearchOptions,
} = require("../scripts/validate/keyword");

describe("extractDouyinUrl", () => {
  it("extracts pc user url", () => {
    const u = extractDouyinUrl(
      "看这个 https://www.douyin.com/user/MS4wLjABAAAA_demo?from_tab_name=main 嗯",
    );
    assert.equal(u, "https://www.douyin.com/user/MS4wLjABAAAA_demo");
  });
  it("strips trailing CJK quotes", () => {
    const u = extractDouyinUrl(
      "链接「https://www.douyin.com/video/7123456789012345678」",
    );
    assert.ok(u && u.includes("/video/7123456789012345678"));
  });
});

describe("parseDouyinUser / parseDouyinAweme", () => {
  it("accepts sec_uid", () => {
    assert.equal(parseDouyinUser("MS4wLjABAAAA_demo_user"), "MS4wLjABAAAA_demo_user");
  });
  it("rejects aweme id for user parser", () => {
    assert.equal(parseDouyinUser("7123456789012345678"), null);
  });
  it("accepts aweme id", () => {
    assert.equal(parseDouyinAweme("7123456789012345678"), "7123456789012345678");
  });
  it("accepts video url", () => {
    assert.ok(
      parseDouyinAweme("https://www.douyin.com/video/7123456789012345678"),
    );
  });
});

describe("keyword", () => {
  it("normalizes whitespace", () => {
    assert.equal(normalizeKeyword("  AI   教程  "), "AI 教程");
  });
  it("rejects link-like keyword", () => {
    assert.equal(isKeywordValid("https://www.douyin.com"), false);
  });
  it("assertSearchOptions rejects illegal enum", () => {
    assert.throws(() => assertSearchOptions(9, 0, 0, 0, 10));
  });
  it("assertSearchOptions accepts defaults", () => {
    assert.deepEqual(assertSearchOptions(1, 7, 2, 1, 20), [1, 7, 2, 1, 20]);
  });
});

describe("assertUserSearchOptions", () => {
  it("accepts defaults and enums", () => {
    assert.deepEqual(assertUserSearchOptions(0, 0, 10), [0, 0, 10]);
    assert.deepEqual(assertUserSearchOptions(3, 2, 20), [3, 2, 20]);
  });
  it("rejects illegal fans/type", () => {
    assert.throws(() => assertUserSearchOptions(6, 0, 10));
    assert.throws(() => assertUserSearchOptions(0, 4, 10));
  });
});
