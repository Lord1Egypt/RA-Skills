#!/usr/bin/env node

const userSearch = require("../api/user-search");
const log = require("../utils/log");
const token = require("../utils/token");
const utils = require("../utils/utils");
const validator = require("../validate/keyword");
const { parseCliArgs, buildHelp, parseDecimalInteger } = require("../utils/args");
const {
  emitError,
  emitEmpty,
  buildSuccessEnvelope,
  finishSuccess,
  emitUncaught,
} = require("../utils/output");
const { handleEarlyFlags, emitDryRun } = require("../utils/cliGates");

const SCHEMA = {
  flags: {
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      required: true,
      desc: "用户搜索关键词",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "获取数量, 1-10000",
    },
    "--fans": {
      key: "fans",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "粉丝量筛选 0-5（0不限 1=1000以下 2=1000-1w 3=1w-10w 4=10w-100w 5=100w以上）",
    },
    "--type": {
      key: "type",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "认证类型筛选 0-3（0不限 1普通用户 2企业认证 3个人认证）",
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
  positionalKey: "keyword",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node src/douyin/user-search-cli.js <关键词> [选项]", [
      'node src/douyin/user-search-cli.js --keyword "AI"',
      'node src/douyin/user-search-cli.js --keyword "美妆达人" --limit 20',
      'node src/douyin/user-search-cli.js --keyword "AI" --fans 3 --type 2 --limit 10',
      "node src/douyin/user-search-cli.js -k AI -l 10",
      `node src/douyin/user-search-cli.js --json-args "{\"keyword\":\"美妆达人\",\"fans\":3,\"type\":2,\"limit\":20}"`,
    ]) +
      "\n\n注意:\n" +
      "  - 按关键词搜用户/达人/账号；搜视频/图文请用 search-cli.js；已有主页链接请用 post-cli.js\n" +
      "  - 关键词建议 2-50 个字符，不能是链接, 不含 < > \" ' &\n" +
      "  - 数量 1-10000；包月 Token 实际最多 20，超限返回 PLAN_LIMIT\n" +
      "  - --fans 0-5：0不限 / 1=<1000 / 2=1000-1w / 3=1w-10w / 4=10w-100w / 5=>100w\n" +
      "  - --type 0-3：0不限 / 1普通用户 / 2企业认证 / 3个人认证\n" +
      "  - 关键词以 - 开头时写成 --keyword=-AI，或在 -- 后面写位置参数",
  );
}

async function main() {
  const startTime = Date.now();
  const args = process.argv.slice(2);
  if (await handleEarlyFlags(args, "user_search")) return;
  if (args.length === 0) {
    printHelp();
    emitError("user_search", "INVALID_ARGS", "缺少命令参数", 2, startTime);
    return;
  }

  let parsed;
  try {
    parsed = parseCliArgs(args, SCHEMA);
  } catch (error) {
    utils.printError(`参数解析错误: ${error.message}`);
    printHelp();
    emitError(
      "user_search",
      "INVALID_ARGS",
      `参数解析错误: ${error.message}`,
      2,
      startTime,
    );
    return;
  }
  if (parsed._help) {
    printHelp();
    return;
  }

  let { keyword, limit, fans, type } = parsed;
  const keywordRaw = keyword;

  utils.printBanner();
  utils.printInfo(`原始关键词: ${keywordRaw}`);
  keyword = validator.normalizeKeyword(keyword);
  if (!validator.isKeywordValid(keyword)) {
    emitError(
      "user_search",
      "INVALID_KEYWORD",
      "关键词不合法: 需 2-50 个字符, 不能是链接, 不含 < > \" ' & 等特殊符号",
      1,
      startTime,
      {
        command: "user_search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        fans,
        type,
        limit: limit,
      },
    );
    return;
  }
  utils.printInfo(`清洗后关键词: ${keyword}`);

  try {
    [fans, type, limit] = validator.assertUserSearchOptions(fans, type, limit);
  } catch (error) {
    utils.printError(error.message);
    emitError("user_search", "INVALID_ARGS", error.message, 2, startTime, {
      command: "user_search",
      keyword_raw: keywordRaw,
      keyword: keyword,
      fans,
      type,
      limit: limit,
    });
    return;
  }
  utils.printInfo(`数量: ${limit}; fans=${fans}; type=${type}`);

  const userRequest = {
    command: "user_search",
    keyword_raw: keywordRaw,
    keyword: keyword,
    fans,
    type,
    limit: limit,
  };
  if (parsed.dry_run === true) {
    emitDryRun("user_search", userRequest, startTime);
    return;
  }

  const tokenValue = token.skillToken(process.env.GUAIKEI_API_TOKEN);
  if (tokenValue === "") {
    emitError(
      "user_search",
      "AUTH_REQUIRED",
      "GUAIKEI_API_TOKEN 未配置或格式无效。须为 16-256 位字母、数字、下划线或连字符",
      3,
      startTime,
      {
        command: "user_search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        fans,
        type,
        limit: limit,
      },
    );
    return;
  }

  let results = null;
  let taskCost;
  try {
    const taskId = await userSearch.createUserSearchTask(
      tokenValue,
      keyword,
      limit,
      fans,
      type,
    );
    utils.printSuccess("用户搜索任务创建成功, 正在搜索中...");
    ({ results, cost: taskCost } = await userSearch.getUserSearchTask(
      tokenValue,
      keyword,
      limit,
      taskId,
      fans,
      type,
    ));
  } catch (error) {
    utils.printError(`用户搜索失败: ${error.message}`);
    emitError(
      "user_search",
      error.code || "UNKNOWN",
      error.message,
      error.name === "AuthError" ? 3 : 1,
      startTime,
      {
        command: "user_search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        fans,
        type,
        limit: limit,
      },
    );
    return;
  }

  if (!results || !Array.isArray(results) || results.length === 0) {
    utils.printInfo("没有找到匹配的用户");
    emitEmpty("没有找到匹配的用户", startTime, userRequest, taskCost);
    return;
  }

  const finalOutput = buildSuccessEnvelope(
    "用户搜索任务完成",
    startTime,
    userRequest,
    results,
    undefined,
    taskCost,
  );
  await finishSuccess(finalOutput, {
    logFilename: `${startTime}_${keyword}_${limit}_user_search.json`,
    stderrMessage: `用户搜索任务完成, 共返回 ${finalOutput.results.length} 条结果`,
    save: parsed.save === true,
  });
}

main().catch((error) => {
  utils.printError(error.message || String(error));
  emitUncaught("user_search", error);
});
