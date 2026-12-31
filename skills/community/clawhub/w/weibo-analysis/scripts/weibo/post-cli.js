#!/usr/bin/env node

const post = require("../api/post");
const utils = require("../utils/utils");
const {
  POST_URL_MESSAGE,
  parsePostUrl,
  assertPostOptions,
  postUrlToName,
} = require("../validate/post");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--url": {
      alias: "-u",
      key: "url",
      type: "string",
      desc: "微博博主 UID 或主页链接（与 --id 二选一）",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "微博数量, 0-10000；0 表示只取博主资料",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/weibo/post-cli.js <博主UID或主页> [选项]", [
      "node scripts/weibo/post-cli.js --url 6105713761",
      'node scripts/weibo/post-cli.js --url "https://weibo.com/u/6105713761" --limit 20',
      "node scripts/weibo/post-cli.js --url 6105713761 --limit 0",
      'node scripts/weibo/post-cli.js --json-args "{\\"url\\":\\"6105713761\\",\\"limit\\":20}"',
      "node scripts/weibo/post-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 这是博主 UID 或主页，不是单条微博正文链接。支持纯数字 UID（至少 5 位）、weibo.com/u/{uid}、m.weibo.cn/u/{uid}、weibo.com/{uid}\n" +
      "  - 花名主页（如 weibo.com/n/...）和正文 detail/status 链接不支持\n" +
      "  - --limit 0 只返回博主资料（user）；>0 返回微博列表（post）。省略 --limit 默认 10\n" +
      "  - 数量 0-10000；包月 Token 实际最多 30，超限返回 PLAN_LIMIT\n" +
      "  - 数量若不在允许范围内，命令会直接失败，不会改成默认值后继续\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带 UID 或主页",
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
    let { url, limit } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "post",
      });
    }
    const urlRaw = url;
    url = parsePostUrl(url);
    if (!url) {
      throw new CliFail(
        "INVALID_URL",
        POST_URL_MESSAGE,
        1,
        { command: "post", url: urlRaw, limit },
        { stderr: false },
      );
    }
    try {
      limit = assertPostOptions(limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "post",
        url,
        limit,
      });
    }
    utils.printInfo(`数量: ${limit}`);
    return {
      request: { command: "post", url, limit },
      ctx: { url, limit },
    };
  },
  create(tokenValue, prepared) {
    const { url, limit } = prepared.ctx;
    return post.createPostTask(tokenValue, url, limit);
  },
  getById(tokenValue, id) {
    return post.getPostTask(tokenValue, id);
  },
  isEmpty: isEmptyPost,
  emptyMessage: "没有找到匹配的博主或微博",
  successMessage: "获取作品任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_post.json`;
    }
    return `${startTime}_${postUrlToName(prepared.ctx.url)}_post.json`;
  },
  stderrMessage(_prepared, results) {
    const postCount = Array.isArray(results.post) ? results.post.length : 0;
    const hasUser = Boolean(results.user && Object.keys(results.user).length);
    return `获取作品任务完成, 微博 ${postCount} 条${hasUser ? ", 含博主资料" : ""}`;
  },
});
