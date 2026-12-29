#!/usr/bin/env node

const detail = require("../api/detail");
const log = require("../utils/log");
const utils = require("../utils/utils");
const validator = require("../validate/aweme");
const { buildHelp } = require("../utils/args");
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
    ...commonTaskFlags(),
  },
  positionalKey: "url",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/douyin/detail-cli.js <url>", [
      "node scripts/douyin/detail-cli.js https://www.douyin.com/video/xxx",
      "node scripts/douyin/detail-cli.js --url https://www.douyin.com/note/xxx",
      "node scripts/douyin/detail-cli.js --url https://v.douyin.com/xxx",
      "node scripts/douyin/detail-cli.js -u 7123456789012345678",
      'node scripts/douyin/detail-cli.js --json-args "{\\"url\\":\\"https://www.douyin.com/video/xxx\\"}"',
      "node scripts/douyin/detail-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 支持视频/图文链接 / iesdouyin 分享链 / v.douyin.com 短链 / aweme_id(纯数字), 自动剥离 query 参数\n" +
      "  - 只取这一条作品的详情, 不取评论, 也不取博主作品列表\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带链接\n" +
      "  - Windows cmd.exe 下请使用双引号\n",
  );
}

runCommand({
  name: "detail",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取作品详情失败",
  createOk: "获取作品详情任务创建成功, 正在获取详情中...",
  prepare(parsed) {
    let { url } = parsed;
    if (url === undefined || String(url).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --url (-u)", 2, {
        command: "detail",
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
        { command: "detail", url_raw: urlRaw },
      );
    }
    utils.printInfo(`规范后的URL: ${url}`);
    return {
      request: {
        command: "detail",
        url_raw: urlRaw,
        url: url,
      },
      ctx: { url },
    };
  },
  create(tokenValue, prepared) {
    return detail.createDetailTask(tokenValue, prepared.ctx.url);
  },
  getById(tokenValue, id) {
    return detail.getDetailTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results;
  },
  emptyMessage: "没有找到匹配的作品",
  successMessage: "获取作品详情任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_detail.json`;
    }
    return `${startTime}_${log.resourceId(prepared.ctx.url)}_detail.json`;
  },
  stderrMessage: "获取作品详情任务完成",
});
