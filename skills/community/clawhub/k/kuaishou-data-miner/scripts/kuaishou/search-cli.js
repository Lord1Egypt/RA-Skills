#!/usr/bin/env node

const search = require("../api/search");
const utils = require("../utils/utils");
const validator = require("../validate/keyword");
const { buildHelp } = require("../utils/args");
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
      transform: (v) => Number(v),
      desc: "排序, 0: 综合(默认), 1: 最新发布, 2: 最多点赞",
    },
    "--time": {
      alias: "-t",
      key: "time",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "发布时间, 0: 不限(默认), 1: 近1日, 7: 近7日, 30: 近1月",
    },
    "--duration": {
      alias: "-d",
      key: "duration",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "作品时长, 0: 不限(默认), 1: 1分钟内, 2: 1-5分钟, 3: 超5分钟",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
      desc: "搜索数量, 1-10000；包月 Token 实际最多 30",
    },
    ...commonTaskFlags(),
  },
  positionalKey: "keyword",
};

const KEYWORD_MESSAGE =
  '关键词不合法: 需 1-50 个字符, 不能是链接, 不含 < > " \'';

function printHelp() {
  process.stderr.write(
    buildHelp(SCHEMA, "node scripts/kuaishou/search-cli.js <关键词> [选项]", [
      "node scripts/kuaishou/search-cli.js -k AI",
      'node scripts/kuaishou/search-cli.js --keyword "AI 模型" --sort 2 --time 7 --limit 20',
      `node scripts/kuaishou/search-cli.js --json-args "{\"keyword\":\"AI 教程\",\"sort\":2,\"limit\":20}"`,
      "node scripts/kuaishou/search-cli.js --id 00000000-0000-4000-8000-000000000000",
    ]) +
      "\r\n\r\n注意:\r\n" +
      '  - 关键词 1-50 个字符，不能是链接，不含 < > " \'\r\n' +
      "  - --time 只能是 0、1、7、30，不是天数以外的序号\r\n" +
      "  - 排序、时间、时长和数量若不在允许范围内，命令会直接失败，不会改成默认值后继续搜索\r\n" +
      "  - 数量 1-10000；包月 Token 实际最多 30，超限返回 PLAN_LIMIT\r\n" +
      "  - 超时后续查只用 --id <任务uuid>，不要再带关键词\r\n" +
      "  - 短参数大小写都可以，例如 -k 和 -K\r\n" +
      "  - 关键词以 - 开头时写成 --keyword=-AI，或先写选项再写 -- -AI；-- 之后不能再写选项\r\n",
  );
}

runCommand({
  name: "search",
  schema: SCHEMA,
  printHelp,
  failLabel: "搜索失败",
  createOk: "搜索任务创建成功, 正在搜索中...",
  prepare(parsed) {
    let { keyword, sort, time, duration, limit } = parsed;
    if (keyword === undefined || String(keyword).trim() === "") {
      throw new CliFail("INVALID_ARGS", "缺少必填参数: --keyword (-k)", 2, {
        command: "search",
      });
    }
    const keywordRaw = keyword;

    utils.printInfo(`原始关键词: ${keywordRaw}`);
    keyword = validator.normalizeKeyword(keyword);
    if (!validator.isKeywordValid(keyword)) {
      throw new CliFail("INVALID_KEYWORD", KEYWORD_MESSAGE, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        sort,
        time,
        duration,
        limit,
      });
    }
    utils.printInfo(`清洗后关键词: ${keyword}`);
    try {
      [sort, time, duration, limit] = validator.assertSearchOptions(
        sort,
        time,
        duration,
        limit,
      );
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        sort,
        time,
        duration,
        limit,
      });
    }
    utils.printInfo(
      `排序: ${sort}, 发布时间: ${time}, 作品时长: ${duration}, 数量: ${limit}`,
    );

    return {
      request: {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        sort,
        time,
        duration,
        limit,
      },
      ctx: { keyword, sort, time, duration, limit },
    };
  },
  create(token, prepared) {
    const { keyword, sort, time, duration, limit } = prepared.ctx;
    return search.createSearchTask(
      token,
      keyword,
      sort,
      time,
      duration,
      limit,
    );
  },
  getById(token, id) {
    return search.getSearchTask(token, id);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的视频",
  successMessage: "搜索任务完成",
  logFilename(prepared, startTime) {
    if (prepared.ctx && prepared.ctx.resume) {
      return `${startTime}_${prepared.request.id}_search.json`;
    }
    const { keyword, sort, time, duration, limit } = prepared.ctx;
    return `${startTime}_${keyword}_${sort}_${time}_${duration}_${limit}_search.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `搜索任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
