#!/usr/bin/env node

const post = require("../api/post");
const utils = require("../utils/utils");
const validator = require("../validate/url");
const { assertChoice, assertIntegerRange } = require("../validate/keyword");
const { buildHelp } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      required: true,
      desc: "TikTok 博主主页、@用户名或 sec_uid",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "排序, 0: 最新(默认), 1: 最热",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
      desc: "作品数量, 1-10000",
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
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/tiktok/post-cli.js <主页或sec_uid> [选项]", [
      'node scripts/tiktok/post-cli.js --url "https://www.tiktok.com/@username" --limit 20',
      "node scripts/tiktok/post-cli.js --url username --sort 1 --limit 20",
      `node scripts/tiktok/post-cli.js --json-args "{\"url\":\"https://www.tiktok.com/@user\",\"limit\":20}"`,
    ]) +
      "\n\n注意:\n" +
      "  - 这是博主主页、@用户名或 MS4w 开头的 sec_uid，不是视频链接，也不是纯数字 aweme_id\n" +
      "  - 不传 --sort 时是 0（最新）。要最热请显式传 --sort 1\n" +
      "  - 搜索的 --sort 1 是最多点赞，不能照搬到这里\n" +
      "  - 排序和数量若不在允许范围内，命令会直接失败，不会改成默认值后继续请求\n" +
      "  - 数量 1-10000；包月 Token 实际最多 30，超限返回 PLAN_LIMIT\n",
  );
}

runCommand({
  name: "post",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取作品失败",
  prepare(parsed) {
    let { url, sort, limit } = parsed;
    const urlRaw = url;

    utils.printInfo(`原始链接: ${urlRaw}`);
    try {
      url = validator.resolveProfileUrl(url);
    } catch (error) {
      throw new CliFail("INVALID_URL", error.message, 1, {
        command: "post",
        url_raw: urlRaw,
      });
    }
    utils.printInfo(`规范后的链接: ${url}`);
    try {
      sort = assertChoice(sort, [0, 1], "排序 sort");
      limit = assertIntegerRange(limit, 1, 10000, "作品数量 limit");
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "post",
        url_raw: urlRaw,
        url,
        sort,
        limit,
      });
    }
    utils.printInfo(`排序: ${sort}, 数量: ${limit}`);

    return {
      request: {
        command: "post",
        url_raw: urlRaw,
        url,
        sort,
        limit,
      },
      ctx: { url, sort, limit },
    };
  },
  async execute(token, prepared) {
    const { url, sort, limit } = prepared.ctx;
    const taskId = await post.createPostTask(token, url, sort, limit);
    utils.printSuccess("获取作品任务创建成功, 正在查询中...");
    return post.getPostTask(token, url, sort, limit, taskId);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到作品",
  successMessage: "获取作品任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_post.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `获取作品任务完成, 共 ${envelope.results.length} 条结果`;
  },
});
