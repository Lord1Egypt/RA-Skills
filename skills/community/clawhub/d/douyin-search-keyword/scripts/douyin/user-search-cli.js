#!/usr/bin/env node

const userSearch = require("../api/user-search");
const utils = require("../utils/utils");
const validator = require("../validate/keyword");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      desc: "用户搜索关键词（与 --id 二选一）",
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
    ...commonTaskFlags(),
  },
  positionalKey: "keyword",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/douyin/user-search-cli.js <关键词> [选项]", [
      'node scripts/douyin/user-search-cli.js --keyword "AI"',
      'node scripts/douyin/user-search-cli.js --keyword "美妆达人" --limit 20',
      'node scripts/douyin/user-search-cli.js --keyword "AI" --fans 3 --type 2 --limit 10',
      "node scripts/douyin/user-search-cli.js -k AI -l 10",
      'node scripts/douyin/user-search-cli.js --json-args "{\\"keyword\\":\\"美妆达人\\",\\"fans\\":3,\\"type\\":2,\\"limit\\":20}"',
      "node scripts/douyin/user-search-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 按关键词搜用户/达人/账号；搜视频/图文请用 search-cli.js；已有主页链接请用 post-cli.js\n" +
      "  - 关键词建议 2-50 个字符，不能是链接, 不含 < > \" ' &\n" +
      "  - 数量 1-10000；包月 Token 实际最多 20，超限返回 PLAN_LIMIT\n" +
      "  - --fans 0-5：0不限 / 1=<1000 / 2=1000-1w / 3=1w-10w / 4=10w-100w / 5=>100w\n" +
      "  - --type 0-3：0不限 / 1普通用户 / 2企业认证 / 3个人认证\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带关键词\n" +
      "  - 关键词以 - 开头时写成 --keyword=-AI，或先写选项再写 -- -AI；-- 之后不能再写选项",
  );
}

runCommand({
  name: "user_search",
  schema: SCHEMA,
  printHelp,
  failLabel: "用户搜索失败",
  createOk: "用户搜索任务创建成功, 正在搜索中...",
  prepare(parsed) {
    let { keyword, limit, fans, type } = parsed;
    if (keyword === undefined || String(keyword).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --keyword (-k)", 2, {
        command: "user_search",
      });
    }
    const keywordRaw = keyword;
    utils.printInfo(`原始关键词: ${keywordRaw}`);
    keyword = validator.normalizeKeyword(keyword);
    if (!validator.isKeywordValid(keyword)) {
      throw new CliFail(
        "INVALID_KEYWORD",
        "关键词不合法: 需 2-50 个字符, 不能是链接, 不含 < > \" ' & 等特殊符号",
        1,
        {
          command: "user_search",
          keyword_raw: keywordRaw,
          keyword: keyword,
          fans,
          type,
          limit: limit,
        },
        { stderr: false },
      );
    }
    utils.printInfo(`清洗后关键词: ${keyword}`);
    try {
      [fans, type, limit] = validator.assertUserSearchOptions(fans, type, limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "user_search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        fans,
        type,
        limit: limit,
      });
    }
    utils.printInfo(`数量: ${limit}; fans=${fans}; type=${type}`);
    return {
      request: {
        command: "user_search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        fans,
        type,
        limit: limit,
      },
      ctx: { keyword, limit, fans, type },
    };
  },
  create(tokenValue, prepared) {
    const { keyword, limit, fans, type } = prepared.ctx;
    return userSearch.createUserSearchTask(
      tokenValue,
      keyword,
      limit,
      fans,
      type,
    );
  },
  getById(tokenValue, id) {
    return userSearch.getUserSearchTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的用户",
  successMessage: "用户搜索任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_user_search.json`;
    }
    return `${startTime}_${prepared.ctx.keyword}_${prepared.ctx.limit}_user_search.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `用户搜索任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
