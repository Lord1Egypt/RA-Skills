const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { parseWeiboUrl } = require("../scripts/validate/comment");

describe("parseWeiboUrl", () => {
  it("accepts documented comment inputs", () => {
    assert.equal(parseWeiboUrl("5369045752217697"), "5369045752217697");
    assert.equal(parseWeiboUrl("https://t.cn/A6xxxx"), "https://t.cn/A6xxxx");
    assert.equal(
      parseWeiboUrl("https://weibo.com/1234567890/AbCdEfGhI"),
      "https://weibo.com/1234567890/AbCdEfGhI",
    );
    assert.equal(
      parseWeiboUrl("https://weibo.com/detail/1234567890"),
      "https://weibo.com/detail/1234567890",
    );
    assert.equal(
      parseWeiboUrl("https://weibo.com/status/1234567890"),
      "https://weibo.com/status/1234567890",
    );
    assert.equal(
      parseWeiboUrl("https://m.weibo.cn/detail/1234567890"),
      "https://m.weibo.cn/detail/1234567890",
    );
    assert.equal(
      parseWeiboUrl("https://m.weibo.cn/status/Q1a2b3c4"),
      "https://m.weibo.cn/status/Q1a2b3c4",
    );
  });

  it("rejects homepage, nickname pages, and junk", () => {
    assert.equal(parseWeiboUrl("https://weibo.com/u/6105713761"), "");
    assert.equal(parseWeiboUrl("https://weibo.com/n/someone"), "");
    assert.equal(parseWeiboUrl("https://weibo.com/"), "");
    assert.equal(parseWeiboUrl("hello"), "");
    assert.equal(parseWeiboUrl("https://weibo.com/6105713761"), "");
  });
});
