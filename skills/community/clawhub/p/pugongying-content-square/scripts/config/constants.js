/** package.json 为版本权威；此处仅作 package 不可读时的兜底。 */
let version = "1.1.0";
try {
  const pkg = require("../../package.json");
  if (pkg && typeof pkg.version === "string" && pkg.version) {
    version = pkg.version;
  }
} catch (_) {
  // package.json 缺失时仍应能输出错误信封
}

module.exports = {
  /** 请求主机（无协议）；实际走 HTTPS */
  BASE_URL: "www.guaikei.com",
  /** --doctor 探测路径：技能实际调用的同步接口，避免站点根路径 404 被当成服务可用 */
  DOCTOR_PROBE_PATH: "/api/pugongying/blogger-search/filters",
  REQUEST_TIMEOUT: 20000,
  CREATE_MAX_ATTEMPTS: 3,
  RETRY_INTERVAL: 2000,
  POLL_INTERVAL_MAX: 10000,
  MAX_WAIT_DEFAULT: 120,
  MAX_WAIT_MIN: 10,
  MAX_WAIT_MAX: 900,
  VERSION: version,
  /** 与后端 contentSquareMonthlyMax 对齐；包月单次超限 → PLAN_LIMIT */
  MONTHLY_CONTENT_SQUARE_MAX: 10,
  /** 与后端 bloggerSearchMonthlyMax / bloggerSearchPageSize 对齐 */
  MONTHLY_BLOGGER_SEARCH_MAX: 10,
  BLOGGER_SEARCH_PAGE_SIZE: 20,
};
