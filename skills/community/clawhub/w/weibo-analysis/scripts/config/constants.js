let version = "unknown";
try {
  const pkg = require("../../package.json");
  if (pkg && typeof pkg.version === "string" && pkg.version) {
    version = pkg.version;
  }
} catch (_) {
  // package.json 缺失时仍应能输出错误信封
}
module.exports = {
  BASE_URL: "www.guaikei.com",
  REQUEST_TIMEOUT: 20000,
  CREATE_MAX_ATTEMPTS: 3,
  RETRY_INTERVAL: 2000,
  POLL_INTERVAL_MAX: 10000,
  MAX_WAIT_DEFAULT: 120,
  MAX_WAIT_MIN: 10,
  MAX_WAIT_MAX: 900,
  VERSION: version,
};
