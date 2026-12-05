const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { mapBackendApiError } = require("../src/utils/backendCodes");

describe("mapBackendApiError", () => {
  it("maps bare 14 to PLAN_LIMIT", () => {
    const e = mapBackendApiError(14, "");
    assert.equal(e.code, "PLAN_LIMIT");
    assert.equal(e.noRetry, true);
  });
  it("maps 15 to INSUFFICIENT_BALANCE", () => {
    const e = mapBackendApiError(15, "余额可能不足");
    assert.equal(e.code, "INSUFFICIENT_BALANCE");
  });
  it("maps 410 Gone to AuthError", () => {
    const e = mapBackendApiError(410, "Gone");
    assert.equal(e.name, "AuthError");
    assert.equal(e.code, "AUTH_ERROR");
  });
  it("maps 405 to AuthError", () => {
    const e = mapBackendApiError(405, "Method Not Allowed");
    assert.equal(e.name, "AuthError");
  });
  it("maps unknown code to API_ERROR", () => {
    const e = mapBackendApiError(999, "weird");
    assert.equal(e.code, "API_ERROR");
  });
  it("maps 18 to DAILY_LIMIT", () => {
    const e = mapBackendApiError(18, "");
    assert.equal(e.code, "DAILY_LIMIT");
  });
});

const { classifyPollError } = require("../src/utils/request");

describe("poll pending errcode 1", () => {
  it("maps 1 to code \"1\" and classifyPollError pending", () => {
    const e = mapBackendApiError(1, "处理中, 请稍后");
    assert.equal(e.code, "1");
    assert.equal(e.noRetry, false);
    assert.equal(classifyPollError(e), "pending");
  });
});
