const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const {
  normalizeUrl,
  isProfileUrl,
  isVideoUrl,
  resolveProfileUrl,
  resolveVideoUrl,
  url2Name,
} = require("../scripts/validate/url");
const {
  normalizeKeyword,
  isKeywordValid,
  assertSearchOptions,
  assertChoice,
  assertIntegerRange,
} = require("../scripts/validate/keyword");

const videoId = "3xabc";
const videoUrl = `https://www.kuaishou.com/short-video/${videoId}`;
const profileUrl = "https://www.kuaishou.com/profile/3xuser";
const userId = "123456";

describe("url kind gates", () => {
  it("profile accepts numeric user_id and profile path; rejects video", () => {
    assert.equal(isProfileUrl(userId), true);
    assert.equal(isProfileUrl(profileUrl), true);
    assert.equal(isProfileUrl(videoUrl), false);
    assert.equal(isProfileUrl(videoId), false);
  });

  it("video accepts 3x id and short-video path; rejects profile / user_id", () => {
    assert.equal(isVideoUrl(videoId), true);
    assert.equal(isVideoUrl(videoUrl), true);
    assert.equal(isVideoUrl(profileUrl), false);
    assert.equal(isVideoUrl(userId), false);
  });

  it("resolveProfileUrl normalizes host and keeps numeric id", () => {
    assert.equal(resolveProfileUrl(userId), userId);
    assert.equal(
      resolveProfileUrl("https://kuaishou.com/profile/3xuser?foo=1"),
      profileUrl,
    );
    assert.throws(() => resolveProfileUrl(videoUrl));
    assert.throws(() => resolveProfileUrl(videoId));
  });

  it("resolveVideoUrl keeps 3x id and short-video path", () => {
    assert.equal(resolveVideoUrl(videoId), videoId);
    assert.equal(resolveVideoUrl(`${videoUrl}?foo=1`), videoUrl);
    assert.throws(() => resolveVideoUrl(profileUrl));
    assert.throws(() => resolveVideoUrl(userId));
  });

  it("normalizeUrl upgrades http, adds www, strips query", () => {
    assert.equal(
      normalizeUrl("http://kuaishou.com/short-video/3xabc?x=1"),
      videoUrl,
    );
    assert.equal(normalizeUrl(userId), userId);
    assert.equal(normalizeUrl(videoId), videoId);
  });

  it("url2Name maps profile / video / short hosts", () => {
    assert.match(url2Name(profileUrl), /profile_/);
    assert.match(url2Name(videoUrl), /video_/);
    assert.match(url2Name("https://v.kuaishou.com/abc"), /short_/);
  });
});

describe("keyword", () => {
  it("normalizes whitespace", () => {
    assert.equal(normalizeKeyword("  AI   教程  "), "AI 教程");
  });

  it("rejects link-like / special chars / empty; accepts 1-50", () => {
    assert.equal(isKeywordValid("https://www.kuaishou.com"), false);
    assert.equal(isKeywordValid("www.example.com"), false);
    assert.equal(isKeywordValid("bad<"), false);
    assert.equal(isKeywordValid(""), false);
    assert.equal(isKeywordValid("AI"), true);
    assert.equal(isKeywordValid("a".repeat(50)), true);
    assert.equal(isKeywordValid("a".repeat(51)), false);
  });

  it("assertSearchOptions rejects illegal enum, accepts defaults", () => {
    assert.throws(() => assertSearchOptions(9, 0, 0, 10));
    assert.throws(() => assertSearchOptions(0, 2, 0, 10));
    assert.throws(() => assertSearchOptions(0, 0, 9, 10));
    assert.deepEqual(assertSearchOptions(2, 7, 1, 20), [2, 7, 1, 20]);
  });

  it("assertChoice / assertIntegerRange bounds", () => {
    assert.equal(assertChoice(1, [0, 1], "sort"), 1);
    assert.throws(() => assertChoice(2, [0, 1], "sort"));
    assert.equal(assertIntegerRange(0, 0, 10000, "limit"), 0);
    assert.equal(assertIntegerRange(10000, 1, 10000, "limit"), 10000);
    assert.throws(() => assertIntegerRange(-1, 0, 10000, "limit"));
    assert.throws(() => assertIntegerRange(0, 1, 10000, "limit"));
  });
});
