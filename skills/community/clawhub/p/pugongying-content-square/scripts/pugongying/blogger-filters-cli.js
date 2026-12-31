#!/usr/bin/env node

const api = require("../api/blogger-search");
const utils = require("../utils/utils");
const {
  FILTER_DICT_KEYS,
  FILTER_DICT_META,
  FILTERS_LIMIT_DEFAULT,
  assertBloggerFiltersOptions,
  formatFilterDictEntries,
} = require("../validate/blogger-search");
const { buildHelp } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const toInt = (v) => Number(v);

const SCHEMA = {
  flags: {
    "--key": {
      alias: "-k",
      key: "key",
      type: "string",
      default: "",
      desc: "字典键（逗号分隔多个；省略查全部，建议按键查）。可用: " + FILTER_DICT_KEYS.join(","),
    },
    "--search": {
      alias: "-q",
      key: "search",
      type: "string",
      default: "",
      desc: "按关键词本地筛选候选值（直接返回可填入 blogger-search 的 value / 路径 / ID）",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: FILTERS_LIMIT_DEFAULT,
      transform: toInt,
      desc: `每个字典键最多返回的候选条数（1-500，默认 ${FILTERS_LIMIT_DEFAULT}；仅非 --raw 生效）`,
    },
    "--raw": {
      key: "raw",
      type: "boolean",
      default: false,
      desc: "输出接口原始树结构（不展开、不截断；areas/industry_crowd 体积较大，慎用）",
    },
    "--save": {
      key: "save",
      type: "boolean",
      default: false,
      desc: "完整结果落盘（或 GUAIKEI_ENABLE_LOG=1）",
    },
    "--dry-run": {
      key: "dry_run",
      type: "boolean",
      default: false,
      desc: "只校验参数，不请求接口（免 Key）",
    },
  },
};

function printHelp() {
  const keyLines = FILTER_DICT_KEYS.map((k) => {
    const m = FILTER_DICT_META[k];
    return `  - ${k}（${m.label}）→ ${m.cli_flag}：${m.format_hint}`;
  }).join("\n");

  process.stderr.write(
    buildHelp(
      SCHEMA,
      'node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" [选项]',
      [
        'node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key content_tags --search "美妆"',
        'node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key audience20 --search "户外"',
        'node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key industry_crowd --search "汽车" --limit 20',
        'node "{baseDir}/scripts/pugongying/blogger-filters-cli.js" --key activities',
      ],
    ) +
      "\n\n可用字典键（同步查询，不扣费，须配 GUAIKEI_API_TOKEN）:\n" +
      keyLines +
      "\n\n注意:\n" +
      "  - 帮助写到 stderr；业务结果信封写到 stdout\n" +
      "  - 默认展开为可直接填入 blogger-search-cli.js 的候选值；全量字典较大，推荐 --key + --search\n" +
      "  - 返回中 items[].value（或 industry_first/industry_second）可直接原样传参，勿手写错别字\n",
  );
}

runCommand({
  name: "blogger-filters",
  schema: SCHEMA,
  printHelp,
  requireArgs: false,
  failLabel: "查询筛选字典失败",
  prepare(parsed) {
    let opts;
    try {
      opts = assertBloggerFiltersOptions(parsed);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "blogger-filters",
      });
    }
    utils.printInfo(
      `筛选字典 key=${opts.keys.length ? opts.keys.join(",") : "(全部)"}, search=${opts.search || "-"}, raw=${opts.raw}`,
    );
    return {
      request: {
        command: "blogger-filters",
        keys: opts.keys,
        search: opts.search,
        limit: opts.limit,
        raw: opts.raw,
      },
      ctx: opts,
    };
  },
  async execute(token, prepared) {
    const opts = prepared.ctx;
    const { data, syncedAt } = await api.fetchBloggerFilters(token, opts.keys);
    const entries = formatFilterDictEntries(data, {
      keys: opts.keys,
      search: opts.search,
      limit: opts.limit,
      raw: opts.raw,
      syncedAt,
    });
    return { results: entries };
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage(prepared) {
    if (prepared.ctx.search) {
      return `筛选字典中未找到包含 "${prepared.ctx.search}" 的候选项`;
    }
    return "筛选字典暂未同步或无匹配字典键";
  },
  successMessage: "筛选字典查询完成",
  logFilename(prepared, startTime) {
    const p = prepared.ctx;
    const k = p.keys.length ? p.keys.join("_") : "all";
    return `${startTime}_${k}_bf.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `筛选字典完成, 共返回 ${envelope.results.length} 组字典`;
  },
});
