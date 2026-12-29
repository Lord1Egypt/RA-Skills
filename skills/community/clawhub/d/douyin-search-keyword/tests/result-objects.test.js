const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { processSearchResults } = require("../scripts/api/search");
const { processUserSearchResults } = require("../scripts/api/user-search");
const { processCommentResults } = require("../scripts/api/comment");

describe("result arrays drop non-object items", () => {
  it("search skips null, string, and array elements", () => {
    const out = processSearchResults([
      null,
      "bad",
      ["nested"],
      { aweme_id: "1", author_sec_uid: "MS4wLjABxxx", create_time: 1775434101 },
    ]);
    assert.equal(out.length, 1);
    assert.equal(out[0].aweme_id, "1");
    assert.equal(out[0].author_url, "https://www.douyin.com/user/MS4wLjABxxx");
    assert.equal(typeof out[0].create_time_str, "string");
  });

  it("user-search skips dirty items and still enriches sec_uid", () => {
    const out = processUserSearchResults([
      undefined,
      3,
      { nickname: "a", sec_uid: "MS4wLjAByyy" },
    ]);
    assert.equal(out.length, 1);
    assert.equal(out[0].author_url, "https://www.douyin.com/user/MS4wLjAByyy");
  });

  it("comment skips dirty top-level and reply items", () => {
    const out = processCommentResults([
      null,
      {
        cid: "c1",
        user_sec_uid: "MS4wLjABzzz",
        reply_comment: [null, "x", { cid: "r1", text: "ok" }],
      },
    ]);
    assert.equal(out.length, 1);
    assert.equal(out[0].user_url, "https://www.douyin.com/user/MS4wLjABzzz");
    assert.equal(out[0].reply_comment.length, 1);
    assert.equal(out[0].reply_comment[0].cid, "r1");
  });
});
