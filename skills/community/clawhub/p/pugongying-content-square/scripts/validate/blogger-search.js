/**
 * 蒲公英找博主（笔记博主广场）与筛选字典的参数校验、规范化及字典展开。
 * 固定枚举口径与后端校验一致；动态 12 键树形字典仅做格式与规则校验，具体取值由筛选字典接口查询。
 */

const constants = require("../config/constants");
const { parseMaxWait } = require("../utils/args");

const KEYWORD_MAX = 50;
const ARRAY_MAX_ITEMS = 30;
const ARRAY_ITEM_MAX_LEN = 64;
const RANGE_MAX_BOUND = 1e12;
const LIMIT_MAX = 1000;
const FILTERS_LIMIT_DEFAULT = 50;
const FILTERS_LIMIT_MAX = 500;

const SORT_COLUMNS = new Set([
  "comprehensiverank",
  "fansCount",
  "price",
  "clickNum",
  "mEngagementNum",
  "accumCommonImpMedinNum30d",
  "accumPicCommonImpMedinNum30d",
  "accumVideoCommonImpMedinNum30d",
  "pictureClickMidNum",
  "videoClickMidNum",
  "pictureInterMidNum",
  "videoInterMidNum",
  "thousandLikePercent30",
  "pictureThousandLikePercent30",
  "videoThousandLikePercent30",
  "hundredLikePercent30",
  "pictureHundredLikePercent30",
  "videoHundredLikePercent30",
  "videoFinishRate",
  "accumCoopImpMedinNum30d",
  "readMidCoop30",
  "interMidCoop30",
  "mCpuvNum30d",
  "picturePrice",
  "videoPrice",
  "pictureReadCost",
  "videoReadCost",
  "inviteReply48hNumRatio",
  "fans30GrowthRate",
  "fansActiveIn28dLv",
  "fansEngageNum30dLv",
  "kliveCnt30d",
  "avgLiveViewerNum",
  "avgAgmv90d",
]);

const MARKET_TARGETS = new Set([
  "estimateAllCpm",
  "mAccumImpNum",
  "readCost",
  "mValidRawReadFeedNum",
  "estimateEngageCost",
  "mEngagementNum90d",
  "estimateCpuv",
  "mCpuvNum",
]);

const DEVICE_PRICES = new Set([
  "0-999",
  "1000-1999",
  "2000-2999",
  "3000-3999",
  "4000-4999",
  "5000-5999",
  "6000-6999",
  "7000-7999",
  "8000+",
]);

const DEVICE_BRANDS = new Set([
  "苹果",
  "华为",
  "OPPO",
  "VIVO",
  "荣耀",
  "小米",
  "一加",
  "魅族",
  "中兴",
  "联想",
]);

const COOP_INDUSTRIES = new Set([
  "美妆个护",
  "食品饮料",
  "母婴",
  "3c及电器",
  "日用百货",
  "服装配饰",
  "互联网",
  "生活服务",
  "家居建材",
  "汽车",
]);

const CHILD_AGES = new Set([0, 2, 3, 4, 5, 6, 7, 8]);

const FILTER_DICT_KEYS = [
  "content_tags",
  "personal_tags",
  "feature_tags",
  "content_theme",
  "audience20",
  "note_scenes",
  "consumer_behavior",
  "industry_crowd",
  "areas",
  "fans_areas",
  "industry_tags",
  "activities",
];

const FILTER_DICT_KEY_ALIASES = {
  content_tags: "content_tags",
  contentTags: "content_tags",
  personal_tags: "personal_tags",
  personalTags: "personal_tags",
  personalTagsV2: "personal_tags",
  feature_tags: "feature_tags",
  featureTags: "feature_tags",
  content_theme: "content_theme",
  contentTheme: "content_theme",
  audience20: "audience20",
  audienceGroup: "audience20",
  note_scenes: "note_scenes",
  contentScenes: "note_scenes",
  industryTag: "note_scenes",
  consumer_behavior: "consumer_behavior",
  consumerBehavior: "consumer_behavior",
  consumeBehaviorTag: "consumer_behavior",
  industry_crowd: "industry_crowd",
  automotiveIndustryTag: "industry_crowd",
  areas: "areas",
  fans_areas: "fans_areas",
  fansAreas: "fans_areas",
  industry_tags: "industry_tags",
  industryTags: "industry_tags",
  activities: "activities",
};

const FILTER_DICT_META = {
  content_tags: {
    label: "博主类目",
    target_field: "blogger.content_tag",
    cli_flag: "--content-tag",
    format_hint: "一级或二级类目裸名",
  },
  personal_tags: {
    label: "博主人设",
    target_field: "blogger.personal_tags",
    cli_flag: "--personal-tags",
    format_hint: "一/二/三级人设标签裸名",
  },
  feature_tags: {
    label: "擅长内容",
    target_field: "blogger.feature_tags",
    cli_flag: "--feature-tags",
    format_hint: "一/二级擅长内容裸名",
  },
  content_theme: {
    label: "内容题材",
    target_field: "blogger.content_theme",
    cli_flag: "--content-theme",
    format_hint: "仅支持一级内容题材名称",
  },
  audience20: {
    label: "二十大人群",
    target_field: "blogger.audience20",
    cli_flag: "--audience20",
    format_hint: '一级填裸名；二级须写成 "一级 一级-二级"',
  },
  note_scenes: {
    label: "笔记类目",
    target_field: "blogger.note_scene",
    cli_flag: "--note-scene",
    format_hint: "须填含根节点的空格全路径",
  },
  consumer_behavior: {
    label: "预估消费行为",
    target_field: "blogger.consumer_behavior",
    cli_flag: "--consumer-behavior",
    format_hint: "须填含根节点的空格全路径",
  },
  industry_crowd: {
    label: "行业特色画像",
    target_field: "blogger.industry_crowd",
    cli_flag: "--industry-crowd",
    format_hint: "须填最深层叶子的数字 ID",
  },
  areas: {
    label: "博主地域",
    target_field: "blogger.location",
    cli_flag: "--location",
    format_hint: "支持省/市/区县裸地名",
  },
  fans_areas: {
    label: "粉丝地域",
    target_field: "fans.location",
    cli_flag: "--fans-location",
    format_hint: "支持省/市裸地名（不支持区县）",
  },
  industry_tags: {
    label: "行业推荐博主",
    target_field: "flags.industry_first / flags.industry_second",
    cli_flag: "--industry-first / --industry-second",
    format_hint: "传二级行业时必须同时传一级行业",
  },
  activities: {
    label: "热门活动",
    target_field: "flags.activity_codes",
    cli_flag: "--activity-codes",
    format_hint: "填活动对应的 code",
  },
};

