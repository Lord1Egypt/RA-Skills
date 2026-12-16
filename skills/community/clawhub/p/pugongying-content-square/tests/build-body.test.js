const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { buildBody } = require("../scripts/api/content-square");
const { assertContentSquareOptions } = require("../scripts/validate/content-square");

describe("buildBody", () => {
  it("omits empty strings and zero numbers except type", () => {
    const body = buildBody(
      assertContentSquareOptions({
        type: 2,
        industry: "美妆个护",
        keyword: "",
        sort: 0,
        limit: 10,
      }),
    );
    assert.deepEqual(body, {
      type: 2,
      industry: "美妆个护",
      limit: 10,
    });
  });

  it("keeps type even when 1", () => {
    const body = buildBody(
      assertContentSquareOptions({
        type: 1,
        category: "内容类目#美食",
      }),
    );
    assert.equal(body.type, 1);
    assert.equal(body.category, "内容类目#美食");
    assert.equal(body.limit, undefined);
  });

  it("keeps content_type -1", () => {
    const body = buildBody(
      assertContentSquareOptions({
        type: 2,
        industry: "美妆个护",
        content_type: -1,
      }),
    );
    assert.equal(body.content_type, -1);
  });

  it("defaults missing type to 1", () => {
    const body = buildBody({});
    assert.equal(body.type, 1);
  });
});
