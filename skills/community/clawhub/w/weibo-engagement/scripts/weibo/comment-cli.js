#!/usr/bin/env node

const comment = require("../api/comment");
const utils = require("../utils/utils");
const { parseWeiboUrl, assertCommentOptions } = require("../validate/comment");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      required: true,
      desc: "微博链接",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "排序, 0: 按热度(默认), 1: 按时间",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "评论数量, 1-10000",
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
    buildHelp(SCHEMA, "node scripts/weibo/comment-cli.js <微博链接> [选项]", [
      'node scripts/weibo/comment-cli.js --url "https://weibo.com/1234567890/AbCdEfGhI"',
      'node scripts/weibo/comment-cli.js --url "https://m.weibo.cn/detail/1234567890" --sort 1 --limit 20',
      'node scripts/weibo/comment-cli.js --json-args "{\\"url\\":\\"https://weibo.com/detail/1234567890\\",\\"sort\\":0,\\"limit\\":10}"',
    ]) +
      "\n\n注意:\n" +
      "  - 链接须含 weibo.com/ 或 weibo.cn/，长度 1-255。常见形态: weibo.com/uid/mid、weibo.com/detail/mid、weibo.com/status/mid、m.weibo.cn/detail/mid、m.weibo.cn/status/mid\n" +
      "  - 排序只允许 0 或 1。非法排序或数量直接失败，不会改成默认值后继续\n" +
      "  - 数量 1-10000；包月 Token 实际最多 50，超限返回 PLAN_LIMIT",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  prepare(parsed) {
    let { url, sort, limit } = parsed;
    const urlRaw = url;
    url = parseWeiboUrl(url);
    if (!url) {
      throw new CliFail(
        "INVALID_URL",
        "无法识别微博链接。支持 weibo.com/uid/mid、weibo.com/detail/mid、weibo.com/status/mid、m.weibo.cn/detail/mid、m.weibo.cn/status/mid",
        1,
        { command: "comment", url: urlRaw, sort, limit },
        { stderr: false },
      );
    }
    try {
      [sort, limit] = assertCommentOptions(sort, limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "comment",
        url,
        sort,
        limit,
      });
    }
    utils.printInfo(`排序: ${sort}, 数量: ${limit}`);
    return {
      request: { command: "comment", url, sort, limit },
      ctx: { url, sort, limit },
    };
  },
  async execute(tokenValue, prepared) {
    const { url, sort, limit } = prepared.ctx;
    const taskId = await comment.createCommentTask(tokenValue, url, sort, limit);
    utils.printSuccess("评论任务创建成功, 正在获取中...");
    return comment.getCommentTask(tokenValue, url, sort, limit, taskId);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的评论",
  successMessage: "获取评论任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${prepared.ctx.sort}_comment.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `评论任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
