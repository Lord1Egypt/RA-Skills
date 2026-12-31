#!/usr/bin/env node

const comment = require("../api/comment");
const utils = require("../utils/utils");
const validator = require("../validate/url");
const { assertIntegerRange } = require("../validate/keyword");
const { buildHelp } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "快手视频链接或 3x 视频 id（与 --id 二选一）",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
      desc: "评论数量, 1-10000；包月 Token 实际最多 60",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(
      SCHEMA,
      "node scripts/kuaishou/comment-cli.js <视频链接或视频id> [选项]",
      [
        'node scripts/kuaishou/comment-cli.js --url "https://www.kuaishou.com/short-video/3xabc" --limit 40',
        "node scripts/kuaishou/comment-cli.js --url 3xabc --limit 40",
        `node scripts/kuaishou/comment-cli.js --json-args "{\"url\":\"https://www.kuaishou.com/short-video/3xabc\",\"limit\":40}"`,
        "node scripts/kuaishou/comment-cli.js --id 00000000-0000-4000-8000-000000000000",
      ],
    ) +
      "\n\n注意:\n" +
      "  - 这是视频链接或 3x 视频 id，不是博主主页，也不是纯数字 user_id\n" +
      "  - 数量 1-10000；包月 Token 实际最多 60，超限返回 PLAN_LIMIT\n" +
      "  - 数量若不在 1-10000，命令会直接失败，不会改成默认值后继续请求\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接\n",
  );
}

runCommand({
  name: "comment",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取评论失败",
  createOk: "获取评论任务创建成功, 正在查询中...",
  prepare(parsed) {
    let { url, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "comment",
      });
    }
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
    utils.printInfo(`评论数量: ${limit}`);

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
  create(token, prepared) {
    const { url, limit } = prepared.ctx;
    return comment.createCommentTask(token, url, limit);
  },
  getById(token, id) {
    return comment.getCommentTask(token, id);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的评论",
  successMessage: "获取评论任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_comment.json`;
    }
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_comment.json`;
  },
  stderrMessage(_prepared, results) {
    return `获取评论任务完成, 共获取 ${results.length} 条评论`;
  },
});
