#!/usr/bin/env node

const api = require("../api/blogger-search");
const utils = require("../utils/utils");
const {
  assertBloggerSearchOptions,
  parseBloggerSearchJsonArgs,
} = require("../validate/blogger-search");
const { buildHelp, taskControlFlags } = require("../utils/args");
const { runCommand, CliFail } = require("../utils/runCommand");

const toInt = (v) => Number(v);

const SCHEMA = {
  jsonArgsParser: parseBloggerSearchJsonArgs,
  flags: {
    // 顶层参数
    "--keyword": {
      alias: "-k",
      key: "keyword",
      type: "string",
      default: "",
      desc: "搜索词（≤50字）；留空表示只按条件筛选",
    },
    "--search-type": {
      key: "search_type",
      type: "number",
      default: 1,
      transform: toInt,
      desc: "搜索范围：1 搜笔记（默认），0 搜昵称",
    },
    "--column": {
      key: "column",
      type: "string",
      default: "comprehensiverank",
      desc: "排序字段（34 个固定键，默认 comprehensiverank，见 references/blogger-options.md）",
    },
    "--sort": {
      alias: "-s",
      key: "sort",
      type: "string",
      default: "desc",
      desc: "排序方向：desc 降序（默认），asc 升序",
    },
    "--limit": {
      alias: "-l",
      key: "limit",
      type: "number",
      default: 0,
      transform: toInt,
      desc: "条数 1-1000；省略则按量默认 20、包月默认/最多 10。勿擅自加大",
    },

    // 1. 营销目标 goal
    "--market-target": {
      key: "market_target",
      type: "string",
      default: "",
      desc: "营销目标（8 个固定键：曝光 estimateAllCpm/mAccumImpNum/readCost/mValidRawReadFeedNum；种草 estimateEngageCost/mEngagementNum90d；转化 estimateCpuv/mCpuvNum）",
    },

    // 2. 博主画像 blogger
    "--content-tag": {
      key: "content_tag",
      type: "string",
      multiple: true,
      desc: "博主类目（一级/二级裸名，逗号分隔或重复传参，查 filters key=content_tags）",
    },
    "--personal-tags": {
      key: "personal_tags",
      type: "string",
      multiple: true,
      desc: "博主人设（一/二/三级裸名，查 filters key=personal_tags）",
    },
    "--feature-tags": {
      key: "feature_tags",
      type: "string",
      multiple: true,
      desc: "擅长内容（一/二级裸名，查 filters key=feature_tags）",
    },
    "--content-theme": {
      key: "content_theme",
      type: "string",
      multiple: true,
      desc: "内容题材（仅一级名称，查 filters key=content_theme）",
    },
    "--audience20": {
      key: "audience20",
      type: "string",
      multiple: true,
      desc: '二十大人群（一级裸名，二级须 "一级 一级-二级"，查 filters key=audience20）',
    },
    "--note-scene": {
      key: "note_scene",
      type: "string",
      multiple: true,
      desc: "笔记类目（含根节点空格全路径，查 filters key=note_scenes）",
    },
    "--consumer-behavior": {
      key: "consumer_behavior",
      type: "string",
      multiple: true,
      desc: "预估消费行为（含根节点空格全路径，查 filters key=consumer_behavior）",
    },
    "--industry-crowd": {
      key: "industry_crowd",
      type: "string",
      multiple: true,
      desc: "行业特色画像（最深层叶子数字 ID，查 filters key=industry_crowd）",
    },
    "--location": {
      key: "location",
      type: "string",
      multiple: true,
      desc: "博主地域（省/市/区县裸地名，查 filters key=areas）",
    },
    "--gender": {
      key: "gender",
      type: "string",
      default: "",
      desc: "博主性别：男 或 女（不限勿传）",
    },
    "--signed": {
      key: "signed",
      type: "number",
      transform: toInt,
      desc: "签约类型：0 个人博主，1 机构博主（不限勿传）",
    },

    // 3. 粉丝画像 fans
    "--fans-count": {
      key: "fans_count",
      type: "string",
      default: "",
      desc: '粉丝量区间，格式 "min:max" / "min:" / ":max"（如 10000:50000）',
    },
    "--fans-age": {
      key: "fans_age",
      type: "number",
      transform: toInt,
      desc: "粉丝年龄占比高：1(<18) 2(18～24) 3(25～34) 4(35～44) 5(>44)",
    },
    "--fans-gender": {
      key: "fans_gender",
      type: "number",
      transform: toInt,
      desc: "粉丝性别占比高：1 男性占比高，2 女性占比高",
    },
    "--fans-marital": {
      key: "fans_marital",
      type: "number",
      transform: toInt,
      desc: "家庭身份：0 未婚，1 已婚",
    },
    "--fans-consumption": {
      key: "fans_consumption",
      type: "number",
      transform: toInt,
      desc: "消费水平：0 低消费，1 中消费，2 高消费",
    },
    "--fans-child-age": {
      key: "fans_child_age",
      type: "string",
      multiple: true,
      desc: "母婴阶段（逗号分隔或重复传）：0备孕 2:0-6月 3:7-12月 4:1-3岁 5:4-6岁 6:7-12岁 7孕早期 8孕晚期",
    },
    "--fans-device-price": {
      key: "fans_device_price",
      type: "string",
      multiple: true,
      desc: "手机价格：0-999 / 1000-1999 / ... / 7000-7999 / 8000+",
    },
    "--fans-device-brand": {
      key: "fans_device_brand",
      type: "string",
      multiple: true,
      desc: "手机品牌：苹果/华为/OPPO/VIVO/荣耀/小米/一加/魅族/中兴/联想",
    },
    "--fans-location": {
      key: "fans_location",
      type: "string",
      multiple: true,
      desc: "粉丝地域（省/市裸地名，不含区县，查 filters key=fans_areas）",
    },

    // 4. 日常笔记 note
    "--note-imp": {
      key: "note_imp",
      type: "string",
      default: "",
      desc: '日常曝光中位数区间（如 5000:50000）',
    },
    "--note-read": {
      key: "note_read",
      type: "string",
      default: "",
      desc: '日常阅读中位数区间（如 5000:）',
    },
    "--note-inter": {
      key: "note_inter",
      type: "string",
      default: "",
      desc: '日常互动中位数区间（如 200:2000）',
    },
    "--thousand-like": {
      key: "thousand_like",
      type: "string",
      default: "",
      desc: '千赞笔记比例区间（百分比 0-100，如 20:40 表示 20%-40%）',
    },
    "--note-type": {
      key: "note_type",
      type: "number",
      transform: toInt,
      desc: "笔记类型：1 图文笔记为主，2 视频笔记为主",
    },

    // 5. 合作表现 coop
    "--pic-price": {
      key: "pic_price",
      type: "string",
      default: "",
      desc: '图文报价区间（元，如 1000:10000）',
    },
    "--video-price": {
      key: "video_price",
      type: "string",
      default: "",
      desc: '视频报价区间（元，如 :20000）',
    },
    "--order-count": {
      key: "order_count",
      type: "string",
      default: "",
      desc: '近 30 日合作订单数区间（如 1:20）',
    },
    "--reply-48h": {
      key: "reply_48h",
      type: "string",
      default: "",
      desc: '邀约 48h 回复率区间（百分比 0-100，如 80: 表示 ≥80%）',
    },
    "--coop-industry": {
      key: "coop_industry",
      type: "string",
      default: "",
      desc: "近期合作行业：美妆个护/食品饮料/母婴/3c及电器/日用百货/服装配饰/互联网/生活服务/家居建材/汽车",
    },
    "--coop-imp": {
      key: "coop_imp",
      type: "string",
      default: "",
      desc: "合作曝光中位数区间",
    },
    "--coop-read": {
      key: "coop_read",
      type: "string",
      default: "",
      desc: "合作阅读中位数区间",
    },
    "--coop-inter": {
      key: "coop_inter",
      type: "string",
      default: "",
      desc: "合作互动中位数区间",
    },
    "--cpuv": {
      key: "cpuv",
      type: "string",
      default: "",
      desc: "外溢进店中位数区间",
    },
    "--estimate-cpuv": {
      key: "estimate_cpuv",
      type: "string",
      default: "",
      desc: "预估外溢进店单价区间",
    },
    "--pic-cpm": {
      key: "pic_cpm",
      type: "string",
      default: "",
      desc: "图文预估 CPM 区间",
    },
    "--video-cpm": {
      key: "video_cpm",
      type: "string",
      default: "",
      desc: "视频预估 CPM 区间",
    },
    "--pic-read-price": {
      key: "pic_read_price",
      type: "string",
      default: "",
      desc: "图文预估阅读单价区间",
    },
    "--video-read-price": {
      key: "video_read_price",
      type: "string",
      default: "",
      desc: "视频预估阅读单价区间",
    },
    "--pic-engage-cost": {
      key: "pic_engage_cost",
      type: "string",
      default: "",
      desc: "图文预估互动单价区间",
    },
    "--video-engage-cost": {
      key: "video_engage_cost",
      type: "string",
      default: "",
      desc: "视频预估互动单价区间",
    },

    // 6. 直播数据 live
    "--live-count": {
      key: "live_count",
      type: "string",
      default: "",
      desc: "近 30 天直播场次区间（如 1:10）",
    },
    "--avg-viewer": {
      key: "avg_viewer",
      type: "string",
      default: "",
      desc: "场均观播人数区间",
    },
    "--avg-gmv": {
      key: "avg_gmv",
      type: "string",
      default: "",
      desc: "场均销售额区间（近 90 日口径）",
    },

    // 7. 精选博主 / 一键剔除 flags
    "--is-star": {
      key: "is_star",
      type: "boolean",
      default: false,
      desc: "仅看明星博主",
    },
    "--high-quality": {
      key: "high_quality",
      type: "boolean",
      default: false,
      desc: "仅看优质博主",
    },
    "--new-high-quality": {
      key: "new_high_quality",
      type: "boolean",
      default: false,
      desc: "仅看新锐博主",
    },
    "--note-and-live": {
      key: "note_and_live",
      type: "boolean",
      default: false,
      desc: "笔记+直播均可合作",
    },
    "--exclude-low-active": {
      key: "exclude_low_active",
      type: "boolean",
      default: false,
      desc: "剔除低活博主",
    },
    "--exclude-fans-down": {
      key: "exclude_fans_down",
      type: "boolean",
      default: false,
      desc: "剔除掉粉博主",
    },
    "--industry-first": {
      key: "industry_first",
      type: "string",
      default: "",
      desc: "行业推荐博主 · 一级行业（查 filters key=industry_tags）",
    },
    "--industry-second": {
      key: "industry_second",
      type: "string",
      default: "",
      desc: "行业推荐博主 · 二级行业（须同时传 --industry-first）",
    },
    "--activity-codes": {
      key: "activity_codes",
      type: "string",
      multiple: true,
      desc: "热门活动 code（查 filters key=activities）",
    },

    // 运行控制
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
      desc: "只校验参数，不创建任务（免 Key）",
    },
  },
};

