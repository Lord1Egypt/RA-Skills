const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { classifyPollError } = require("../scripts/utils/request");
const { ApiError, AuthError, NetworkError, TimeoutError } = require("../scripts/utils/errors");

describe("classifyPollError", () => {
  it("pending on backend code 1", () => {
    assert.equal(classifyPollError(new ApiError("1", "处理中", false)), "pending");
  });

  it("fail on noRetry / AuthError", () => {
    assert.equal(classifyPollError(new ApiError("PLAN_LIMIT", "x", true)), "fail");
    assert.equal(classifyPollError(new AuthError("bad")), "fail");
  });

  it("retry on network / timeout", () => {
    assert.equal(classifyPollError(new NetworkError("down")), "retry");
    assert.equal(classifyPollError(new TimeoutError("slow")), "retry");
  });
});
