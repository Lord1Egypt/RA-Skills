#!/usr/bin/env node

const comment = require("../api/comment");
const utils = require("../utils/utils");
const {
  parseWeiboUrl,
  assertCommentOptions,
  COMMENT_URL_MESSAGE,
} = require("../validate/comment");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "微博正文链接、t.cn 短链或数字 mid（与 --id 二选一）",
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
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/weibo/comment-cli.js <微博链接或mid> [选项]", [
      'node scripts/weibo/comment-cli.js --url "https://weibo.com/1234567890/AbCdEfGhI"',
      'node scripts/weibo/comment-cli.js --url "5369045752217697" --sort 0 --limit 10',
      'node scripts/weibo/comment-cli.js --url "https://m.weibo.cn/detail/1234567890" --sort 1 --limit 20',
      'node scripts/weibo/comment-cli.js --url "https://t.cn/A6xxxx"',
      'node scripts/weibo/comment-cli.js --json-args "{\\"url\\":\\"https://weibo.com/detail/1234567890\\",\\"sort\\":0,\\"limit\\":10}"',
      "node scripts/weibo/comment-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 支持数字 mid、https://t.cn/*，以及 weibo.com/uid/mid、weibo.com/detail/mid、weibo.com/status/mid、m.weibo.cn/detail/mid、m.weibo.cn/status/mid。长度 1-255。主页链接走 post，不要当评论\n" +
      "  - 排序只允许 0 或 1。非法排序或数量直接失败，不会改成默认值后继续\n" +
      "  - 数量 1-10000；包月 Token 实际最多 50，超限返回 PLAN_LIMIT\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接或 mid",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  createOk: "评论任务创建成功, 正在获取中...",
  prepare(parsed) {
    let { url, sort, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "comment",
      });
    }
    const urlRaw = url;
    url = parseWeiboUrl(url);
    if (!url) {
      throw new CliFail(
        "INVALID_URL",
        COMMENT_URL_MESSAGE,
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
  create(tokenValue, prepared) {
    const { url, sort, limit } = prepared.ctx;
    return comment.createCommentTask(tokenValue, url, sort, limit);
  },
  getById(tokenValue, id) {
    return comment.getCommentTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的评论",
  successMessage: "获取评论任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_comment.json`;
    }
    return `${startTime}_${prepared.ctx.sort}_comment.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `评论任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
