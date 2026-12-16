/**
 * 内容广场参数白名单（与后端校验口径一致）。
 */

const INDUSTRY_L1 = new Set([
  "母婴",
  "家用电器",
  "3C数码",
  "食品饮料",
  "美妆个护",
  "汽车出行",
  "本地生活",
  "日化家清",
  "医疗健康",
  "宠物（新）",
  "家居家装",
  "出行旅游",
  "教育培训",
  "金融行业",
  "医疗医美",
  "免税平台",
  "服饰鞋包",
  "珠宝配饰",
  "运动户外",
  "文玩娱乐",
  "到店综合",
  "奢侈品",
  "互联网",
  "影像婚美",
  "房地产",
]);

const CONTENT_CATEGORY_NAMES = new Set([
  "美妆",
  "护肤",
  "个人护理",
  "母婴",
  "时尚",
  "美食",
  "家居家装",
  "影视综资讯",
  "运动健身",
  "宠物",
  "文化艺术",
  "兴趣爱好",
  "生活记录",
  "教育",
  "职场",
  "情感",
  "摄影",
  "游戏",
  "科技数码",
  "出行旅游",
  "音乐",
  "搞笑",
  "健康养生",
  "汽车",
  "婚嫁",
  "商业财经",
  "素材",
  "其他",
]);

const THEMES = new Set([
  "吃播",
  "双品对比",
  "活动分享",
  "选购攻略",
  "问答类",
  "仿妆变装",
  "采访类",
  "单品推荐",
  "经验教程",
  "探店打卡",
  "生活剧情",
  "新品预告",
  "创意内容",
  "知识科普",
  "测评类",
  "好物合集",
  "试色",
  "情感话题",
  "OOTD",
  "手工制作",
  "开箱",
]);

const CONTENT_TYPES = new Set([0, 1, 2, 3, 5, 6, 11, -1]);

function boardHas(board, field) {
  if (field === "content_type") {
    return [1, 2, 3, 5, 6, 7, 8].includes(board);
  }
  if (field === "placement") {
    return [2, 3, 5, 7, 8].includes(board);
  }
  if (field === "theme") {
    return [2, 4, 5, 7, 8].includes(board);
  }
  return false;
}

function sortOK(board, sort) {
  if (sort === 0) return true;
  if (sort >= 1 && sort <= 8) return true;
  if (sort >= 9 && sort <= 11) return board === 3 || board === 6;
  if (sort >= 12 && sort <= 17) return board === 4;
  return false;
}

function categoryOK(v) {
  if (!v) return true;
  let name = "";
  if (v.startsWith("内容类目#")) name = v.slice("内容类目#".length);
  else if (v.startsWith("所属行业#")) name = v.slice("所属行业#".length);
  else return false;
  return CONTENT_CATEGORY_NAMES.has(name);
}

function industryOK(board, v) {
  if (!v) return true;
  if (board === 1) return false;
  if (board === 3 || board === 6) {
    // 仅一级电商类目；含 # 的多级路径当前不放行
    return [...v].length <= 64 && !v.includes("#");
  }
  return INDUSTRY_L1.has(v);
}

/**
 * @returns {object} 规范化后的参数（仅校验，不静默改非法值为默认）
 */
