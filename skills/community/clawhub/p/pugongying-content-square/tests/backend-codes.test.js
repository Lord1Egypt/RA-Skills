const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { mapBackendApiError } = require("../scripts/utils/backendCodes");
const { MONTHLY_CONTENT_SQUARE_MAX } = require("../scripts/config/constants");

describe("mapBackendApiError", () => {
  it("maps content-square monthly limit errmsg to PLAN_LIMIT", () => {
    const e = mapBackendApiError(14, "包月TOKEN获取量受限,最多支持10条数据");
    assert.equal(e.code, "PLAN_LIMIT");
    assert.equal(e.noRetry, true);
  });

  it("maps bare 14 to PLAN_LIMIT with content-square fallback", () => {
    const e = mapBackendApiError(14, "");
    assert.equal(e.code, "PLAN_LIMIT");
    assert.match(e.message, new RegExp(String(MONTHLY_CONTENT_SQUARE_MAX)));
  });

  it("maps balance codes", () => {
    assert.equal(mapBackendApiError(15, "").code, "INSUFFICIENT_BALANCE");
    assert.equal(mapBackendApiError(17, "").code, "INSUFFICIENT_BALANCE");
    assert.equal(
      mapBackendApiError(14, "TOKEN余额可能不足，请通过www.guaikei.com充值").code,
      "INSUFFICIENT_BALANCE",
    );
  });

  it("maps rate / daily / auth", () => {
    assert.equal(mapBackendApiError(2, "").code, "RATE_LIMITED");
    assert.equal(mapBackendApiError(18, "").code, "DAILY_LIMIT");
    assert.equal(mapBackendApiError(401, "").name, "AuthError");
    assert.equal(mapBackendApiError(410, "").name, "AuthError");
    assert.equal(mapBackendApiError(405, "").name, "AuthError");
    assert.equal(mapBackendApiError(77, "").name, "AuthError");
  });

  it("keeps pending code 1 for poller", () => {
    const e = mapBackendApiError(1, "处理中, 请稍后");
    assert.equal(e.code, "1");
    assert.equal(e.noRetry, false);
  });

  it("unknown codes and db errcode 16 become API_ERROR", () => {
    const e = mapBackendApiError(99, "奇怪错误");
    assert.equal(e.code, "API_ERROR");
    assert.match(e.message, /errcode=99/);
    const e16 = mapBackendApiError(16, "db error");
    assert.equal(e16.code, "API_ERROR");
  });
});
