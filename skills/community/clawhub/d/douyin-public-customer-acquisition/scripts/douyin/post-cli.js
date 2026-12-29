#!/usr/bin/env node

const log = require("../utils/log");
const post = require("../api/post");
const utils = require("../utils/utils");
const validator = require("../validate/post");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "抖音博主主页URL或sec_uid（与 --id 二选一）",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "获取的作品数量, 0-10000",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/douyin/post-cli.js <url> [选项]", [
      "node scripts/douyin/post-cli.js https://www.douyin.com/user/MS4wLjABxxx",
      'node scripts/douyin/post-cli.js --url "https://v.douyin.com/xxx" --limit 20',
      "node scripts/douyin/post-cli.js -u MS4wLjABxxx -l 30",
      'node scripts/douyin/post-cli.js --json-args "{\\"url\\":\\"https://www.douyin.com/user/MS4wLjABxxx\\",\\"limit\\":20}"',
      "node scripts/douyin/post-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 数量 0-10000；包月 Token 实际最多 30（0 = 只要博主互动数据），超限返回 PLAN_LIMIT\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接\n",
  );
}

function isEmptyResult(t) {
  if (!t) return true;
  if (Array.isArray(t)) return t.length === 0;
  if (typeof t === "object") {
    const hasUser = t.user && Object.keys(t.user).length > 0;
    const hasPosts = Array.isArray(t.post) && t.post.length > 0;
    return !hasUser && !hasPosts;
  }
  return true;
}

runCommand({
  name: "post",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取作品失败",
  createOk: "获取作品任务创建成功, 正在获取作品中...",
  prepare(parsed) {
    let { url, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "post",
      });
    }
    const urlRaw = url;
    utils.printInfo(`原始URL: ${urlRaw}`);
    url = validator.parseDouyinUser(url);
    if (!url) {
      throw new CliFail(
        "INVALID_URL",
        "无法识别博主主页链接或 sec_uid。支持: https://www.douyin.com/user/xxx、https://v.douyin.com/xxx, 或直接输入 sec_uid (MS4wLjA 开头)",
        1,
        { command: "post", url_raw: urlRaw },
      );
    }
    utils.printInfo(`规范后的URL: ${url}`);
    try {
      limit = validator.assertPostLimit(limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "post",
        url_raw: urlRaw,
        url: url,
        limit: limit,
      });
    }
    return {
      request: {
        command: "post",
        url_raw: urlRaw,
        url: url,
        limit: limit,
      },
      ctx: { url, limit },
    };
  },
  create(tokenValue, prepared) {
    return post.createPostTask(tokenValue, prepared.ctx.url, prepared.ctx.limit);
  },
  getById(tokenValue, id) {
    return post.getPostTask(tokenValue, id);
  },
  isEmpty: isEmptyResult,
  emptyMessage: "没有找到匹配的博主或作品",
  successMessage: "获取作品任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_post.json`;
    }
    return `${startTime}_${log.resourceId(prepared.ctx.url)}_post.json`;
  },
  stderrMessage(_prepared, results) {
    const postCount = Array.isArray(results.post) ? results.post.length : 0;
    const hasUser = Boolean(results.user && Object.keys(results.user).length > 0);
    return `获取作品任务完成, 作品 ${postCount} 条${hasUser ? ", 含博主信息" : ""}`;
  },
});
