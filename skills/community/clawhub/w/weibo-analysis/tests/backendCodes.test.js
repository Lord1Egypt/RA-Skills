const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { mapBackendApiError } = require("../scripts/utils/backendCodes");

describe("mapBackendApiError", () => {
  it("maps monthly copy 14 to PLAN_LIMIT", () => {
    const e = mapBackendApiError(14, "包月TOKEN搜索量受限,最多支持30条数据");
    assert.equal(e.code, "PLAN_LIMIT");
    assert.equal(e.noRetry, true);
  });
  it("maps bare 14 to API_ERROR", () => {
    const e = mapBackendApiError(14, "");
    assert.equal(e.code, "API_ERROR");
    assert.equal(e.noRetry, true);
  });
  it("maps post parse-fail 14 without monthly copy to API_ERROR", () => {
    const e = mapBackendApiError(14, "invalid character");
    assert.equal(e.code, "API_ERROR");
  });
  it("maps 12 获取失败 to TASK_FAILED", () => {
    const e = mapBackendApiError(12, "获取失败");
    assert.equal(e.code, "TASK_FAILED");
    assert.equal(e.noRetry, true);
  });
  it("maps 12 任务id错误 to INVALID_ARGS", () => {
    const e = mapBackendApiError(12, "任务id错误");
    assert.equal(e.code, "INVALID_ARGS");
    assert.equal(e.noRetry, true);
  });
  it("maps 12 请提供url to INVALID_ARGS", () => {
    const e = mapBackendApiError(12, "请提供url");
    assert.equal(e.code, "INVALID_ARGS");
  });
  it("maps 12 搜索类型无效 to INVALID_ARGS", () => {
    const e = mapBackendApiError(12, "搜索类型无效,仅支持 1-7");
    assert.equal(e.code, "INVALID_ARGS");
  });
  it("maps 12 热搜类目无效 to INVALID_ARGS", () => {
    const e = mapBackendApiError(
      12,
      "热搜类目无效,仅支持 realtimehot/fun/social/sportnav/lifenav/gamenav/technologynav",
    );
    assert.equal(e.code, "INVALID_ARGS");
  });
  it("maps bare 12 to API_ERROR", () => {
    const e = mapBackendApiError(12, "");
    assert.equal(e.code, "API_ERROR");
  });
  it("maps 13 to API_ERROR", () => {
    const e = mapBackendApiError(13, "json unmarshal");
    assert.equal(e.code, "API_ERROR");
    assert.equal(e.noRetry, true);
  });
  it("maps 15 to INSUFFICIENT_BALANCE", () => {
    const e = mapBackendApiError(15, "余额可能不足");
    assert.equal(e.code, "INSUFFICIENT_BALANCE");
  });
  it("maps 410 to AuthError", () => {
    const e = mapBackendApiError(410, "Gone");
    assert.equal(e.name, "AuthError");
  });
  it("maps unknown to API_ERROR", () => {
    assert.equal(mapBackendApiError(999, "x").code, "API_ERROR");
  });
});

const { classifyPollError } = require("../scripts/utils/request");

describe("poll pending errcode 1", () => {
  it("maps 1 to code \"1\" and classifyPollError pending", () => {
    const e = mapBackendApiError(1, "处理中, 请稍后");
    assert.equal(e.code, "1");
    assert.equal(e.noRetry, false);
    assert.equal(classifyPollError(e), "pending");
  });
  it("maps TASK_FAILED as poll fail", () => {
    const e = mapBackendApiError(12, "获取失败");
    assert.equal(classifyPollError(e), "fail");
  });
  it("maps bad task id as poll fail", () => {
    const e = mapBackendApiError(12, "任务id错误");
    assert.equal(classifyPollError(e), "fail");
  });
});
