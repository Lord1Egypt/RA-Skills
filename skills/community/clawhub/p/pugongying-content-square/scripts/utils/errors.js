/**
 * 统一错误。noRetry 为 true 时不再重试。
 */

class SkillError extends Error {
  constructor(code, message, noRetry = false) {
    super(message);
    this.code = code;
    this.name = "SkillError";
    this.noRetry = noRetry;
    Error.captureStackTrace(this, this.constructor);
  }
}

class ApiError extends SkillError {
  constructor(code, message, noRetry = false) {
    super(code, message, noRetry);
    this.name = "ApiError";
  }
}

class NetworkError extends SkillError {
  constructor(message) {
    super("NETWORK_ERROR", message);
    this.name = "NetworkError";
  }
}

class TimeoutError extends SkillError {
  constructor(message) {
    super("TIMEOUT", message);
    this.name = "TimeoutError";
  }
}

class AuthError extends SkillError {
  constructor(message) {
    super("AUTH_ERROR", message);
    this.name = "AuthError";
  }
}

/** 信封允许的稳定 error_code，与 assets/output_envelope.schema.json 一致。 */
const ERROR_CODES = [
  "OK",
  "DRY_RUN_OK",
  "DOCTOR_OK",
  "DOCTOR_FAIL",
  "NO_MATCH",
  "INVALID_ARGS",
  "AUTH_REQUIRED",
  "AUTH_ERROR",
  "PLAN_LIMIT",
  "INSUFFICIENT_BALANCE",
  "RATE_LIMITED",
  "DAILY_LIMIT",
  "TIMEOUT",
  "NETWORK_ERROR",
  "HTTP_5xx",
  "API_ERROR",
  "UNKNOWN",
];
const ERROR_CODE_SET = new Set(ERROR_CODES);
const HTTP_CODE_PATTERN = "^HTTP_[1-5][0-9]{2}$";
const HTTP_CODE_RE = new RegExp(HTTP_CODE_PATTERN);

/**
 * 信封 error_code 收口：轮询中间态 "1" → TIMEOUT，其它数字码 → API_ERROR；
 * 未登记的码（如 Node 的 ENOENT）→ UNKNOWN。
 * @param {unknown} code
 * @returns {string}
 */
function publicErrorCode(code) {
  const c = code == null || code === "" ? "UNKNOWN" : String(code);
  if (c === "1") return "TIMEOUT";
  if (/^\d+$/.test(c)) return "API_ERROR";
  if (ERROR_CODE_SET.has(c) || HTTP_CODE_RE.test(c)) return c;
  return "UNKNOWN";
}

module.exports = {
  SkillError,
  ApiError,
  NetworkError,
  TimeoutError,
  AuthError,
  publicErrorCode,
  ERROR_CODES,
  HTTP_CODE_PATTERN,
};