function assertContentSquareOptions(raw) {
  const board = raw.type == null || raw.type === 0 ? 1 : Number(raw.type);
  if (!Number.isInteger(board) || board < 1 || board > 8) {
    throw new Error("榜单 type 无效, 允许 1-8");
  }

  const out = {
    type: board,
    keyword: raw.keyword == null ? "" : String(raw.keyword).trim(),
    sort: raw.sort == null ? 0 : Number(raw.sort),
    time: raw.time == null ? 0 : Number(raw.time),
    category: raw.category == null ? "" : String(raw.category).trim(),
    industry: raw.industry == null ? "" : String(raw.industry).trim(),
    note_type: raw.note_type == null ? 0 : Number(raw.note_type),
    content_type: raw.content_type == null ? 0 : Number(raw.content_type),
    author_type: raw.author_type == null ? 0 : Number(raw.author_type),
    placement: raw.placement == null ? 0 : Number(raw.placement),
    marketing_target:
      raw.marketing_target == null ? 0 : Number(raw.marketing_target),
    theme: raw.theme == null ? "" : String(raw.theme).trim(),
    sub_biz_type: raw.sub_biz_type == null ? 0 : Number(raw.sub_biz_type),
    price_kind: raw.price_kind == null ? 0 : Number(raw.price_kind),
    price_min: raw.price_min == null ? 0 : Number(raw.price_min),
    price_max: raw.price_max == null ? 0 : Number(raw.price_max),
    fans_min: raw.fans_min == null ? 0 : Number(raw.fans_min),
    fans_max: raw.fans_max == null ? 0 : Number(raw.fans_max),
    limit: raw.limit == null ? 0 : Number(raw.limit),
  };

  // 与 assets schema integer、后端 FlexInt 对齐：拒绝小数 / NaN
  const INT_KEYS = [
    "type",
    "sort",
    "time",
    "note_type",
    "content_type",
    "author_type",
    "placement",
    "marketing_target",
    "sub_biz_type",
    "price_kind",
    "price_min",
    "price_max",
    "fans_min",
    "fans_max",
    "limit",
  ];
  for (const k of INT_KEYS) {
    if (!Number.isInteger(out[k])) {
      throw new Error(`${k} 须为整数，收到: ${raw[k]}`);
    }
  }

  if ([...out.keyword].length > 200) {
    throw new Error("关键词长度不能超过200个字符");
  }
  if (!sortOK(board, out.sort)) {
    throw new Error(`排序 sort ${out.sort} 在当前榜单无效`);
  }
  if (out.time !== 0 && ![3, 7, 14, 30].includes(out.time)) {
    throw new Error("统计窗口 time 无效, 允许 0、3、7、14、30");
  }
  if (out.limit !== 0 && (out.limit < 1 || out.limit > 1000)) {
    throw new Error("limit 无效, 允许 1-1000（省略则由服务端按套餐默认）");
  }
  if (![0, 1, 2].includes(out.note_type)) {
    throw new Error("note_type 无效, 允许 0、1、2");
  }
  if (
    out.content_type !== 0 &&
    (!boardHas(board, "content_type") || !CONTENT_TYPES.has(out.content_type))
  ) {
    throw new Error(`content_type ${out.content_type} 在当前榜单无效`);
  }
  if (out.category && (board !== 1 || !categoryOK(out.category))) {
    throw new Error(
      "category 仅榜 1 支持，格式为 内容类目#名称 或 所属行业#名称（名称须为固定类目）",
    );
  }
  if (out.industry) {
    if (board === 1) throw new Error("industry 不用于榜 1，请用 category");
    if (!industryOK(board, out.industry)) {
      throw new Error(
        board === 3 || board === 6
          ? "industry 须为电商一级类目（≤64 字），暂不支持二级 # 路径"
          : "industry 须为固定一级行业名（如 美妆个护、母婴），当前 API 不接受二级 # 路径",
      );
    }
  }
  if (
    out.author_type !== 0 &&
    (board !== 4 || (out.author_type !== 1 && out.author_type !== 2))
  ) {
    throw new Error("author_type 仅榜 4，允许 1 或 2");
  }
  if (
    out.placement !== 0 &&
    (!boardHas(board, "placement") || out.placement < 1 || out.placement > 3)
  ) {
    throw new Error("placement 仅榜 2、3、5、7、8，允许 1-3");
  }
  if (
    out.marketing_target !== 0 &&
    (board !== 3 ||
      (out.marketing_target !== 3 && out.marketing_target !== 8))
  ) {
    throw new Error("marketing_target 仅榜 3，允许 3 或 8");
  }
  if (out.theme && (!boardHas(board, "theme") || !THEMES.has(out.theme))) {
    throw new Error("theme 不在该榜可选题材中");
  }
  if (
    out.sub_biz_type !== 0 &&
    (board !== 8 || ![1, 2, 3].includes(out.sub_biz_type))
  ) {
    throw new Error("sub_biz_type 仅榜 8，允许 1、2、3");
  }
  if (out.price_kind !== 0 || out.price_min !== 0 || out.price_max !== 0) {
    if (
      board !== 4 ||
      (out.price_kind !== 1 && out.price_kind !== 2) ||
      out.price_min < 0 ||
      out.price_max < out.price_min ||
      (out.price_min === 0 && out.price_max === 0)
    ) {
      throw new Error(
        "创作者报价仅榜 4：price_kind 为 1 或 2，且 price_min、price_max 不全为 0",
      );
    }
  }
  if (out.fans_min !== 0 || out.fans_max !== 0) {
    if (board !== 4 || out.fans_min < 0 || out.fans_max < out.fans_min) {
      throw new Error("创作者粉丝区间仅榜 4，且 fans_max 不能小于 fans_min");
    }
  }

  return out;
}

module.exports = {
  INDUSTRY_L1,
  CONTENT_CATEGORY_NAMES,
  THEMES,
  assertContentSquareOptions,
  boardHas,
};
