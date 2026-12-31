const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { classifyPollError } = require("../scripts/utils/request");
const {
  ApiError,
  AuthError,
  NetworkError,
  TimeoutError,
  publicErrorCode,
} = require("../scripts/utils/errors");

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

describe("publicErrorCode", () => {
  it("maps internal numeric codes so envelopes stay on the closed enum", () => {
    assert.equal(publicErrorCode("1"), "TIMEOUT");
    assert.equal(publicErrorCode(1), "TIMEOUT");
    assert.equal(publicErrorCode("16"), "API_ERROR");
    assert.equal(publicErrorCode("PLAN_LIMIT"), "PLAN_LIMIT");
    assert.equal(publicErrorCode("HTTP_404"), "HTTP_404");
    assert.equal(publicErrorCode("HTTP_418"), "HTTP_418");
    assert.equal(publicErrorCode("HTTP_5xx"), "HTTP_5xx");
    assert.equal(publicErrorCode("ENOENT"), "UNKNOWN");
    assert.equal(publicErrorCode("PATH_INVALID"), "UNKNOWN");
    assert.equal(publicErrorCode(""), "UNKNOWN");
    assert.equal(publicErrorCode(undefined), "UNKNOWN");
  });
});
