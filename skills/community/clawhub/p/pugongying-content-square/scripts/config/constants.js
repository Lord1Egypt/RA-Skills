/** package.json 为版本权威；此处仅作 package 不可读时的兜底。 */
let version = "1.0.0";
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
  REQUEST_TIMEOUT: 20000,
  CREATE_MAX_ATTEMPTS: 3,
  QUERY_MAX_ATTEMPTS: 20,
  RETRY_INTERVAL: 2000,
  VERSION: version,
  /** 与后端 contentSquareMonthlyMax 对齐；包月单次超限 → PLAN_LIMIT */
  MONTHLY_CONTENT_SQUARE_MAX: 10,
};
