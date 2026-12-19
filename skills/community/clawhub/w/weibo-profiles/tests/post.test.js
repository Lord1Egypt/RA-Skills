const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  extractPostUid,
  parsePostUrl,
  assertPostOptions,
} = require("../scripts/validate/post");

describe("extractPostUid / parsePostUrl", () => {
  it("accepts digit UID and homepage forms", () => {
    assert.equal(extractPostUid("6105713761"), "6105713761");
    assert.equal(extractPostUid("https://weibo.com/u/6105713761"), "6105713761");
    assert.equal(extractPostUid("https://m.weibo.cn/u/6105713761"), "6105713761");
    assert.equal(extractPostUid("https://weibo.com/6105713761"), "6105713761");
    assert.equal(extractPostUid("weibo.com/u/6105713761"), "6105713761");
    assert.equal(parsePostUrl(" 6105713761 "), "6105713761");
  });

  it("rejects nickname pages and detail links", () => {
    assert.equal(extractPostUid("https://weibo.com/n/someone"), "");
    assert.equal(extractPostUid("https://weibo.com/detail/1234567890"), "");
    assert.equal(extractPostUid("https://weibo.com/123/AbCdEfGhI"), "");
    assert.equal(extractPostUid("1234"), "");
    assert.equal(parsePostUrl("hello"), "");
  });
});

describe("assertPostOptions", () => {
  it("allows 0 and 10000", () => {
    assert.equal(assertPostOptions(0), 0);
    assert.equal(assertPostOptions(10000), 10000);
  });

  it("rejects out of range", () => {
    assert.throws(() => assertPostOptions(-1));
    assert.throws(() => assertPostOptions(10001));
  });
});
