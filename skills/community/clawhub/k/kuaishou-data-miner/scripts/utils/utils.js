const { formatBeijingTime } = require("./time");

/**
 * 通用工具函数模块
 */

/** 只在交互终端显示横幅和颜色，管道或宿主采集时输出纯文本。 */
function isInteractive() {
  return process.stderr.isTTY === true;
}

function printBanner() {
  if (!isInteractive()) return;
  process.stderr.write("╔════════════════════════════════════════════╗\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("║        📷 快手运营全链路数据工具           ║\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("╚════════════════════════════════════════════╝\n");
  process.stderr.write("\n");
}

function printLog(level, message) {
  const colorMap = {
    INFO: "\x1b[34m",
    SUCCESS: "\x1b[32m",
    WARN: "\x1b[33m",
    ERROR: "\x1b[31m",
  };
  const line = `[${formatBeijingTime(new Date())}] [${level}] ${message}`;
  if (isInteractive() && !process.env.NO_COLOR) {
    console.error(`${colorMap[level] || ""}${line}\x1b[0m`);
  } else {
    console.error(line);
  }
}

module.exports = {
  printBanner,
  printInfo: (msg) => printLog("INFO", msg),
  printSuccess: (msg) => printLog("SUCCESS", msg),
  printError: (msg) => printLog("ERROR", msg),
  printWarn: (msg) => printLog("WARN", msg),
};
