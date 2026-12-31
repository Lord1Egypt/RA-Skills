#!/usr/bin/env node

const post = require("../api/post");
const utils = require("../utils/utils");
const validator = require("../validate/url");
const { assertChoice, assertIntegerRange } = require("../validate/keyword");
const { buildHelp } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "快手博主主页链接或数字 user_id（与 --id 二选一）",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 1,
      transform: (v) => Number(v),
      desc: "排序, 0: 最新, 1: 最热(默认)",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
      desc: "作品数量, 0-10000；包月 Token 实际最多 50；0 表示只取博主信息和互动数据",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(
      SCHEMA,
      "node scripts/kuaishou/post-cli.js <博主主页或user_id> [选项]",
      [
        'node scripts/kuaishou/post-cli.js --url "https://www.kuaishou.com/profile/3xabc" --limit 20',
        "node scripts/kuaishou/post-cli.js --url 123456 --sort 0 --limit 20",
        "node scripts/kuaishou/post-cli.js --url 123456 --limit 0",
        `node scripts/kuaishou/post-cli.js --json-args "{\"url\":\"https://www.kuaishou.com/profile/3xabc\",\"limit\":20}"`,
        "node scripts/kuaishou/post-cli.js --id 00000000-0000-4000-8000-000000000000",
      ],
    ) +
      "\n\n注意:\n" +
      "  - 这是博主主页或数字 user_id，不是视频链接，也不是裸的 3x 视频 id\n" +
      "  - 不传 --sort 时是 1（最热）。要最近发布请显式传 --sort 0\n" +
      "  - --limit 0 只返回博主信息和互动数据\n" +
      "  - 数量 0-10000；包月 Token 实际最多 50，超限返回 PLAN_LIMIT\n" +
      "  - 排序和数量若不在允许范围内，命令会直接失败，不会改成默认值后继续请求\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接\n",
  );
}

function isEmptyPost(task) {
  if (!task || typeof task !== "object") return true;
  const hasPosts = Array.isArray(task.post) && task.post.length > 0;
  const hasUser = task.user && Object.keys(task.user).length > 0;
  return !hasPosts && !hasUser;
}

runCommand({
  name: "post",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取作品失败",
  createOk: "获取作品任务创建成功, 正在查询中...",
  prepare(parsed) {
    let { url, sort, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "post",
      });
    }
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
      limit = assertIntegerRange(limit, 0, 10000, "作品数量 limit");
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
  create(token, prepared) {
    const { url, sort, limit } = prepared.ctx;
    return post.createPostTask(token, url, sort, limit);
  },
  getById(token, id) {
    return post.getPostTask(token, id);
  },
  isEmpty: isEmptyPost,
  emptyMessage: "没有找到匹配的博主或作品",
  successMessage: "获取作品任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_post.json`;
    }
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_post.json`;
  },
  stderrMessage(_prepared, results) {
    const postCount = Array.isArray(results.post) ? results.post.length : 0;
    const hasUser = Boolean(results.user && Object.keys(results.user).length);
    return `获取作品任务完成, 作品 ${postCount} 条${hasUser ? ", 含博主信息" : ""}`;
  },
});
