#!/usr/bin/env node

const search = require("../api/search");
const utils = require("../utils/utils");
const validator = require("../validate/keyword");
const { normalizeSearchRegion } = require("../validate/region");
const { buildHelp } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const SCHEMA = {
  flags: {
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      required: true,
      desc: "搜索关键词",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "排序, 0: 相关度(默认), 1: 最多点赞",
    },
    "--time": {
      alias: "-t",
      key: "time",
      type: "number",
      default: 0,
      transform: (v) => Number(v),
      desc: "发布时间, 0: 全部(默认), 1: 近1日, 7: 近7日, 30: 近1月, 90: 近3月, 180: 近6月",
    },
    "--region": {
      alias: "-r",
      key: "region",
      type: "string",
      default: "",
      desc: "搜索地区, ISO 3166-1 alpha-2(如 US/GB/JP); 省略则默认按美国区检索",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 10,
      transform: (v) => Number(v),
      desc: "搜索数量, 1-10000",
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
    buildHelp(SCHEMA, "node scripts/tiktok/search-cli.js <关键词> [选项]", [
      "node scripts/tiktok/search-cli.js -k AI",
      'node scripts/tiktok/search-cli.js --keyword "AI model" --sort 1 --time 7 --region JP --limit 20',
      `node scripts/tiktok/search-cli.js --json-args "{\"keyword\":\"AI tutorial\",\"sort\":1,\"region\":\"GB\",\"limit\":20}"`,
    ]) +
      "\n\n注意:\n" +
      "  - 关键词 1-100 个字符，不能是链接，不含 < > \" '\n" +
      "  - --sort 只有 0 相关度、1 最多点赞。搜索没有「最新」排序，时间用 --time\n" +
      "  - --time 只能是 0、1、7、30、90、180。2 不是两天\n" +
      "  - --region 为 ISO 3166-1 alpha-2（如 US/GB/JP）；省略或空=不传，默认按美国区检索；UK 会规范成 GB；非法码直接失败\n" +
      "  - 排序、时间、地区和数量若不在允许范围内，命令会直接失败，不会改成默认值后继续搜索\n" +
      "  - 短参数大小写都可以，例如 -k 和 -K\n" +
      "  - 关键词以 - 开头时写成 --keyword=-AI，或在 -- 后面写位置参数\n" +
      "  - 数量 1-10000；包月 Token 实际最多 30，超限返回 PLAN_LIMIT\n",
  );
}

runCommand({
  name: "search",
  schema: SCHEMA,
  printHelp,
  failLabel: "搜索失败",
  prepare(parsed) {
    let { keyword, sort, time, limit, region } = parsed;
    const keywordRaw = keyword;

    utils.printInfo(`原始关键词: ${keywordRaw}`);
    keyword = validator.normalizeKeyword(keyword);
    const keywordMessage = validator.keywordError(keyword);
    if (keywordMessage) {
      throw new CliFail("INVALID_KEYWORD", keywordMessage, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        sort,
        time,
        region,
        limit,
      });
    }
    utils.printInfo(`清洗后关键词: ${keyword}`);
    try {
      [sort, time, limit] = validator.assertSearchOptions(sort, time, limit);
      region = normalizeSearchRegion(region);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "search",
        keyword_raw: keywordRaw,
        keyword,
        sort,
        time,
        region,
        limit,
      });
    }
    utils.printInfo(
      `排序: ${sort}, 时间: ${time}, 地区: ${region || "(默认美国区)"}, 数量: ${limit}`,
    );

    const request = {
      command: "search",
      keyword_raw: keywordRaw,
      keyword,
      sort,
      time,
      limit,
    };
    if (region) request.region = region;

    return {
      request,
      ctx: { keyword, sort, time, limit, region },
    };
  },
  async execute(token, prepared) {
    const { keyword, sort, time, limit, region } = prepared.ctx;
    const taskId = await search.createSearchTask(
      token,
      keyword,
      sort,
      time,
      limit,
      region,
    );
    utils.printSuccess("搜索任务创建成功, 正在搜索中...");
    return search.getSearchTask(
      token,
      keyword,
      sort,
      time,
      limit,
      taskId,
      region,
    );
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的视频",
  successMessage: "搜索任务完成",
  logFilename(prepared, startTime) {
    const { keyword, sort, time, limit, region } = prepared.ctx;
    const regionPart = region ? `_${region}` : "";
    return `${startTime}_${keyword}_${sort}_${time}${regionPart}_${limit}_search.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `搜索任务完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
