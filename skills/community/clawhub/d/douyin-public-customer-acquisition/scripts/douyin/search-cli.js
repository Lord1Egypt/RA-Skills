#!/usr/bin/env node

const search = require("../api/search");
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
      desc: "搜索关键词（与 --id 二选一）",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "排序依据, 0: 综合排序(默认), 1: 最多点赞, 2: 最新发布",
    },
    "--time": {
      alias: "-t",
      key: "time",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "发布时间, 0: 全部(默认), 1: 一天内, 7: 七天内, 180: 半年内",
    },
    "--duration": {
      alias: "-d",
      key: "duration",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "视频时长, 0: 不限(默认), 1: 1分钟以下, 2: 1-5分钟, 3: 5分钟以上",
    },
    "--content": {
      alias: "-c",
      key: "content",
      type: "number",
      default: 0,
      transform: parseDecimalInteger,
      desc: "内容类型, 0: 不限(默认), 1: 视频, 2: 图文",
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
    buildHelp(SCHEMA, "node scripts/douyin/search-cli.js <关键词> [选项]", [
      'node scripts/douyin/search-cli.js --keyword "AI"',
      'node scripts/douyin/search-cli.js --keyword "AI 模型"',
      "node scripts/douyin/search-cli.js --keyword AI --sort 0 --time 0 --duration 0 --limit 10",
      'node scripts/douyin/search-cli.js -k "AI 模型" -s 1 -t 180 -d 2 -l 20',
      'node scripts/douyin/search-cli.js --json-args "{\\"keyword\\":\\"AI 教程\\",\\"sort\\":1,\\"limit\\":10}"',
      "node scripts/douyin/search-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\n\n注意:\n" +
      "  - 关键词建议 2-50 个字符，不能是链接, 不含 < > \" ' &\n" +
      "  - 排序、时间、时长、类型和数量若不在允许范围内，命令会直接失败，不会改成默认值后继续搜索\n" +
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
    let { keyword, sort, time, duration, content, limit } = parsed;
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
        "关键词不合法: 需 2-50 个字符, 不能是链接, 不含 < > \" ' & 等特殊符号",
        1,
        {
          command: "search",
          keyword_raw: keywordRaw,
          keyword: keyword,
          sort: sort,
          time: time,
          duration: duration,
          content: content,
          limit: limit,
        },
        { stderr: false },
      );
    }
    utils.printInfo(`清洗后关键词: ${keyword}`);
    try {
      [sort, time, duration, content, limit] = validator.assertSearchOptions(
        sort,
        time,
        duration,
        content,
        limit,
      );
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        sort: sort,
        time: time,
        duration: duration,
        content: content,
        limit: limit,
      });
    }
    utils.printInfo(
      `排序: ${sort}, 时间: ${time}, 时长: ${duration}, 类型: ${content}, 数量: ${limit}`,
    );
    return {
      request: {
        command: "search",
        keyword_raw: keywordRaw,
        keyword: keyword,
        sort: sort,
        time: time,
        duration: duration,
        content: content,
        limit: limit,
      },
      ctx: { keyword, sort, time, duration, content, limit },
    };
  },
  create(tokenValue, prepared) {
    const { keyword, sort, time, duration, content, limit } = prepared.ctx;
    return search.createSearchTask(
      tokenValue,
      keyword,
      sort,
      time,
      duration,
      content,
      limit,
    );
  },
  getById(tokenValue, id) {
    return search.getSearchTask(tokenValue, id);
  },
  isEmpty(results) {
    return !results || !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的视频或图文内容",
  successMessage: "搜索任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_search.json`;
    }
    const { keyword, sort, time, duration, content } = prepared.ctx;
    return `${startTime}_${keyword}_${sort}_${time}_${duration}_${content}_search.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `搜索任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
