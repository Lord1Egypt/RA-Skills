const { formatBeijingTime } = require("./time");

/**
 * 通用工具函数模块
 */

/** 只在交互终端显示横幅和颜色，管道或宿主采集时输出纯文本。 */
function isInteractive() {
  return process.stderr.isTTY === true;
}

/**
 * 打印横幅信息
 * @description 在控制台显示抖音搜索关键词的ASCII艺术横幅
 */
function printBanner() {
  if (!isInteractive()) return;
  process.stderr.write("╔════════════════════════════════════════════╗\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("║          🎬 抖音数据智能分析助手            ║\n");
  process.stderr.write("║                                            ║\n");
  process.stderr.write("╚════════════════════════════════════════════╝\n");
  process.stderr.write("\n");
}

/**
 * 打印带颜色的日志信息
 * @param {string} level - 日志级别 (INFO|SUCCESS|WARN|ERROR)
 * @param {string} message - 日志消息内容
 */
function printLog(level, message) {
  message = String(message ?? "");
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
  /**
   * 打印信息日志(蓝色)
   */
  printInfo: (msg) => printLog("INFO", msg),
  /**
   * 打印成功日志(绿色)
   */
  printSuccess: (msg) => printLog("SUCCESS", msg),
  /**
   * 打印错误日志(红色)
   */
  printError: (msg) => printLog("ERROR", msg),
  /**
   * 打印警告日志(黄色)
   */
  printWarn: (msg) => printLog("WARN", msg),
};
