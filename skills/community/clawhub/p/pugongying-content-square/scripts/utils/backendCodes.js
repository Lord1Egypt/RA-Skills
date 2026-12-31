/**
 * 后端数字 errcode → Skill 稳定 error_code（稳定码，不把裸数字透出给信封）。
 * 内容广场：包月超限多为 14 +「获取量受限」文案；余额 / 频控 / 日限 / 鉴权与平台其它接口共用码表。
 * 注意：业务 errcode 410 = TOKEN 状态异常，不是「接口下线 / 任务过期」。
 */
const { ApiError, AuthError } = require("./errors");
const { MONTHLY_CONTENT_SQUARE_MAX } = require("../config/constants");

const PLAN_LIMIT_RE =
  /包月TOKEN|获取量受限|搜索量受限|作品量受限|评论量受限|最多支持\d+条/;
// 匹配上游 errmsg（可能含域名），仅作分类，不向用户复述域名
const BALANCE_RE = /余额可能不足|TOKEN余额|请通过www\.guaikei\.com充值/;
const RATE_RE = /短时间内请勿提交过多/;
const DAY_LIMIT_RE = /今日消费已达每日上限|每日消费限额|每日上限/;
const TOKEN_DISABLED_RE = /^Gone$/i;
const TOKEN_EXPIRED_RE = /TOKEN已过期|请通过www\.guaikei\.com延期/;
const FEATURE_CLOSED_RE = /^Method Not Allowed$/i;

const PLAN_LIMIT_FALLBACK =
  `当前 TOKEN 套餐单次条数超限（蒲公英内容广场、找博主包月单次均最多 ${MONTHLY_CONTENT_SQUARE_MAX} 条）。请降低 --limit，或升级按量套餐`;

const TOKEN_DISABLED_MSG =
  "GUAIKEI_API_TOKEN 已停用或状态异常，请检查 TOKEN 或联系客服（不是接口下线）";
const FEATURE_CLOSED_MSG =
  "当前 TOKEN 未开通该接口权限，请开通对应能力后重试";
const TOKEN_EXPIRED_MSG = "TOKEN 已过期，请延期后重试";

/**
 * @param {number} errcode
 * @param {string} [errmsg]
 * @returns {ApiError|AuthError}
 */
function mapBackendApiError(errcode, errmsg) {
  const msg = (errmsg && String(errmsg).trim()) || "";

  if (PLAN_LIMIT_RE.test(msg)) {
    return new ApiError("PLAN_LIMIT", msg || PLAN_LIMIT_FALLBACK, true);
  }

  // 15/17=余额类；部分接口 14 也可能带余额文案
  if (errcode === 15 || errcode === 17 || BALANCE_RE.test(msg)) {
    return new ApiError(
      "INSUFFICIENT_BALANCE",
      msg || "TOKEN 余额可能不足，请充值后重试",
      true,
    );
  }

  // 包月超限：errcode 14（errmsg 缺失时仍稳定）；16 为入库失败，不误报 PLAN_LIMIT
  if (errcode === 14) {
    return new ApiError("PLAN_LIMIT", msg || PLAN_LIMIT_FALLBACK, true);
  }

  if (errcode === 2 || RATE_RE.test(msg)) {
    return new ApiError(
      "RATE_LIMITED",
      msg || "短时间内请勿提交过多任务，请稍后重试",
      true,
    );
  }

  if (errcode === 18 || DAY_LIMIT_RE.test(msg)) {
    return new ApiError(
      "DAILY_LIMIT",
      msg || "今日消费已达每日上限，请明日再试，或调整每日消费限额",
      true,
    );
  }

  if (errcode === 401 || errcode === 403) {
    const e = new AuthError(
      "GUAIKEI_API_TOKEN 无效，请检查环境变量或联系客服",
    );
    e.noRetry = true;
    return e;
  }

  if (errcode === 410 || TOKEN_DISABLED_RE.test(msg)) {
    const e = new AuthError(TOKEN_DISABLED_MSG);
    e.noRetry = true;
    return e;
  }

  if (errcode === 405 || FEATURE_CLOSED_RE.test(msg)) {
    const e = new AuthError(FEATURE_CLOSED_MSG);
    e.noRetry = true;
    return e;
  }

  if (errcode === 77 || TOKEN_EXPIRED_RE.test(msg)) {
    const e = new AuthError(msg || TOKEN_EXPIRED_MSG);
    e.noRetry = true;
    return e;
  }

  // 查询未完成：errcode 1。保留 code "1"，轮询把它当成处理中，次数用尽再变成 TIMEOUT
  if (errcode === 1) {
    return new ApiError("1", msg || "处理中, 请稍后", false);
  }

  const detail = msg
    ? `${msg}（上游 errcode=${errcode}）`
    : `上游返回未映射业务码 errcode=${errcode}`;
  return new ApiError("API_ERROR", detail, errcode >= 10);
}

module.exports = {
  mapBackendApiError,
  PLAN_LIMIT_RE,
  BALANCE_RE,
  RATE_RE,
  DAY_LIMIT_RE,
};
