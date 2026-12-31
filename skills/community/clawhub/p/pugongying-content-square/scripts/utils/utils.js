const { formatBeijingTime } = require("./time");

/**
 * 通用工具函数模块
 */

let quietInfo = false;

/** 只在交互终端显示横幅和颜色，管道或宿主采集时输出纯文本。 */
function isInteractive() {
  return process.stderr.isTTY === true;
}

/** dry-run 在非交互环境下不输出 INFO 日志。 */
function setQuietInfo(quiet) {
  quietInfo = quiet === true;
}

function printBanner() {
  if (!isInteractive()) return;
  process.stderr.write("╔════════════════════════════════════════════╗\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("║       蒲公英内容广场数据工具               ║\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("╚════════════════════════════════════════════╝\n");
  process.stderr.write("\n");
}

function printLog(level, message) {
  if (quietInfo && level === "INFO" && !isInteractive()) return;
  const colorMap = {
    INFO: "\x1b[34m",
    SUCCESS: "\x1b[32m",
    WARN: "\x1b[33m",
    ERROR: "\x1b[31m",
  };
  const tty = isInteractive() && !process.env.NO_COLOR;
  const color = tty ? colorMap[level] || "" : "";
  const reset = tty ? "\x1b[0m" : "";
  console.error(
    `${color}[${formatBeijingTime(new Date())}] [${level}] ${message}${reset}`,
  );
}

module.exports = {
  printBanner,
  setQuietInfo,
  printInfo: (msg) => printLog("INFO", msg),
  printSuccess: (msg) => printLog("SUCCESS", msg),
  printError: (msg) => printLog("ERROR", msg),
  printWarn: (msg) => printLog("WARN", msg),
};