const ACCOUNT_BOUND_HINT_KEYS = new Set([
  "brand_user_id",
  "similar_user_id",
  "similar_blogger_id",
  "similar_type",
  "exclude_cooperated",
  "exclude_invited",
  "filter_intention",
  "brand_ids",
  "exclude_brands",
]);

const ALLOWED_TOP_KEYS = new Set([
  "keyword",
  "search_type",
  "column",
  "sort",
  "limit",
  "goal",
  "blogger",
  "fans",
  "note",
  "coop",
  "live",
  "flags",
  "id",
  "max_wait",
  "dry_run",
  "save",
]);

const ALLOWED_GROUP_KEYS = {
  goal: new Set(["market_target"]),
  blogger: new Set([
    "content_tag",
    "personal_tags",
    "feature_tags",
    "content_theme",
    "audience20",
    "industry_crowd",
    "consumer_behavior",
    "note_scene",
    "gender",
    "location",
    "signed",
  ]),
  fans: new Set([
    "count",
    "age",
    "gender",
    "marital_status",
    "consumption_level",
    "child_age",
    "device_price",
    "device_brand",
    "location",
  ]),
  note: new Set([
    "imp_median",
    "read_median",
    "inter_median",
    "thousand_like_percent",
    "note_type",
  ]),
  coop: new Set([
    "pic_price",
    "video_price",
    "order_count",
    "reply_48h_ratio",
    "industry",
    "imp_median",
    "read_median",
    "inter_median",
    "cpuv",
    "estimate_cpuv",
    "pic_cpm",
    "video_cpm",
    "pic_read_price",
    "video_read_price",
    "pic_engage_cost",
    "video_engage_cost",
  ]),
  live: new Set(["live_count", "avg_viewer", "avg_gmv"]),
  flags: new Set([
    "is_star",
    "high_quality",
    "new_high_quality",
    "note_and_live",
    "exclude_low_active",
    "exclude_fans_down",
    "industry_first",
    "industry_second",
    "activity_codes",
  ]),
};

