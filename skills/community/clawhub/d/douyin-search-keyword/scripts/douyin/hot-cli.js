#!/usr/bin/env node

const hot = require("../api/hot");
const utils = require("../utils/utils");
const { buildHelp } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { assertHotCategory, HOT_CATEGORIES } = require("../validate/hot");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--category": {
      alias: "-c",
      key: "category",
      type: "string",
      default: "default",
      desc: "热榜类目: default 热点(默认), seeding 种草, fun 娱乐, social 社会, challenge 挑战",
    },
    ...commonTaskFlags(),
  },
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/douyin/hot-cli.js [选项]", [
      "node scripts/douyin/hot-cli.js",
      "node scripts/douyin/hot-cli.js --category fun",
      'node scripts/douyin/hot-cli.js --json-args "{\\"category\\":\\"social\\"}"',
      "node scripts/douyin/hot-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      `  - 类目只允许: ${HOT_CATEGORIES.join(", ")}\n` +
      "  - 省略 --category 使用 default；显式非法类目直接失败，不会改成默认榜\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带 --category\n" +
      "  - 热榜是异步任务，进程未退出前不要判定失败",
  );
}

runCommand({
  name: "hot",
  schema: SCHEMA,
  printHelp,
  requireArgs: false,
  failLabel: "获取抖音热榜失败",
  createOk: "热榜任务创建成功, 正在获取中...",
  prepare(parsed) {
    let category = parsed.category;
    try {
      category = assertHotCategory(category);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "hot",
        category: category,
      });
    }
    utils.printInfo(`热榜类目: ${category}`);
    return {
      request: { command: "hot", category },
      ctx: { category },
    };
  },
  create(tokenValue, prepared) {
    return hot.createHotTask(tokenValue, prepared.ctx.category);
  },
  getById(tokenValue, id) {
    return hot.getHotTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到热榜",
  successMessage: "获取抖音热榜任务完成",
  successTotal(_prepared, results) {
    return results.length;
  },
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_hot.json`;
    }
    return `${startTime}_${prepared.ctx.category}_hot.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `抖音热榜任务完成, 共返回 ${envelope.results.length} 条`;
  },
});
