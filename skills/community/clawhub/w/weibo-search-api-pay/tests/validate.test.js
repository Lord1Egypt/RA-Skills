const { describe, it } = require("node:test");
const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const {
  takeInt,
  parseArgs,
  buildPayload,
  describeResult,
  publicCode,
} = require("../scripts/run");
const {
  parseWeiboUrl,
  extractWeiboUrl,
  WEIBO_MESSAGE,
  parsePostUrl,
  extractPostUid,
  POST_URL_MESSAGE,
} = require("../scripts/url");
const { normalizeKeyword, keywordError } = require("../scripts/keyword");
const { paymentFrom402, statusCode, pickTrace } = require("../scripts/pay");
const config = require("../scripts/config");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

const hotSpec = {
  action: "wb_hot",
  required: [],
  numbers: [],
  defaults: { category: "realtimehot", out_trade_no: "" },
  rules: {
    category: {
      kind: "string",
      label: "热搜类目",
      flag: "--category",
      minRunes: 1,
      maxRunes: 32,
      oneOf: config.HOT_CATEGORIES,
    },
  },
  body(values) {
    const category =
      values.category == null || values.category === ""
        ? "realtimehot"
        : String(values.category).trim();
    return { category };
  },
};

const searchSpec = {
  action: "wb_search",
  limitText: "付费版微博搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["search_type", "limit"],
  defaults: { search_type: 1, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    search_type: { kind: "int", flag: "--search-type", oneOf: [1, 2, 3, 4, 5, 6, 7] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  body(values) {
    return {
      keyword: values.keyword,
      search_type: values.search_type,
      limit: values.limit,
    };
  },
};

const commentSpec = {
  action: "wb_comment",
  urlKind: "weibo",
  limitText: "付费版微博评论最多 50 条。",
  required: ["url"],
  numbers: ["sort", "limit"],
  defaults: { sort: 0, limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 50, planLimit: true },
  },
  body(values) {
    return { url: values.url, sort: values.sort, limit: values.limit };
  },
};

const postSpec = {
  action: "wb_post",
  urlKind: "post",
  limitText: "付费版微博博主作品最多 30 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 0, max: 30, planLimit: true },
  },
  body(values) {
    return { url: values.url, limit: values.limit };
  },
};

function dryRun(script, args) {
  const result = spawnSync(process.execPath, [path.join(root, "scripts", script), ...args], {
    encoding: "utf8",
  });
  assert.equal(result.status, 0, result.stderr || result.stdout);
  return JSON.parse(result.stdout.trim().split("\n").pop());
}

function dryRunFail(script, args) {
  const result = spawnSync(process.execPath, [path.join(root, "scripts", script), ...args], {
    encoding: "utf8",
  });
  assert.notEqual(result.status, 0, result.stdout);
  return JSON.parse(result.stdout.trim().split("\n").pop());
}

describe("config", () => {
  it("matches package and skill pay paths", () => {
    assert.equal(config.SKILL_ID, "weibo-search-api-pay");
    assert.equal(config.SKILL_VERSION, pkg.version);
    assert.equal(config.HOST, "www.guaikei.com");
    assert.equal(config.INVOKE_PATH, "/skillpay/invoke");
    assert.equal(config.TASK_PATH, "/skillpay/weibo/task");
  });
});

