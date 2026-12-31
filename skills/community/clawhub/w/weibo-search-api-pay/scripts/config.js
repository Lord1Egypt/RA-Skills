const pkg = require("../package.json");

module.exports = {
  SKILL_ID: "weibo-search-api-pay",
  SKILL_VERSION: pkg.version,
  HOST: "www.guaikei.com",
  INVOKE_PATH: "/skillpay/invoke",
  TASK_PATH: "/skillpay/weibo/task",
  POLL_ATTEMPTS: 8,
  POLL_INTERVAL_MS: 3000,
  REQUEST_TIMEOUT_MS: 20000,
  SERVER_RETRY_DELAY_MS: 1000,
  HOT_CATEGORIES: [
    "realtimehot",
    "fun",
    "social",
    "sportnav",
    "lifenav",
    "gamenav",
    "technologynav",
  ],
};
