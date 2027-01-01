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
      desc: "笔记链接或笔记 id",
    },
    "--expired_at": {
      alias: "-e",
      key: "expired_at",
      type: "string",
      desc: "1-2190 天(约6年), 或 YYYY-MM-DD HH:mm:ss(不早于2000、不能未来); 勿传Unix时间戳; 不传则按近6年换算",
    },
    "--expire": {
      key: "expired_at",
      type: "string",
      desc: "同 --expired_at",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 9,
      transform: (v) => Number(v),
      desc: "评论数量, 1-10000；包月现行最多 9（历史包月或可至 20）",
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

const URL_MESSAGE =
  "无法识别笔记链接。支持: https://www.xiaohongshu.com/explore/{id}、https://www.xiaohongshu.com/discovery/item/{id}、https://xhslink.com/o/*、https://xhslink.cn/o/*、https://xhslink.com/m/*、https://xhslink.cn/m/*，或 24 位笔记 id";

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node src/xiaohongshu/comment-cli.js <笔记链接> [选项]", [
      'node src/xiaohongshu/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --limit 9',
      'node src/xiaohongshu/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --expired_at 30',
      'node src/xiaohongshu/comment-cli.js --url "https://www.xiaohongshu.com/explore/xxx" --expired_at "2026-10-01 12:00:00"',
      `node src/xiaohongshu/comment-cli.js --json-args "{\"url\":\"https://www.xiaohongshu.com/explore/xxx\",\"limit\":9}"`,
    ]) +
      "\r\n\r\n注意:\r\n" +
      "  - 这是笔记链接，不是博主主页链接\r\n" +
      "  - 支持 explore / discovery/item / xhslink 短链 / 24 位笔记 id；可整段粘贴 App 分享文案，自动抽链\r\n" +
      "  - --expired_at 为 1-2190 天(约6年)或 YYYY-MM-DD HH:mm:ss(不早于2000、不能未来)；勿传 Unix 时间戳；不传则按北京时间近 6 年换算，创建和查询共用\r\n" +
      "  - 数量 1-10000；包月现行最多 9（历史包月或可至 20），超限返回 PLAN_LIMIT\r\n" +
      "  - 天数和数量若不合法，命令会直接失败，不会改成默认值后继续请求\r\n",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  prepare(parsed) {
    let { url, expired_at: expiredAt, limit } = parsed;
    const urlRaw = url;

    utils.printInfo(`原始链接: ${urlRaw}`);
    if (!validator.isCommentUrl(url)) {
      throw new CliFail("INVALID_URL", URL_MESSAGE, 1, {
        command: "comment",
        url_raw: urlRaw,
      });
    }
    url = validator.normalizeUrl(url);
    utils.printInfo(`规范后的链接: ${url}`);

    try {
      expiredAt = validator.assertExpiredAt(expiredAt);
      if (expiredAt === undefined) expiredAt = validator.defaultExpiredAt();
      limit = assertIntegerRange(limit, 1, 10000, "评论数量 limit");
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "comment",
        url_raw: urlRaw,
        url,
        expired_at: expiredAt,
        limit,
      });
    }
    utils.printInfo(`评论时间过滤: ${expiredAt}`);
    utils.printInfo(`评论数量限制: ${limit}`);

    const request = { command: "comment", url_raw: urlRaw, url, limit };
    if (expiredAt !== undefined) request.expired_at = expiredAt;

    return {
      request,
      ctx: { url, expiredAt, limit },
    };
  },
  async execute(token, prepared) {
    const { url, expiredAt, limit } = prepared.ctx;
    const taskId = await comment.createCommentTask(
      token,
      url,
      expiredAt,
      limit,
    );
    utils.printSuccess("评论任务创建成功, 正在获取中...");
    return comment.getCommentTask(token, url, expiredAt, limit, taskId);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的评论",
  successMessage: "评论任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_comment.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `评论任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
