#!/usr/bin/env node

const post = require("../api/post");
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
      desc: "博主主页链接或 user_id",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "笔记数量, 0-10000；包月现行最多 16（历史或可至 30）；0 表示只取博主信息和互动数据",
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
  "无法识别博主主页链接。支持: https://www.xiaohongshu.com/user/profile/{user_id}、https://xhslink.com/o/*、https://xhslink.cn/o/*、https://xhslink.com/m/*、https://xhslink.cn/m/*，或 24 / 29 位 user_id";

function printHelp() {
  process.stderr.write(
    buildHelp(
      SCHEMA,
      "node src/xiaohongshu/post-cli.js <博主主页链接> [选项]",
      [
        'node src/xiaohongshu/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx"',
        'node src/xiaohongshu/post-cli.js --url "https://www.xiaohongshu.com/user/profile/xxx" --limit 16',
        `node src/xiaohongshu/post-cli.js --json-args "{\"url\":\"https://www.xiaohongshu.com/user/profile/xxx\",\"limit\":16}"`,
      ],
    ) +
      "\r\n\r\n注意:\r\n" +
      "  - 这是博主主页链接，不是笔记链接\r\n" +
      "  - 支持 user/profile / xhslink 短链 / 24 或 29 位 user_id；可整段粘贴 App 分享文案，自动抽链\r\n" +
      "  - 不传 --limit 时默认为 0，只返回博主信息和互动数据\r\n" +
      "  - 数量 0-10000；包月现行最多 16（历史或可至 30；0 = 只要博主互动数据），超限返回 PLAN_LIMIT\r\n" +
      "  - 数量若不在 0-10000，命令会直接失败，不会改成默认值后继续请求\r\n",
  );
}

function isEmptyPost(task) {
  if (!task || typeof task !== "object") return true;
  const hasNotes = Array.isArray(task.note) && task.note.length > 0;
  const hasUser = task.user && Object.keys(task.user).length > 0;
  return !hasNotes && !hasUser;
}

runCommand({
  name: "post",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取博主笔记失败",
  prepare(parsed) {
    let { url, limit } = parsed;
    const urlRaw = url;

    utils.printInfo(`原始链接: ${urlRaw}`);
    if (!validator.isProfileUrl(url)) {
      throw new CliFail("INVALID_URL", URL_MESSAGE, 1, {
        command: "post",
        url_raw: urlRaw,
      });
    }
    url = validator.normalizeUrl(url);
    utils.printInfo(`规范后的链接: ${url}`);
    try {
      limit = assertIntegerRange(limit, 0, 10000, "笔记数量 limit");
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "post",
        url_raw: urlRaw,
        url,
        limit,
      });
    }
    utils.printInfo(`笔记数量限制: ${limit}`);

    return {
      request: { command: "post", url_raw: urlRaw, url, limit },
      ctx: { url, limit },
    };
  },
  async execute(token, prepared) {
    const { url, limit } = prepared.ctx;
    const taskId = await post.createPostTask(token, url, limit);
    utils.printSuccess("博主笔记任务创建成功, 正在获取中...");
    return post.getPostTask(token, url, limit, taskId);
  },
  isEmpty: isEmptyPost,
  emptyMessage: "没有找到匹配的博主或笔记",
  successMessage: "博主笔记任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_post.json`;
  },
  stderrMessage(prepared, results) {
    const noteCount = Array.isArray(results.note) ? results.note.length : 0;
    const hasUser = Boolean(results.user && Object.keys(results.user).length);
    return `博主笔记任务完成, 笔记 ${noteCount} 条${hasUser ? ", 含博主信息" : ""}`;
  },
});
