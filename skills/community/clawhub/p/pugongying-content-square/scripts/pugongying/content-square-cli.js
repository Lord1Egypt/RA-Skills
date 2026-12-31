#!/usr/bin/env node

const api = require("../api/content-square");
const utils = require("../utils/utils");
const { assertContentSquareOptions } = require("../validate/content-square");
const { buildHelp, taskControlFlags } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const toInt = (v) => Number(v);

const SCHEMA = {
  flags: {
    "--type": {
      key: "type",
      type: "number",
      default: 1,
      transform: toInt,
      desc: "榜单 1小红书热门 2产品种草 3电商推广 4蒲公英合作 5客资收集 6电商热门 7种草直达 8应用推广",
    },
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      default: "",
      desc: "关键词，可空；英文逗号分隔批量",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "排序 0默认 1曝光量 2阅读量 3阅读率 4互动量 5互动率 6点赞量 7收藏量 8评论量；榜3/6可9-11笔记支付；榜4可12-17站外转化/成本",
    },
    "--time": {
      alias: "-t",
      key: "time",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "近 N 日: 0不限, 3, 7, 14, 30",
    },
    "--category": {
      key: "category",
      type: "string",
      default: "",
      desc: "仅榜1: 内容类目#美食 或 所属行业#母婴",
    },
    "--industry": {
      key: "industry",
      type: "string",
      default: "",
      desc: "所属行业。榜2/4/5/7/8 为一级行业名；榜3/6 为电商类目文案",
    },
    "--note-type": {
      key: "note_type",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "内容类型 0不限 1图文 2视频",
    },
    "--content-type": {
      key: "content_type",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "内容来源 1博主合作笔记 2明星合作笔记 3员工笔记 5买手笔记 6专业号笔记 11主理人笔记 -1用户笔记；榜4勿传",
    },
    "--author-type": {
      key: "author_type",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者类型，仅榜4: 1蒲公英博主 2明星",
    },
    "--placement": {
      key: "placement",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "流量场域 1发现 2搜索 3视频内流（与蒲公英 UI 一致）；仅榜2/3/5/7/8",
    },
    "--marketing-target": {
      key: "marketing_target",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "仅榜3: 3商品推广 8直播推广",
    },
    "--theme": {
      key: "theme",
      type: "string",
      default: "",
      desc: "题材中文，如 测评类、开箱；仅榜2/4/5/7/8",
    },
    "--sub-biz-type": {
      key: "sub_biz_type",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "应用推广子类型，仅榜8: 1应用下载 2小程序推广 3应用唤起",
    },
    "--price-kind": {
      key: "price_kind",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者报价类型，仅榜4: 1图文 2视频，须配 price-min/max",
    },
    "--price-min": {
      key: "price_min",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者报价下限，仅榜4",
    },
    "--price-max": {
      key: "price_max",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者报价上限，仅榜4",
    },
    "--fans-min": {
      key: "fans_min",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者粉丝下限，仅榜4",
    },
    "--fans-max": {
      key: "fans_max",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "创作者粉丝上限，仅榜4",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "条数 1-1000；省略则按次默认34、包月默认10。勿擅自加大",
    },
    ...taskControlFlags(),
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
      desc: "只校验参数，不创建任务",
    },
  },
};

function printHelp() {
  process.stderr.write(
    buildHelp(
      SCHEMA,
      'node "{baseDir}/scripts/pugongying/content-square-cli.js" [选项]',
      [
        'node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 2 --industry "美妆个护" --limit 10',
        'node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 1 --category "内容类目#美食" --note-type 2',
        'node "{baseDir}/scripts/pugongying/content-square-cli.js" --type 5 --industry "家居家装" --placement 1 --limit 10',
      ],
    ) +
      "\n\n注意:\n" +
      "  - 帮助写到 stderr；业务结果信封写到 stdout\n" +
      "  - {baseDir} = OpenClaw/ClawHub 技能根（含 SKILL.md）；须解析为绝对路径，勿原样拼命令\n" +
      "  - 这是蒲公英「内容广场」热门榜，不是小红书关键词全站搜索\n" +
      "  - 各榜可用筛选项不同；非法组合直接失败，不会改成默认再跑\n" +
      "  - 榜 2/4/5/7/8 的 industry 目前只接受一级行业名（见 references/options.md）\n" +
      "  - Windows/PowerShell：优先传统 flag；勿用单引号 --json-args 当兜底\n" +
      "  - --version 仅打印纯文本版本号；--doctor / --dry-run 走统一 JSON 信封\n",
  );
}

runCommand({
  name: "content-square",
  schema: SCHEMA,
  printHelp,
  requireArgs: false,
  failLabel: "内容广场失败",
  prepare(parsed) {
    let opts;
    try {
      opts = assertContentSquareOptions(parsed);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "content-square",
      });
    }
    utils.printInfo(
      `榜单 type=${opts.type}, industry=${opts.industry || "-"}, category=${opts.category || "-"}, limit=${opts.limit || "(默认)"}`,
    );
    return {
      request: { command: "content-square", ...opts },
      ctx: opts,
    };
  },
  create(token, prepared) {
    return api.createContentSquareTask(token, prepared.ctx);
  },
  createOk: "内容广场任务创建成功, 正在拉取...",
  getById(token, id) {
    return api.getContentSquareTask(token, null, id);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的内容",
  successMessage: "内容广场任务完成",
  logFilename(prepared, startTime) {
    const p = prepared.ctx;
    if (p.resume) return `${startTime}_${prepared.request.id}_cs.json`;
    return `${startTime}_t${p.type}_${p.industry || p.category || "all"}_${p.limit || 0}_cs.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `内容广场完成, 共返回 ${envelope.results.length} 条结果`;
  },
});
