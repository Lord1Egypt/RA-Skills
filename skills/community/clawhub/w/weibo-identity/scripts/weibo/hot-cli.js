#!/usr/bin/env node

const hot = require("../api/hot");
const utils = require("../utils/utils");
const { buildHelp } = require("../utils/args");
const { assertHotCategory, HOT_CATEGORIES } = require("../validate/hot");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--category": {
      alias: "-c",
      key: "category",
      type: "string",
      default: "realtimehot",
      desc: "热搜榜: realtimehot 实时(默认), fun 文娱, social 社会, sportnav 体育, lifenav 生活, gamenav ACG, technologynav 科技",
    },
    "--save": {
      key: "save",
      type: "boolean",
      default: false,
      desc: "将完整结果写入本地日志（也可设 GUAIKEI_ENABLE_LOG=1）",
    },
    "--dry-run": {
      key: "dry_run",
      type: "boolean",
      default: false,
      desc: "只校验参数并打印 request，不创建任务",
    },
  },
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/weibo/hot-cli.js [选项]", [
      "node scripts/weibo/hot-cli.js",
      "node scripts/weibo/hot-cli.js --category fun",
      'node scripts/weibo/hot-cli.js --json-args "{\\"category\\":\\"social\\"}"',
    ]) +
      "\n\n注意:\n" +
      `  - 类目只允许: ${HOT_CATEGORIES.join(", ")}\n` +
      "  - 省略 --category 使用 realtimehot；显式非法类目直接失败，不会改成默认榜\n" +
      "  - 热搜是异步任务，进程未退出前不要判定失败",
  );
}

runCommand({
  name: "hot",
  schema: SCHEMA,
  printHelp,
  requireArgs: false,
  failLabel: "获取微博热搜失败",
  prepare(parsed) {
    let category = parsed.category;
    try {
      category = assertHotCategory(category);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "hot",
        category,
      });
    }
    utils.printInfo(`热搜类目: ${category}`);
    return {
      request: { command: "hot", category },
      ctx: { category },
    };
  },
  async execute(tokenValue, prepared) {
    const { category } = prepared.ctx;
    const taskId = await hot.createHotTask(tokenValue, category);
    utils.printSuccess("热搜任务创建成功, 正在获取中...");
    return hot.getHotTask(tokenValue, category, taskId);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到热搜",
  successMessage: "获取微博热搜任务完成",
  successTotal(_prepared, results) {
    return results.length;
  },
  logFilename(prepared, startTime) {
    return `${startTime}_${prepared.ctx.category}_hot.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `热搜任务完成, 共返回 ${envelope.results.length} 条`;
  },
});