function isPlainObject(v) {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

function isAllDigits(s) {
  return typeof s === "string" && /^\d+$/.test(s);
}

function checkUnknownKeys(obj, allowed, prefix) {
  for (const k of Object.keys(obj)) {
    if (!allowed.has(k)) {
      if (ACCOUNT_BOUND_HINT_KEYS.has(k)) {
        throw new Error(
          `${prefix ? prefix + "." : ""}${k} 不在当前支持的公开筛选范围内（不支持依赖品牌账号私密关系或相似博主的筛选）`,
        );
      }
      throw new Error(
        `--json-args 含未知字段: ${prefix ? prefix + "." : ""}${k}`,
      );
    }
  }
}

/**
 * 解析区间筛选：
 * - 字符串：支持 "min:max" / "min:" / ":max"，以及非负双端 "min-max"（如 "10000-50000"）
 * - 对象：{ min?: number, max?: number }（用于 --json-args）
 */
function parseRangeSpec(raw, field, opts = {}) {
  const maxCap = opts.maxCap == null ? RANGE_MAX_BOUND : opts.maxCap;
  const isPercent = opts.isPercent === true;

  if (raw === undefined || raw === null || raw === "") return undefined;

  let minVal;
  let maxVal;

  if (typeof raw === "string") {
    const s = raw.trim();
    if (!s) return undefined;
    let left = "";
    let right = "";
    if (s.includes(":")) {
      const parts = s.split(":");
      if (parts.length !== 2) {
        throw new Error(
          `${field} 区间格式无效，请用 "min:max"、"min:" 或 ":max"（收到: "${raw}"）`,
        );
      }
      left = parts[0].trim();
      right = parts[1].trim();
    } else if (/^\d+(?:\.\d+)?-\d+(?:\.\d+)?$/.test(s)) {
      const idx = s.indexOf("-");
      left = s.slice(0, idx);
      right = s.slice(idx + 1);
    } else {
      throw new Error(
        `${field} 区间格式无效，请用 "min:max"、"min:" 或 ":max"（如 "10000:50000"、":10000"、"80:"）`,
      );
    }
    if (left === "" && right === "") {
      throw new Error(`${field} 区间 min 与 max 不能同时为空`);
    }
    if (left !== "") {
      if (!/^-?\d+(?:\.\d+)?$/.test(left)) {
        throw new Error(`${field}.min 须为数字，收到: "${left}"`);
      }
      minVal = Number(left);
    }
    if (right !== "") {
      if (!/^-?\d+(?:\.\d+)?$/.test(right)) {
        throw new Error(`${field}.max 须为数字，收到: "${right}"`);
      }
      maxVal = Number(right);
    }
  } else if (isPlainObject(raw)) {
    for (const k of Object.keys(raw)) {
      if (k !== "min" && k !== "max") {
        throw new Error(`${field} 区间仅支持 min 与 max，收到未知键: ${k}`);
      }
    }
    if (raw.min !== undefined && raw.min !== null) {
      if (typeof raw.min !== "number" || !Number.isFinite(raw.min)) {
        throw new Error(`${field}.min 须为有限数字`);
      }
      minVal = raw.min;
    }
    if (raw.max !== undefined && raw.max !== null) {
      if (typeof raw.max !== "number" || !Number.isFinite(raw.max)) {
        throw new Error(`${field}.max 须为有限数字`);
      }
      maxVal = raw.max;
    }
    if (minVal === undefined && maxVal === undefined) {
      throw new Error(`${field} 区间 min 与 max 不能同时为空`);
    }
  } else {
    throw new Error(`${field} 须为区间字符串 "min:max" 或对象 {"min":x,"max":y}`);
  }

  const out = {};
  if (minVal !== undefined) {
    if (!Number.isFinite(minVal) || minVal < 0 || minVal > maxCap) {
      if (isPercent) {
        throw new Error(
          `${field}.min ${minVal} 无效，百分比按 0-100 填写（如 20 表示 20%）`,
        );
      }
      throw new Error(`${field}.min 超出允许范围（0-${maxCap}）`);
    }
    out.min = minVal;
  }
  if (maxVal !== undefined) {
    if (!Number.isFinite(maxVal) || maxVal < 0 || maxVal > maxCap) {
      if (isPercent) {
        throw new Error(
          `${field}.max ${maxVal} 无效，百分比按 0-100 填写（如 80 表示 80%）`,
        );
      }
      throw new Error(`${field}.max 超出允许范围（0-${maxCap}）`);
    }
    out.max = maxVal;
  }
  if (out.min !== undefined && out.max !== undefined && out.max < out.min) {
    throw new Error(`${field} 区间 max 不能小于 min`);
  }
  return out;
}

function normalizeStringArray(raw, field, opts = {}) {
  if (raw === undefined || raw === null) return undefined;
  const splitComma = opts.splitComma !== false;
  let pieces = [];
  if (typeof raw === "string") {
    if (raw.trim() === "") return undefined;
    pieces = splitComma ? raw.split(",") : [raw];
  } else if (Array.isArray(raw)) {
    if (raw.length === 0) return undefined;
    for (const item of raw) {
      if (typeof item !== "string") {
        throw new Error(`${field} 须为字符串数组`);
      }
      if (splitComma) {
        pieces.push(...item.split(","));
      } else {
        pieces.push(item);
      }
    }
  } else {
    throw new Error(`${field} 须为字符串或字符串数组`);
  }

  const seen = new Set();
  const res = [];
  for (const p of pieces) {
    const s = p.trim();
    if (!s) {
      throw new Error(`${field} 不能包含空值`);
    }
    if (s === "全部" || s === "不限") {
      throw new Error(`${field} 不支持 "${s}"，不限筛选时请勿传该字段`);
    }
    if ([...s].length > ARRAY_ITEM_MAX_LEN) {
      throw new Error(`${field} 单项长度不能超过 ${ARRAY_ITEM_MAX_LEN} 个字符`);
    }
    if (!seen.has(s)) {
      seen.add(s);
      res.push(s);
    }
  }
  if (res.length > ARRAY_MAX_ITEMS) {
    throw new Error(`${field} 最多支持 ${ARRAY_MAX_ITEMS} 项`);
  }
  res.sort();
  return res.length > 0 ? res : undefined;
}

function normalizeIntArray(raw, field, allowedSet, hint) {
  if (raw === undefined || raw === null) return undefined;
  let tokens = [];
  if (typeof raw === "string") {
    if (raw.trim() === "") return undefined;
    tokens = raw.split(",").map((s) => s.trim());
  } else if (Array.isArray(raw)) {
    if (raw.length === 0) return undefined;
    for (const item of raw) {
      if (typeof item === "string") {
        tokens.push(...item.split(",").map((s) => s.trim()));
      } else if (typeof item === "number") {
        tokens.push(item);
      } else {
        throw new Error(`${field} 须为整数数组`);
      }
    }
  } else {
    throw new Error(`${field} 须为整数数组或逗号分隔整数`);
  }

  const seen = new Set();
  const res = [];
  for (const tok of tokens) {
    if (tok === "") {
      throw new Error(`${field} 不能包含空值`);
    }
    const n = typeof tok === "number" ? tok : Number(tok);
    if (!Number.isInteger(n)) {
      throw new Error(`${field} 须为整数，收到: ${tok}`);
    }
    if (!allowedSet.has(n)) {
      throw new Error(`${field} ${n} 无效，${hint}`);
    }
    if (!seen.has(n)) {
      seen.add(n);
      res.push(n);
    }
  }
  if (res.length > ARRAY_MAX_ITEMS) {
    throw new Error(`${field} 最多支持 ${ARRAY_MAX_ITEMS} 项`);
  }
  res.sort((a, b) => a - b);
  return res.length > 0 ? res : undefined;
}

function parseOptionalEnumInt(raw, field, min, max, hint) {
  if (raw === undefined || raw === null || raw === "") return undefined;
  const n = Number(raw);
  if (!Number.isInteger(n)) {
    throw new Error(`${field} 须为整数，收到: ${raw}`);
  }
  if (n < min || n > max) {
    throw new Error(`${field} ${n} 无效，${hint}`);
  }
  return n;
}

/**
 * 解析 --json-args（与 POST /api/pugongying/blogger-search/find 同结构的嵌套 JSON，外加 dry_run/save）
 */
function parseBloggerSearchJsonArgs(obj) {
  if (!isPlainObject(obj)) {
    throw new Error("--json-args 须为 JSON 对象");
  }
  checkUnknownKeys(obj, ALLOWED_TOP_KEYS, "");

  for (const g of Object.keys(ALLOWED_GROUP_KEYS)) {
    if (obj[g] !== undefined) {
      if (!isPlainObject(obj[g])) {
        throw new Error(`参数 ${g} 须为 JSON 对象`);
      }
      checkUnknownKeys(obj[g], ALLOWED_GROUP_KEYS[g], g);
    }
  }

  if (obj.dry_run !== undefined && typeof obj.dry_run !== "boolean") {
    throw new Error("参数 dry_run 须为布尔值 true/false");
  }
  if (obj.save !== undefined && typeof obj.save !== "boolean") {
    throw new Error("参数 save 须为布尔值 true/false");
  }

  if (obj.id !== undefined && typeof obj.id !== "string") {
    throw new Error("参数 id 须为字符串");
  }

  return {
    _nested: true,
    id: obj.id,
    max_wait:
      obj.max_wait === undefined
        ? constants.MAX_WAIT_DEFAULT
        : parseMaxWait(obj.max_wait),
    keyword: obj.keyword,
    search_type: obj.search_type,
    column: obj.column,
    sort: obj.sort,
    limit: obj.limit,
    goal: obj.goal,
    blogger: obj.blogger,
    fans: obj.fans,
    note: obj.note,
    coop: obj.coop,
    live: obj.live,
    flags: obj.flags,
    dry_run: obj.dry_run === true,
    save: obj.save === true,
  };
}

function flatToNestedInput(parsed) {
  if (parsed && parsed._nested) {
    return parsed;
  }
  const p = parsed || {};
  return {
    keyword: p.keyword,
    search_type: p.search_type,
    column: p.column,
    sort: p.sort,
    limit: p.limit,
    goal: p.market_target ? { market_target: p.market_target } : undefined,
    blogger: {
      content_tag: p.content_tag,
      personal_tags: p.personal_tags,
      feature_tags: p.feature_tags,
      content_theme: p.content_theme,
      audience20: p.audience20,
      note_scene: p.note_scene,
      consumer_behavior: p.consumer_behavior,
      industry_crowd: p.industry_crowd,
      location: p.location,
      gender: p.gender,
      signed: p.signed,
    },
    fans: {
      count: p.fans_count,
      age: p.fans_age,
      gender: p.fans_gender,
      marital_status: p.fans_marital,
      consumption_level: p.fans_consumption,
      child_age: p.fans_child_age,
      device_price: p.fans_device_price,
      device_brand: p.fans_device_brand,
      location: p.fans_location,
    },
    note: {
      imp_median: p.note_imp,
      read_median: p.note_read,
      inter_median: p.note_inter,
      thousand_like_percent: p.thousand_like,
      note_type: p.note_type,
    },
    coop: {
      pic_price: p.pic_price,
      video_price: p.video_price,
      order_count: p.order_count,
      reply_48h_ratio: p.reply_48h,
      industry: p.coop_industry,
      imp_median: p.coop_imp,
      read_median: p.coop_read,
      inter_median: p.coop_inter,
      cpuv: p.cpuv,
      estimate_cpuv: p.estimate_cpuv,
      pic_cpm: p.pic_cpm,
      video_cpm: p.video_cpm,
      pic_read_price: p.pic_read_price,
      video_read_price: p.video_read_price,
      pic_engage_cost: p.pic_engage_cost,
      video_engage_cost: p.video_engage_cost,
    },
    live: {
      live_count: p.live_count,
      avg_viewer: p.avg_viewer,
      avg_gmv: p.avg_gmv,
    },
    flags: {
      is_star: p.is_star,
      high_quality: p.high_quality,
      new_high_quality: p.new_high_quality,
      note_and_live: p.note_and_live,
      exclude_low_active: p.exclude_low_active,
      exclude_fans_down: p.exclude_fans_down,
      industry_first: p.industry_first,
      industry_second: p.industry_second,
      activity_codes: p.activity_codes,
    },
  };
}

/**
 * 校验并规范化找博主参数（扁平 CLI 或嵌套 --json-args 统一入口）。
 * @returns {object} 与 POST /api/pugongying/blogger-search/find 同结构的规范化对象
 */
function assertBloggerSearchOptions(raw) {
  const input = flatToNestedInput(raw);
  const splitComma = !(raw && raw._nested);

  const keyword =
    input.keyword === undefined || input.keyword === null
      ? ""
      : String(input.keyword).trim();
  if (input.keyword !== undefined && input.keyword !== null && typeof input.keyword !== "string") {
    throw new Error("keyword 须为字符串");
  }
  if ([...keyword].length > KEYWORD_MAX) {
    throw new Error(`关键词长度不能超过 ${KEYWORD_MAX} 个字符`);
  }

  let searchType = 1;
  if (input.search_type !== undefined && input.search_type !== null) {
    const st = Number(input.search_type);
    if (!Number.isInteger(st) || (st !== 0 && st !== 1)) {
      throw new Error("search_type 无效，允许 1（搜笔记，默认）或 0（搜昵称）");
    }
    searchType = st;
  }

  let column = "comprehensiverank";
  if (input.column !== undefined && input.column !== null && String(input.column).trim() !== "") {
    if (typeof input.column !== "string") {
      throw new Error("column 须为字符串");
    }
    column = input.column.trim();
    if (!SORT_COLUMNS.has(column)) {
      throw new Error(`排序字段 column "${column}" 无效，见 references/blogger-options.md`);
    }
  }

  let sortDir = "desc";
  if (input.sort !== undefined && input.sort !== null && String(input.sort).trim() !== "") {
    if (typeof input.sort !== "string") {
      throw new Error("sort 须为字符串");
    }
    sortDir = input.sort.trim().toLowerCase();
    if (sortDir !== "desc" && sortDir !== "asc") {
      throw new Error(`排序方向 sort "${input.sort}" 无效，允许 desc 或 asc`);
    }
  }

  let limit = 0;
  if (input.limit !== undefined && input.limit !== null && input.limit !== "") {
    const lim = Number(input.limit);
    if (!Number.isInteger(lim)) {
      throw new Error(`limit 须为整数，收到: ${input.limit}`);
    }
    if (lim !== 0 && (lim < 1 || lim > LIMIT_MAX)) {
      throw new Error(
        `limit ${lim} 无效，允许 1-${LIMIT_MAX}（省略则按量默认 20、包月默认/最多 10）`,
      );
    }
    limit = lim;
  }

  const out = {
    keyword,
    search_type: searchType,
    column,
    sort: sortDir,
  };
  if (limit > 0) {
    out.limit = limit;
  }

  // 1. goal
  if (input.goal) {
    const mt =
      input.goal.market_target === undefined || input.goal.market_target === null
        ? ""
        : String(input.goal.market_target).trim();
    if (mt !== "") {
      if (!MARKET_TARGETS.has(mt)) {
        throw new Error(`goal.market_target "${mt}" 无效，允许 8 个固定营销目标键`);
      }
      out.goal = { market_target: mt };
    }
  }

  // 2. blogger
  if (input.blogger) {
    const b = {};
    const bIn = input.blogger;
    const arrFields = [
      ["content_tag", "blogger.content_tag"],
      ["personal_tags", "blogger.personal_tags"],
      ["feature_tags", "blogger.feature_tags"],
      ["content_theme", "blogger.content_theme"],
      ["audience20", "blogger.audience20"],
      ["note_scene", "blogger.note_scene"],
      ["consumer_behavior", "blogger.consumer_behavior"],
      ["industry_crowd", "blogger.industry_crowd"],
      ["location", "blogger.location"],
    ];
    for (const [k, label] of arrFields) {
      const arr = normalizeStringArray(bIn[k], label, { splitComma });
      if (arr) {
        if (k === "industry_crowd") {
          for (const v of arr) {
            if (!isAllDigits(v)) {
              throw new Error(
                `blogger.industry_crowd 取值 "${v}" 须为最深层叶子的数字 ID（请先用 blogger-filters --key industry_crowd 查询）`,
              );
            }
          }
        }
        b[k] = arr;
      }
    }
    if (bIn.gender !== undefined && bIn.gender !== null && String(bIn.gender).trim() !== "") {
      const g = String(bIn.gender).trim();
      if (g !== "男" && g !== "女") {
        throw new Error(`blogger.gender "${g}" 无效，允许 男 或 女（不限请勿传）`);
      }
      b.gender = g;
    }
    const signed = parseOptionalEnumInt(
      bIn.signed,
      "blogger.signed",
      0,
      1,
      "允许 0（个人博主）或 1（机构博主）；不限请勿传",
    );
    if (signed !== undefined) b.signed = signed;

    if (Object.keys(b).length > 0) out.blogger = b;
  }

  // 3. fans
  if (input.fans) {
    const f = {};
    const fIn = input.fans;
    const count = parseRangeSpec(fIn.count, "fans.count");
    if (count) f.count = count;

    const age = parseOptionalEnumInt(
      fIn.age,
      "fans.age",
      1,
      5,
      "允许 1(<18)/2(18～24)/3(25～34)/4(35～44)/5(>44)；不限请勿传",
    );
    if (age !== undefined) f.age = age;

    const gender = parseOptionalEnumInt(
      fIn.gender,
      "fans.gender",
      1,
      2,
      "允许 1（男性占比高）或 2（女性占比高）；不限请勿传",
    );
    if (gender !== undefined) f.gender = gender;

    const marital = parseOptionalEnumInt(
      fIn.marital_status,
      "fans.marital_status",
      0,
      1,
      "允许 0（未婚）或 1（已婚）；不限请勿传",
    );
    if (marital !== undefined) f.marital_status = marital;

    const consumption = parseOptionalEnumInt(
      fIn.consumption_level,
      "fans.consumption_level",
      0,
      2,
      "允许 0（低消费）/1（中消费）/2（高消费）；不限请勿传",
    );
    if (consumption !== undefined) f.consumption_level = consumption;

    const childAge = normalizeIntArray(
      fIn.child_age,
      "fans.child_age",
      CHILD_AGES,
      "允许 0/2/3/4/5/6/7/8（0备孕 2:0-6月 3:7-12月 4:1-3岁 5:4-6岁 6:7-12岁 7孕早期 8孕晚期）",
    );
    if (childAge) f.child_age = childAge;

    const devPrice = normalizeStringArray(fIn.device_price, "fans.device_price", {
      splitComma,
    });
    if (devPrice) {
      for (const v of devPrice) {
        if (!DEVICE_PRICES.has(v)) {
          throw new Error(
            `fans.device_price "${v}" 无效，允许 0-999 / 1000-1999 / ... / 7000-7999 / 8000+`,
          );
        }
      }
      f.device_price = devPrice;
    }

    const devBrand = normalizeStringArray(fIn.device_brand, "fans.device_brand", {
      splitComma,
    });
    if (devBrand) {
      for (const v of devBrand) {
        if (!DEVICE_BRANDS.has(v)) {
          throw new Error(
            `fans.device_brand "${v}" 无效，允许 苹果/华为/OPPO/VIVO/荣耀/小米/一加/魅族/中兴/联想`,
          );
        }
      }
      f.device_brand = devBrand;
    }

    const fansLoc = normalizeStringArray(fIn.location, "fans.location", {
      splitComma,
    });
    if (fansLoc) f.location = fansLoc;

    if (Object.keys(f).length > 0) out.fans = f;
  }

  // 4. note
  if (input.note) {
    const n = {};
    const nIn = input.note;
    const imp = parseRangeSpec(nIn.imp_median, "note.imp_median");
    if (imp) n.imp_median = imp;
    const read = parseRangeSpec(nIn.read_median, "note.read_median");
    if (read) n.read_median = read;
    const inter = parseRangeSpec(nIn.inter_median, "note.inter_median");
    if (inter) n.inter_median = inter;
    const tlp = parseRangeSpec(
      nIn.thousand_like_percent,
      "note.thousand_like_percent",
      { maxCap: 100, isPercent: true },
    );
    if (tlp) n.thousand_like_percent = tlp;

    const noteType = parseOptionalEnumInt(
      nIn.note_type,
      "note.note_type",
      1,
      2,
      "允许 1（图文笔记为主）或 2（视频笔记为主）；不限请勿传",
    );
    if (noteType !== undefined) n.note_type = noteType;

    if (Object.keys(n).length > 0) out.note = n;
  }

  // 5. coop
  if (input.coop) {
    const cp = {};
    const cIn = input.coop;
    const coopRanges = [
      ["pic_price", false],
      ["video_price", false],
      ["order_count", false],
      ["reply_48h_ratio", true],
      ["imp_median", false],
      ["read_median", false],
      ["inter_median", false],
      ["cpuv", false],
      ["estimate_cpuv", false],
      ["pic_cpm", false],
      ["video_cpm", false],
      ["pic_read_price", false],
      ["video_read_price", false],
      ["pic_engage_cost", false],
      ["video_engage_cost", false],
    ];
    for (const [k, isPercent] of coopRanges) {
      const r = parseRangeSpec(cIn[k], `coop.${k}`, {
        maxCap: isPercent ? 100 : RANGE_MAX_BOUND,
        isPercent,
      });
      if (r) cp[k] = r;
    }

    if (cIn.industry !== undefined && cIn.industry !== null && String(cIn.industry).trim() !== "") {
      const ind = String(cIn.industry).trim();
      if (ind === "不限" || ind === "全部") {
        throw new Error(`coop.industry 不支持 "${ind}"，不限筛选时请勿传该字段`);
      }
      if (!COOP_INDUSTRIES.has(ind)) {
        throw new Error(
          `coop.industry "${ind}" 无效，允许 美妆个护/食品饮料/母婴/3c及电器/日用百货/服装配饰/互联网/生活服务/家居建材/汽车`,
        );
      }
      cp.industry = ind;
    }

    if (Object.keys(cp).length > 0) out.coop = cp;
  }

  // 6. live
  if (input.live) {
    const lv = {};
    const lIn = input.live;
    const lc = parseRangeSpec(lIn.live_count, "live.live_count");
    if (lc) lv.live_count = lc;
    const av = parseRangeSpec(lIn.avg_viewer, "live.avg_viewer");
    if (av) lv.avg_viewer = av;
    const ag = parseRangeSpec(lIn.avg_gmv, "live.avg_gmv");
    if (ag) lv.avg_gmv = ag;
    if (Object.keys(lv).length > 0) out.live = lv;
  }

  // 7. flags
  if (input.flags) {
    const fl = {};
    const flIn = input.flags;
    const boolKeys = [
      "is_star",
      "high_quality",
      "new_high_quality",
      "note_and_live",
      "exclude_low_active",
      "exclude_fans_down",
    ];
    for (const k of boolKeys) {
      const v = flIn[k];
      if (v !== undefined && v !== null && typeof v !== "boolean") {
        throw new Error(`flags.${k} 须为布尔值 true/false`);
      }
      if (v === true) fl[k] = true;
    }

    const ind1 =
      flIn.industry_first === undefined || flIn.industry_first === null
        ? ""
        : String(flIn.industry_first).trim();
    const ind2 =
      flIn.industry_second === undefined || flIn.industry_second === null
        ? ""
        : String(flIn.industry_second).trim();
    if (ind1 === "全部" || ind1 === "不限" || ind2 === "全部" || ind2 === "不限") {
      throw new Error(
        "flags.industry_first/industry_second 不支持 全部/不限，不限时请勿传",
      );
    }
    if (ind2 !== "" && ind1 === "") {
      throw new Error("指定 flags.industry_second 时必须同时传入 flags.industry_first");
    }
    if ([...ind1].length > ARRAY_ITEM_MAX_LEN || [...ind2].length > ARRAY_ITEM_MAX_LEN) {
      throw new Error(`flags 行业名长度不能超过 ${ARRAY_ITEM_MAX_LEN} 个字符`);
    }
    if (ind1 !== "") {
      fl.industry_first = ind1;
      if (ind2 !== "") fl.industry_second = ind2;
    }

    const acts = normalizeStringArray(flIn.activity_codes, "flags.activity_codes", {
      splitComma,
    });
    if (acts) fl.activity_codes = acts;

    if (Object.keys(fl).length > 0) out.flags = fl;
  }

  return out;
}

/**
 * 校验 blogger-filters CLI 参数
 */
function assertBloggerFiltersOptions(raw) {
  const keyRaw = raw && raw.key != null ? String(raw.key).trim() : "";
  const search = raw && raw.search != null ? String(raw.search).trim() : "";
  const isRaw = raw && raw.raw === true;
  const limitRaw =
    raw && raw.limit !== undefined && raw.limit !== null && raw.limit !== 0
      ? Number(raw.limit)
      : FILTERS_LIMIT_DEFAULT;

  if (!Number.isInteger(limitRaw) || limitRaw < 1 || limitRaw > FILTERS_LIMIT_MAX) {
    throw new Error(`limit 无效，允许 1-${FILTERS_LIMIT_MAX}（默认 ${FILTERS_LIMIT_DEFAULT}）`);
  }
  if ([...search].length > ARRAY_ITEM_MAX_LEN) {
    throw new Error(`search 关键词长度不能超过 ${ARRAY_ITEM_MAX_LEN} 个字符`);
  }

  const keys = [];
  if (keyRaw !== "") {
    const seen = new Set();
    for (const part of keyRaw.split(",")) {
      const token = part.trim();
      if (!token) continue;
      const canon = FILTER_DICT_KEY_ALIASES[token];
      if (!canon) {
        throw new Error(
          `不支持的字典键 "${token}"，可用键: ${FILTER_DICT_KEYS.join(", ")}`,
        );
      }
      if (!seen.has(canon)) {
        seen.add(canon);
        keys.push(canon);
      }
    }
    if (keys.length === 0) {
      throw new Error(`--key 不能为空，可用键: ${FILTER_DICT_KEYS.join(", ")}`);
    }
  }

  return {
    keys,
    search,
    limit: limitRaw,
    raw: isRaw,
  };
}

// === 字典树展开（与后端 blogger_filter_dict.go 抽取逻辑保持一致） ===

function nodeLabel(m) {
  if (!isPlainObject(m)) return "";
  for (const k of ["taxonomy1Tag", "tagName", "label", "name", "areaName", "title"]) {
    if (typeof m[k] === "string" && m[k].trim() !== "") {
      return m[k].trim();
    }
  }
  return "";
}

function nodeValueStr(m) {
  if (!isPlainObject(m) || m.value === undefined || m.value === null) return "";
  return String(m.value).trim();
}

function nodeChildren(m) {
  if (!isPlainObject(m)) return [];
  for (const k of [
    "children",
    "taxonomy2Tags",
    "subTagList",
    "taxonomy3Tags",
    "subTags",
    "items",
    "list",
    "child",
    "nodes",
  ]) {
    if (Array.isArray(m[k]) && m[k].length > 0) {
      return m[k];
    }
  }
  return [];
}

function extractFlatNameItems(payload) {
  const seen = new Set();
  const out = [];
  const walk = (node, parents) => {
    if (Array.isArray(node)) {
      for (const item of node) walk(item, parents);
      return;
    }
    if (typeof node === "string") {
      const s = node.trim();
      if (s && !seen.has(s)) {
        seen.add(s);
        const path = parents.length ? [...parents, s].join(" / ") : s;
        out.push({ value: s, label: s, path });
      }
      return;
    }
    if (isPlainObject(node)) {
      const lbl = nodeLabel(node);
      const nextParents = lbl ? [...parents, lbl] : parents;
      if (lbl && !seen.has(lbl)) {
        seen.add(lbl);
        out.push({ value: lbl, label: lbl, path: nextParents.join(" / ") });
      }
      for (const child of nodeChildren(node)) {
        walk(child, nextParents);
      }
    }
  };
  walk(payload, []);
  return out;
}

function extractLevel1Items(payload) {
  if (!Array.isArray(payload)) return [];
  const seen = new Set();
  const out = [];
  for (const item of payload) {
    const lbl = typeof item === "string" ? item.trim() : nodeLabel(item);
    if (lbl && !seen.has(lbl)) {
      seen.add(lbl);
      out.push({ value: lbl, label: lbl });
    }
  }
  return out;
}

function extractAudience20Items(payload) {
  if (!Array.isArray(payload)) return [];
  let arr = payload;
  for (const item of arr) {
    if (isPlainObject(item) && nodeLabel(item) === "二十大人群") {
      const kids = nodeChildren(item);
      if (kids.length > 0) {
        arr = kids;
        break;
      }
    }
  }
  const seen = new Set();
  const out = [];
  for (const item of arr) {
    if (!isPlainObject(item)) continue;
    const l1 = nodeLabel(item);
    if (!l1) continue;
    if (!seen.has(l1)) {
      seen.add(l1);
      out.push({ value: l1, label: l1, path: l1 });
    }
    for (const child of nodeChildren(item)) {
      const l2 = typeof child === "string" ? child.trim() : nodeLabel(child);
      if (!l2) continue;
      let val;
      if (l2.startsWith(`${l1} `)) val = l2;
      else if (l2.startsWith(`${l1}-`)) val = `${l1} ${l2}`;
      else val = `${l1} ${l1}-${l2}`;
      if (!seen.has(val)) {
        seen.add(val);
        out.push({ value: val, label: l2, path: `${l1} / ${l2}` });
      }
    }
  }
  return out;
}

function extractFullPathItems(payload) {
  const seen = new Set();
  const out = [];
  const walk = (node, prefix) => {
    if (Array.isArray(node)) {
      for (const item of node) walk(item, prefix);
      return;
    }
    if (typeof node === "string") {
      const s = node.trim();
      if (!s) return;
      const full = prefix ? `${prefix} ${s}` : s;
      if (!seen.has(full)) {
        seen.add(full);
        out.push({ value: full, label: s, path: full });
      }
      return;
    }
    if (isPlainObject(node)) {
      const lbl = nodeLabel(node);
      const nextPrefix = lbl ? (prefix ? `${prefix} ${lbl}` : lbl) : prefix;
      if (lbl && !seen.has(nextPrefix)) {
        seen.add(nextPrefix);
        out.push({ value: nextPrefix, label: lbl, path: nextPrefix });
      }
      for (const child of nodeChildren(node)) {
        walk(child, nextPrefix);
      }
    }
  };
  walk(payload, "");
  return out;
}

function extractLeafValueItems(payload) {
  const seen = new Set();
  const out = [];
  const walk = (node, parents) => {
    if (Array.isArray(node)) {
      for (const item of node) walk(item, parents);
      return;
    }
    if (isPlainObject(node)) {
      const lbl = nodeLabel(node);
      const nextParents = lbl ? [...parents, lbl] : parents;
      const kids = nodeChildren(node);
      if (kids.length === 0) {
        const val = nodeValueStr(node);
        if (val && !seen.has(val)) {
          seen.add(val);
          out.push({
            value: val,
            label: lbl || val,
            path: nextParents.join(" / "),
          });
        }
        return;
      }
      for (const child of kids) walk(child, nextParents);
    }
  };
  walk(payload, []);
  return out;
}

function extractIndustryTagItems(payload) {
  if (!Array.isArray(payload)) return [];
  const seen = new Set();
  const out = [];
  for (const item of payload) {
    if (!isPlainObject(item)) continue;
    const l1 = nodeLabel(item);
    if (!l1) continue;
    const k1 = `${l1}\0`;
    if (!seen.has(k1)) {
      seen.add(k1);
      out.push({ industry_first: l1, label: l1 });
    }
    for (const child of nodeChildren(item)) {
      const l2 = typeof child === "string" ? child.trim() : nodeLabel(child);
      if (!l2) continue;
      const k2 = `${l1}\0${l2}`;
      if (!seen.has(k2)) {
        seen.add(k2);
        out.push({
          industry_first: l1,
          industry_second: l2,
          label: `${l1} / ${l2}`,
        });
      }
    }
  }
  return out;
}

function extractActivityItems(payload) {
  if (!Array.isArray(payload)) return [];
  const seen = new Set();
  const out = [];
  for (const item of payload) {
    if (!isPlainObject(item)) continue;
    const code = typeof item.code === "string" ? item.code.trim() : "";
    if (!code || seen.has(code)) continue;
    seen.add(code);
    const lbl =
      (typeof item.activityName === "string" && item.activityName.trim()) ||
      nodeLabel(item) ||
      code;
    out.push({ value: code, label: lbl });
  }
  return out;
}

function extractFilterDictItems(dictKey, payload) {
  switch (dictKey) {
    case "content_tags":
    case "personal_tags":
    case "feature_tags":
    case "areas":
    case "fans_areas":
      return extractFlatNameItems(payload);
    case "content_theme":
      return extractLevel1Items(payload);
    case "audience20":
      return extractAudience20Items(payload);
    case "note_scenes":
    case "consumer_behavior":
      return extractFullPathItems(payload);
    case "industry_crowd":
      return extractLeafValueItems(payload);
    case "industry_tags":
      return extractIndustryTagItems(payload);
    case "activities":
      return extractActivityItems(payload);
    default:
      return [];
  }
}

function formatFilterDictEntries(dataObj, opts = {}) {
  const searchLower = opts.search ? opts.search.toLowerCase() : "";
  const limit = opts.limit || FILTERS_LIMIT_DEFAULT;
  const rawMode = opts.raw === true;
  const syncedAt = opts.syncedAt || "";

  const entries = [];
  const orderedKeys =
    opts.keys && opts.keys.length > 0 ? opts.keys : FILTER_DICT_KEYS;

  for (const k of orderedKeys) {
    if (!dataObj || !Object.prototype.hasOwnProperty.call(dataObj, k)) continue;
    const payload = dataObj[k];
    const meta = FILTER_DICT_META[k] || {};

    if (rawMode) {
      entries.push({
        dict_key: k,
        label: meta.label || k,
        target_field: meta.target_field || "",
        cli_flag: meta.cli_flag || "",
        format_hint: meta.format_hint || "",
        ...(syncedAt ? { synced_at: syncedAt } : {}),
        raw: payload,
      });
      continue;
    }

    let items = extractFilterDictItems(k, payload);
    if (searchLower) {
      items = items.filter((it) => {
        const hay = [
          it.value,
          it.label,
          it.path,
          it.industry_first,
          it.industry_second,
        ]
          .filter(Boolean)
          .join(" ")
          .toLowerCase();
        return hay.includes(searchLower);
      });
      if (items.length === 0) continue;
    }

    const total = items.length;
    const sliced = items.slice(0, limit);
    entries.push({
      dict_key: k,
      label: meta.label || k,
      target_field: meta.target_field || "",
      cli_flag: meta.cli_flag || "",
      format_hint: meta.format_hint || "",
      ...(syncedAt ? { synced_at: syncedAt } : {}),
      total,
      returned: sliced.length,
      truncated: total > sliced.length,
      items: sliced,
    });
  }

  return entries;
}

module.exports = {
  KEYWORD_MAX,
  ARRAY_MAX_ITEMS,
  ARRAY_ITEM_MAX_LEN,
  RANGE_MAX_BOUND,
  LIMIT_MAX,
  FILTERS_LIMIT_DEFAULT,
  FILTERS_LIMIT_MAX,
  SORT_COLUMNS,
  MARKET_TARGETS,
  DEVICE_PRICES,
  DEVICE_BRANDS,
  COOP_INDUSTRIES,
  CHILD_AGES,
  FILTER_DICT_KEYS,
  FILTER_DICT_KEY_ALIASES,
  FILTER_DICT_META,
  parseRangeSpec,
  parseBloggerSearchJsonArgs,
  assertBloggerSearchOptions,
  assertBloggerFiltersOptions,
  extractFilterDictItems,
  formatFilterDictEntries,
};
