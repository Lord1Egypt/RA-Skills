#!/usr/bin/env node

const detail = require("../api/detail");
const utils = require("../utils/utils");
const validator = require("../validate/url");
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
    buildHelp(SCHEMA, "node src/xiaohongshu/detail-cli.js <笔记链接>", [
      'node src/xiaohongshu/detail-cli.js --url "https://www.xiaohongshu.com/explore/xxx"',
      "node src/xiaohongshu/detail-cli.js --url 6a0123456789abcdef012345",
      `node src/xiaohongshu/detail-cli.js --json-args "{\"url\":\"https://www.xiaohongshu.com/explore/xxx\"}"`,
    ]) +
      "\r\n\r\n注意:\r\n" +
      "  - 这是笔记链接，不是博主主页链接\r\n" +
      "  - 支持 explore / discovery/item / xhslink 短链 / 24 位笔记 id；可整段粘贴 App 分享文案，自动抽链\r\n" +
      "  - 详情不返回评论；评论请使用 comment-cli.js\r\n",
  );
}

runCommand({
  name: "detail",
  schema: SCHEMA,
  printHelp,
  failLabel: "获取详情失败",
  prepare(parsed) {
    let { url } = parsed;
    const urlRaw = url;

    utils.printInfo(`原始链接: ${urlRaw}`);
    if (!validator.isDetailUrl(url)) {
      throw new CliFail("INVALID_URL", URL_MESSAGE, 1, {
        command: "detail",
        url_raw: urlRaw,
      });
    }
    url = validator.normalizeUrl(url);
    utils.printInfo(`规范后的链接: ${url}`);

    return {
      request: { command: "detail", url_raw: urlRaw, url },
      ctx: { url },
    };
  },
  async execute(token, prepared) {
    const { url } = prepared.ctx;
    const taskId = await detail.createDetailTask(token, url);
    utils.printSuccess("详情任务创建成功, 正在获取中...");
    return detail.getDetailTask(token, url, taskId);
  },
  isEmpty(results) {
    return !results;
  },
  emptyMessage: "没有找到匹配的笔记",
  successMessage: "详情任务完成",
  logFilename(prepared, startTime) {
    return `${startTime}_${validator.url2Name(prepared.ctx.url)}_detail.json`;
  },
  stderrMessage: "详情任务完成, 已返回结果",
});
