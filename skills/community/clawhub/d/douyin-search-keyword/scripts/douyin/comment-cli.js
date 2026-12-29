#!/usr/bin/env node

const comment = require("../api/comment");
const log = require("../utils/log");
const utils = require("../utils/utils");
const validator = require("../validate/comment");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "抖音视频/图文URL、v.douyin.com 短链或 aweme_id（与 --id 二选一）",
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
    buildHelp(SCHEMA, "node scripts/douyin/comment-cli.js <url> [选项]", [
      "node scripts/douyin/comment-cli.js https://www.douyin.com/video/xxx",
      "node scripts/douyin/comment-cli.js --url https://www.douyin.com/note/xxx --limit 20",
      "node scripts/douyin/comment-cli.js --url https://v.douyin.com/xxx --limit 20",
      "node scripts/douyin/comment-cli.js -u xxx -l 40",
      'node scripts/douyin/comment-cli.js --json-args "{\\"url\\":\\"https://www.douyin.com/video/xxx\\",\\"limit\\":20}"',
      "node scripts/douyin/comment-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 支持视频/图文链接 / iesdouyin 分享链 / v.douyin.com 短链 / aweme_id(纯数字), 自动剥离 query 参数\n" +
      "  - 数量 1-10000；包月 Token 实际最多 50，超限返回 PLAN_LIMIT\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接\n" +
      "  - Windows cmd.exe 下请使用双引号\n",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  createOk: "获取评论任务创建成功, 正在获取评论中...",
  prepare(parsed) {
    let { url, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "comment",
      });
    }
    const urlRaw = url;
    utils.printInfo(`原始URL: ${urlRaw}`);
    url = validator.parseDouyinAweme(url);
    if (!url) {
      throw new CliFail(
        "INVALID_URL",
        "无法识别视频/图文链接或 aweme_id。支持: https://www.douyin.com/video/xxx、https://www.douyin.com/note/xxx、https://v.douyin.com/xxx, 或直接输入 aweme_id (纯数字)",
        1,
        { command: "comment", url_raw: urlRaw },
      );
    }
    utils.printInfo(`规范后的URL: ${url}`);
    try {
      limit = validator.assertCommentLimit(limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "comment",
        url_raw: urlRaw,
        url: url,
        limit: limit,
      });
    }
    return {
      request: {
        command: "comment",
        url_raw: urlRaw,
        url: url,
        limit: limit,
      },
      ctx: { url, limit },
    };
  },
  create(tokenValue, prepared) {
    return comment.createCommentTask(
      tokenValue,
      prepared.ctx.url,
      prepared.ctx.limit,
    );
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
    return `${startTime}_${log.resourceId(prepared.ctx.url)}_comment.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `获取评论任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