describe("url", () => {
  it("parses weibo detail and mobile links, keeps query", () => {
    assert.equal(
      parseWeiboUrl("https://weibo.com/detail/123?from=share"),
      "https://weibo.com/detail/123?from=share",
    );
    assert.equal(parseWeiboUrl("https://m.weibo.cn/status/456"), "https://m.weibo.cn/status/456");
    assert.equal(parseWeiboUrl("https://www.kuaishou.com/profile/1"), "");
  });

  it("extracts url from share text", () => {
    const raw = "分享看看 https://weibo.com/detail/999 一起讨论";
    assert.equal(extractWeiboUrl(raw), "https://weibo.com/detail/999");
    assert.match(WEIBO_MESSAGE, /weibo\.com/);
  });

  it("parses post uid and profile urls; rejects detail", () => {
    assert.equal(extractPostUid("6105713761"), "6105713761");
    assert.equal(extractPostUid("https://weibo.com/u/6105713761"), "6105713761");
    assert.equal(extractPostUid("https://weibo.com/6105713761?from=x"), "6105713761");
    assert.equal(extractPostUid("https://m.weibo.cn/u/6105713761"), "6105713761");
    assert.equal(extractPostUid("https://weibo.com/detail/123"), "");
    assert.equal(parsePostUrl("6105713761"), "6105713761");
    assert.equal(
      parsePostUrl("看看 https://weibo.com/u/6105713761 主页"),
      "https://weibo.com/u/6105713761",
    );
    assert.equal(parsePostUrl("https://weibo.com/detail/123"), "");
    assert.match(POST_URL_MESSAGE, /UID/);
  });
});

describe("keyword", () => {
  it("rejects links and special chars", () => {
    assert.equal(normalizeKeyword("  AI   教程  "), "AI 教程");
    assert.ok(keywordError("https://weibo.com/x"));
    assert.ok(keywordError("a&b"));
    assert.equal(keywordError("AI 教程"), "");
  });
});

describe("buildPayload", () => {
  it("builds hot / search / post / comment bodies", () => {
    const hot = buildPayload(hotSpec, { category: "fun", out_trade_no: "" });
    assert.equal(hot.payload.action, "wb_hot");
    assert.equal(hot.payload.category, "fun");

    const search = buildPayload(searchSpec, {
      keyword: "AI 教程",
      search_type: 2,
      limit: 10,
      out_trade_no: "",
    });
    assert.equal(search.payload.action, "wb_search");
    assert.equal(search.payload.search_type, 2);
    assert.equal(search.payload.limit, 10);

    const post = buildPayload(postSpec, {
      url: "6105713761",
      limit: 0,
      out_trade_no: "",
    });
    assert.equal(post.payload.action, "wb_post");
    assert.equal(post.payload.url, "6105713761");
    assert.equal(post.payload.limit, 0);

    const comment = buildPayload(commentSpec, {
      url: "看这条 https://weibo.com/detail/1?x=1 哈",
      sort: 1,
      limit: 20,
      out_trade_no: "",
    });
    assert.equal(comment.payload.action, "wb_comment");
    assert.equal(comment.payload.url, "https://weibo.com/detail/1?x=1");
    assert.equal(comment.payload.sort, 1);
  });

  it("returns PLAN_LIMIT over monthly caps", () => {
    const overSearch = buildPayload(searchSpec, {
      keyword: "AI",
      search_type: 1,
      limit: 31,
      out_trade_no: "",
    });
    assert.equal(overSearch.error.code, "PLAN_LIMIT");

    const overPost = buildPayload(postSpec, {
      url: "6105713761",
      limit: 31,
      out_trade_no: "",
    });
    assert.equal(overPost.error.code, "PLAN_LIMIT");

    const overComment = buildPayload(commentSpec, {
      url: "https://weibo.com/detail/1",
      sort: 0,
      limit: 51,
      out_trade_no: "",
    });
    assert.equal(overComment.error.code, "PLAN_LIMIT");
  });

  it("rejects detail url for post", () => {
    const bad = buildPayload(postSpec, {
      url: "https://weibo.com/detail/123",
      limit: 10,
      out_trade_no: "",
    });
    assert.equal(bad.error.code, "INVALID_ARGS");
    assert.match(bad.error.message, /UID|主页/);
  });

  it("rejects invalid enums", () => {
    const badHot = buildPayload(hotSpec, { category: "unknown", out_trade_no: "" });
    assert.equal(badHot.error.code, "INVALID_ARGS");

    const badType = buildPayload(searchSpec, {
      keyword: "AI",
      search_type: 61,
      limit: 10,
      out_trade_no: "",
    });
    assert.equal(badType.error.code, "INVALID_ARGS");
  });
});

