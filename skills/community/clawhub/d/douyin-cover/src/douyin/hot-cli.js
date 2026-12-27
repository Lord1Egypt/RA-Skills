#!/usr/bin/env node

const token = require("../utils/token");
const hot = require("../api/hot");
const utils = require("../utils/utils");
const {
  emitError,
  emitEmpty,
  buildSuccessEnvelope,
  finishSuccess,
  emitUncaught,
} = require("../utils/output");
const { handleEarlyFlags, emitDryRun, nonMetaArgs } = require("../utils/cliGates");

function printHelp() {
  process.stderr.write(
    "用法: node src/douyin/hot-cli.js [--dry-run] [--version] [--doctor]\n\n获取抖音热榜当次快照，无需业务参数。\n",
  );
}

/**
 * 主函数 - 获取抖音热榜入口
 */
async function main() {
  const startTime = Date.now();
  const args = process.argv.slice(2);
  if (await handleEarlyFlags(args, "hot")) return;
  if (args.includes("--help") || args.includes("-h")) {
    printHelp();
    return;
  }
  const dry = args.includes("--dry-run");
  const leftover = nonMetaArgs(args).filter((a) => a !== "--dry-run");
  if (leftover.length > 0) {
    printHelp();
    emitError(
      "hot",
      "INVALID_ARGS",
      `热榜不接受业务参数, 收到: ${leftover.join(" ")}`,
      2,
      startTime,
    );
    return;
  }
  if (dry) {
    emitDryRun("hot", { command: "hot" }, startTime);
    return;
  }
  utils.printBanner();

  const tokenValue = token.skillToken(process.env.GUAIKEI_API_TOKEN);
  if (tokenValue === "") {
    emitError(
      "hot",
      "AUTH_REQUIRED",
      "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符",
      3,
      startTime,
    );
    return;
  }
  let hotTask = null;
  try {
    hotTask = await hot.getHotSearch(tokenValue);
  } catch (error) {
    utils.printError(`获取抖音热榜失败: ${error.message}`);
    emitError(
      "hot",
      error.code || "UNKNOWN",
      error.message,
      error.name === "AuthError" ? 3 : 1,
      startTime,
    );
    return;
  }

  if (!hotTask || !Array.isArray(hotTask) || hotTask.length === 0) {
    utils.printInfo("没有找到最新的抖音热榜");
    emitEmpty("没有找到最新的抖音热榜", startTime, { command: "hot" });
    return;
  }

  const finalOutput = buildSuccessEnvelope(
    "获取抖音热榜任务完成",
    startTime,
    { command: "hot" },
    hotTask,
    hotTask.length,
  );
  await finishSuccess(finalOutput, {
    stderrMessage: `抖音热榜任务完成, 共 ${hotTask.length} 条记录`,
  });
}

main().catch((error) => {
  utils.printError(error.message || String(error));
  emitUncaught("hot", error);
});
