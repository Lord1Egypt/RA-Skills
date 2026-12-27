#!/usr/bin/env node

const comment = require("../api/comment");
const utils = require("../utils/utils");
const validator = require("../validate/url");
const { assertIntegerRange } = require("../validate/keyword");
const { buildHelp } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      required: true,
      desc: "TikTok 视频链接或数字 aweme_id",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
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
    buildHelp(
      SCHEMA,
      "node scripts/tiktok/comment-cli.js <视频链接或aweme_id> [选项]",
      [
        'node scripts/tiktok/comment-cli.js --url "https://www.tiktok.com/@username/video/1234567890123456789" --limit 40',
        "node scripts/tiktok/comment-cli.js --url 1234567890123456789 --limit 40",
        `node scripts/tiktok/comment-cli.js --json-args "{\"url\":\"https://www.tiktok.com/@user/video/123\",\"limit\":40}"`,
      ],
    ) +
      "\n\n注意:\n" +
      "  - 这是视频链接或纯数字 aweme_id，不是博主主页，也不是 MS4w 开头的 sec_uid\n" +
      "  - vm、vt、/t/ 短链和 /photo/ 图文链接不能用，请换成标准视频链接或数字 id\n" +
      "  - 数量若不在允许范围内，命令会直接失败，不会改成默认值后继续请求\n" +
      "  - 数量 1-10000；包月 Token 实际最多 40，超限返回 PLAN_LIMIT\n",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  prepare(parsed) {
    let { url, limit } = parsed;
    const urlRaw = url;

    utils.printInfo(`原始链接: ${urlRaw}`);
    try {
      url = validator.resolveVideoUrl(url);
    } catch (error) {
      throw new CliFail("INVALID_URL", error.message, 1, {
        command: "comment",
        url_raw: urlRaw,
      });
    }
    utils.printInfo(`规范后的链接: ${url}`);
    try {
      limit = assertIntegerRange(limit, 1, 10000, "评论数量 limit");
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "comment",
        url_raw: urlRaw,
        url,
        limit,
      });
    }
    utils.printInfo(`数量: ${limit}`);

    return {
      request: {
        command: "comment",
        url_raw: urlRaw,
        url,
        limit,
      },
      ctx: { url, limit },
    };
  },
  async execute(token, prepared) {
    const { url, limit } = prepared.ctx;
    const taskId = await comment.createCommentTask(token, url, limit);
    utils.printSuccess("获取评论任务创建成功, 正在查询中...");
    return comment.getCommentTask(token, url, limit, taskId);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到评论",
  successMessage: "获取评论任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_comment.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `获取评论任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