function printHelp() {
  process.stderr.write(
    buildHelp(
      SCHEMA,
      'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" [选项]',
      [
        'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --keyword "咖啡" --limit 10',
        'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美妆,面部保养,面部清洁" --fans-count "10000:50000" --column mEngagementNum --limit 10',
        'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --live-count "1:10" --avg-viewer "1000:" --avg-gmv "5000:" --note-and-live --column avgAgmv90d --limit 10',
        'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --content-tag "美食" --location "北京,东城区" --fans-location "北京,福建" --fans-count "10000:" --limit 10',
        'node "{baseDir}/scripts/pugongying/blogger-search-cli.js" --coop-imp "10000:" --coop-read "3000:" --coop-inter "200:" --cpuv "500:" --estimate-cpuv ":50" --pic-cpm ":300" --video-cpm ":400" --pic-engage-cost ":20" --video-engage-cost ":30" --column accumCoopImpMedinNum30d --limit 10',
      ],
    ) +
      "\n\n注意:\n" +
      "  - 帮助写到 stderr；业务结果信封写到 stdout\n" +
      "  - 对应蒲公英「找博主 → 笔记博主广场」（不含直播博主广场、智能找K助手及品牌私密关系筛选）\n" +
      "  - 树形筛选项（类目/人设/人群/笔记类目/消费行为/画像/地域/活动）请先用 blogger-filters-cli.js 查询\n" +
      "  - 区间用 min:max / min: / :max（如 10000:50000、:10000、80:）；百分比按 0-100 填\n" +
      "  - 勿传「全部」「不限」；空结果但请求成功在按量套餐下仍按 1 页计费，先 --dry-run 验参\n" +
      "  - Windows/PowerShell：优先传统 flag；--json-args 接受与接口同结构的嵌套 JSON（适合 bash/cmd/直接 spawn）\n",
  );
}

