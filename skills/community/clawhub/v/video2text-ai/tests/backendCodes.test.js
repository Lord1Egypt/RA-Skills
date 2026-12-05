const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { mapBackendApiError } = require("../scripts/utils/backendCodes");
const { classifyPollError } = require("../scripts/utils/request");
const { ApiError } = require("../scripts/utils/errors");

describe("mapBackendApiError", () => {
  it("maps prompt too long", () => {
    const e = mapBackendApiError(14, "提示词不能超过1000个字符");
    assert.equal(e.code, "PROMPT_TOO_LONG");
    assert.equal(e.noRetry, true);
  });

  it("maps plan limit by errmsg", () => {
    const e = mapBackendApiError(2, "次数不足");
    assert.equal(e.code, "PLAN_LIMIT");
  });

  it("maps daily limit", () => {
    const e = mapBackendApiError(18, "今日消费已达每日上限");
    assert.equal(e.code, "DAILY_LIMIT");
  });
});

describe("classifyPollError", () => {
  it("treats code 1 as pending", () => {
    assert.equal(
      classifyPollError(new ApiError("1", "处理中, 请稍后", false)),
      "pending",
    );
  });

  it("treats processing message as pending", () => {
    assert.equal(
      classifyPollError(new ApiError("1", "处理中", false)),
      "pending",
    );
  });

  it("fails noRetry ApiError", () => {
    assert.equal(
      classifyPollError(new ApiError("PLAN_LIMIT", "次数不足", true)),
      "fail",
    );
  });

  it("retries HTTP_5xx", () => {
    assert.equal(
      classifyPollError(new ApiError("HTTP_5xx", "请求失败, 状态码: 502", false)),
      "retry",
    );
  });
});
