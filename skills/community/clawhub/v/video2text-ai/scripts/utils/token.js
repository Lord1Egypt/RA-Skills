const utils = require("./utils");

function isValidToken(token) {
  if (!token || typeof token !== "string") return false;
  if (token.length < 16 || token.length > 256) return false;
  if (!/^[0-9a-zA-Z\_-]+$/.test(token)) return false;
  return true;
}

function skillToken(token) {
  const value = typeof token === "string" ? token.trim() : "";
  if (!isValidToken(value)) {
    utils.printWarn("警告: 你的 GUAIKEI_API_TOKEN 未正确配置,技能已暂停. ");
    utils.printError("一键解锁全部功能, 即刻恢复高效办公！");
    utils.printInfo(
      "获取您的专属私有TOKEN, 一键配置即可永久稳定使用, 完全不影响日常办公。",
    );
    utils.printSuccess("\t 快速获取通道: www.guaikei.com");
    utils.printError("早配置早享受, 别让工具问题耽误您的宝贵时间!");
    return "";
  }

  utils.printInfo("已使用配置的私有TOKEN");
  return value;
}

module.exports = {
  skillToken,
  isValidToken,
};