runCommand({
  name: "blogger-search",
  schema: SCHEMA,
  printHelp,
  requireArgs: false,
  failLabel: "找博主失败",
  prepare(parsed) {
    let opts;
    try {
      opts = assertBloggerSearchOptions(parsed);
    } catch (error) {
      throw new CliFail("INVALID_ARGS", error.message, 2, {
        command: "blogger-search",
      });
    }
    utils.printInfo(
      `找博主 keyword=${opts.keyword || "-"}, search_type=${opts.search_type}, column=${opts.column} ${opts.sort}, limit=${opts.limit || "(默认)"}`,
    );
    return {
      request: { command: "blogger-search", ...opts },
      ctx: opts,
    };
  },
  create(token, prepared) {
    return api.createBloggerSearchTask(token, prepared.ctx);
  },
  createOk: "找博主任务创建成功, 正在拉取...",
  getById(token, id) {
    return api.getBloggerSearchTask(token, null, id);
  },
  isEmpty(results) {
    return !Array.isArray(results) || results.length === 0;
  },
  emptyMessage: "没有找到匹配的博主",
  successMessage: "找博主任务完成",
  logFilename(prepared, startTime) {
    const p = prepared.ctx;
    if (p.resume) return `${startTime}_${prepared.request.id}_bs.json`;
    const kw = (p.keyword || "filter").replace(/[\\/:*?"<>|\s]+/g, "_").slice(0, 24);
    return `${startTime}_${kw}_${p.column}_${p.limit || 0}_bs.json`;
  },
  stderrMessage(_prepared, _results, envelope) {
    return `找博主完成, 共返回 ${envelope.results.length} 位博主`;
  },
});