describe("describeResult", () => {
  it("treats arrays as success and empty", () => {
    assert.equal(describeResult("wb_hot", [{ title: "a" }]).status, "success");
    assert.equal(describeResult("wb_search", []).status, "empty");
    assert.equal(describeResult("wb_comment", [{ text: "hi" }]).status, "success");
  });

  it("treats post object with user or list as success", () => {
    assert.equal(describeResult("wb_post", { user: { name: "a" }, post: [] }).status, "success");
    assert.equal(describeResult("wb_post", { post: [{ text: "x" }], user: {} }).status, "success");
    assert.equal(describeResult("wb_post", { post: [], user: {} }).status, "empty");
  });
});

describe("cli dry-run", () => {
  it("prints request without paying", () => {
    const hot = dryRun("hot-cli.js", ["--dry-run"]);
    assert.equal(hot.status, "dry_run");
    assert.equal(hot.request.action, "wb_hot");
    assert.equal(hot.request.category, "realtimehot");

    const search = dryRun("search-cli.js", [
      "--keyword",
      "AI 教程",
      "--search-type",
      "5",
      "--limit",
      "10",
      "--dry-run",
    ]);
    assert.equal(search.request.action, "wb_search");
    assert.equal(search.request.search_type, 5);
    assert.equal(search.request.limit, 10);

    const comment = dryRun("comment-cli.js", [
      "--url",
      "https://weibo.com/detail/123",
      "--sort",
      "1",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(comment.request.action, "wb_comment");
    assert.equal(comment.request.sort, 1);

    const post = dryRun("post-cli.js", ["--url", "6105713761", "--limit", "0", "--dry-run"]);
    assert.equal(post.request.action, "wb_post");
    assert.equal(post.request.url, "6105713761");
    assert.equal(post.request.limit, 0);
    assert.equal(post.request.skill_version, pkg.version);
  });

  it("fails over limit before pay", () => {
    const fail = dryRunFail("search-cli.js", ["--keyword", "AI", "--limit", "31", "--dry-run"]);
    assert.equal(fail.error_code, "PLAN_LIMIT");
    const postFail = dryRunFail("post-cli.js", ["--url", "6105713761", "--limit", "31", "--dry-run"]);
    assert.equal(postFail.error_code, "PLAN_LIMIT");
  });
});

describe("pay helpers", () => {
  it("parses 402 payment envelope", () => {
    const paid = paymentFrom402({
      status: 402,
      headers: {
        "x-out-trade-no": "S1",
        "weixinpay-required": "CODE",
      },
      json: { amount: "0.20", out_trade_no: "S1" },
    });
    assert.equal(paid.paymentRequired, true);
    assert.equal(paid.outTradeNo, "S1");
    assert.equal(paid.paymentCode, "CODE");
    assert.equal(statusCode({ status: 429 }), "RATE_LIMITED");
    assert.equal(pickTrace({ headers: { "x-request-id": "r1" }, json: {} }), "r1");
  });
});

describe("parseArgs", () => {
  it("maps --search-type and json-args", () => {
    assert.equal(takeInt("10"), 10);
    const parsed = parseArgs(
      ["node", "x", "--json-args", "{\"keyword\":\"AI\",\"search_type\":2,\"limit\":5}"],
      searchSpec,
    );
    assert.equal(parsed.values.keyword, "AI");
    assert.equal(parsed.values.search_type, 2);
    assert.equal(parsed.values.limit, 5);
  });
});

describe("publicCode", () => {
  it("passes known codes", () => {
    assert.equal(publicCode("PLAN_LIMIT"), "PLAN_LIMIT");
    assert.equal(publicCode("SOMETHING_ELSE"), "API_ERROR");
  });
});
