#!/usr/bin/env node

const search = require("../api/search");
const utils = require("../utils/utils");
const validator = require("../validate/keyword");
const { assertSearchOptions } = require("../validate/search");
const { buildHelp, parseDecimalInteger } = require("../utils/args");
const { commonTaskFlags } = require("../utils/cliFlags");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      desc: "搜索关键词（与 --id 二选一）",
    },
    "--search-type": {
      alias: "-s",
      key: "search_type",
      type: "number",
      default: 1,
      transform: parseDecimalInteger,
      desc: "搜索类型, 1: 综合(默认), 2: 实时, 3: 用户, 4: 视频, 5: 热门, 6: 话题, 7: 超话",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: parseDecimalInteger,
      desc: "搜索数量, 1-10000",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "keyword",
};

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/weibo/search-cli.js <关键词> [选项]", [
      'node scripts/weibo/search-cli.js --keyword "AI"',
      "node scripts/weibo/search-cli.js --keyword AI --search-type 2 --limit 10",
      'node scripts/weibo/search-cli.js -k "AI 教程" -s 5 -l 20',
      'node scripts/weibo/search-cli.js --json-args "{\\"keyword\\":\\"AI 教程\\",\\"search_type\\":1,\\"limit\\":10}"',
      "node scripts/weibo/search-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 关键词 1-50 个字符，不能是链接, 不含 < > \" ' &\n" +
      "  - 类型只允许 1-7。非法类型或数量直接失败，不会改成默认值后继续搜索\n" +
      "  - 数量 1-10000；包月 Token 实际最多 30，超限返回 PLAN_LIMIT\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带关键词\n" +
      "  - 关键词以 - 开头时写成 --keyword=-AI，或先写选项再写 -- -AI；-- 之后不能再写选项",
  );
}

runCommand({
  name: "search",
  schema: SCHEMA,
  printHelp,
  failLabel: "搜索失败",
  createOk: "搜索任务创建成功, 正在搜索中...",
  prepare(parsed) {
    let { keyword, search_type: searchType, limit } = parsed;
    if (keyword === undefined || String(keyword).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --keyword (-k)", 2, {
        command: "search",
      });
    }
    const keywordRaw = keyword;
    utils.printInfo(`原始关键词: ${keywordRaw}`);
    keyword = validator.normalizeKeyword(keyword);
    if (!validator.isKeywordValid(keyword)) {
      throw new CliFail(
        "INVALID_KEYWORD",
        "关键词不合法: 需 1-50 个字符, 不能是链接, 不含 < > \" ' & 等特殊符号",
        1,
        {
          command: "search",
          keyword_raw: keywordRaw,
          keyword,
          search_type: searchType,
          limit,
        },
        { stderr: false },
      );
    }
    utils.printInfo(`清洗后关键词: ${keyword}`);
    try {
      [searchType, limit] = assertSearchOptions(searchType, limit);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        search_type: searchType,
        limit,
      });
    }
    utils.printInfo(`类型: ${searchType}, 数量: ${limit}`);
    return {
      request: {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        search_type: searchType,
        limit,
      },
      ctx: { keyword, searchType, limit },
    };
  },
  create(tokenValue, prepared) {
    const { keyword, searchType, limit } = prepared.ctx;
    return search.createSearchTask(tokenValue, keyword, searchType, limit);
  },
  getById(tokenValue, id) {
    return search.getSearchTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的微博",
  successMessage: "搜索任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_search.json`;
    }
    const { keyword, searchType } = prepared.ctx;
    return `${startTime}_${keyword}_${searchType}_search.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `搜索任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
