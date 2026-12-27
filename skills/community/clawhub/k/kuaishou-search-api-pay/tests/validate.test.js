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
  parseVideoUrl,
  parseProfileUrl,
  isBareAmbiguous3x,
  BARE_3X_MESSAGE,
} = require("../scripts/url");
const { paymentFrom402, statusCode, pickTrace } = require("../scripts/pay");
const config = require("../scripts/config");
const pkg = require("../package.json");

const root = path.join(__dirname, "..");

const searchSpec = {
  action: "ks_search",
  limitText: "付费版快手搜索最多 30 条。",
  required: ["keyword"],
  numbers: ["sort", "time", "duration", "limit"],
  defaults: { sort: 0, time: 0, duration: 0, limit: 10, out_trade_no: "" },
  rules: {
    keyword: { kind: "string", label: "关键词", minRunes: 1, maxRunes: 50 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1, 2] },
    time: { kind: "int", flag: "--time", oneOf: [0, 1, 7, 30] },
    duration: { kind: "int", flag: "--duration", oneOf: [0, 1, 2, 3] },
    limit: { kind: "int", flag: "--limit", min: 1, max: 30, planLimit: true },
  },
  body(values) {
    return {
      keyword: values.keyword,
      sort: values.sort,
      time: values.time,
      duration: values.duration,
      limit: values.limit,
    };
  },
};

const postSpec = {
  action: "ks_post",
  urlKind: "profile",
  limitText: "付费版快手博主作品最多 50 条。",
  required: ["url"],
  numbers: ["sort", "limit"],
  defaults: { sort: 1, limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    sort: { kind: "int", flag: "--sort", oneOf: [0, 1] },
    limit: { kind: "int", flag: "--limit", min: 0, max: 50, planLimit: true },
  },
  body(values) {
    return { url: values.url, sort: values.sort, limit: values.limit };
  },
};

const commentSpec = {
  action: "ks_comment",
  urlKind: "video",
  limitText: "付费版快手评论最多 60 条。",
  required: ["url"],
  numbers: ["limit"],
  defaults: { limit: 10, out_trade_no: "" },
  rules: {
    url: { kind: "string", label: "链接", minRunes: 1, maxRunes: 255 },
    limit: { kind: "int", flag: "--limit", min: 1, max: 60, planLimit: true },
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

describe("config", () => {
  it("matches package and skill pay paths", () => {
    assert.equal(config.SKILL_ID, "kuaishou-search-api-pay");
    assert.equal(config.SKILL_VERSION, pkg.version);
    assert.equal(config.HOST, "www.guaikei.com");
    assert.equal(config.INVOKE_PATH, "/skillpay/invoke");
    assert.equal(config.TASK_PATH, "/skillpay/kuaishou/task");
  });
});

describe("url", () => {
  it("parses profile and numeric user_id", () => {
    assert.equal(
      parseProfileUrl("https://www.kuaishou.com/profile/3xabc"),
      "https://www.kuaishou.com/profile/3xabc",
    );
    assert.equal(parseProfileUrl("123456789"), "123456789");
    assert.equal(parseProfileUrl("3xabc"), "");
    assert.equal(isBareAmbiguous3x("3xabc"), true);
    assert.match(BARE_3X_MESSAGE, /3x/);
  });

  it("parses video urls and bare 3x for comments", () => {
    assert.equal(
      parseVideoUrl("https://www.kuaishou.com/short-video/3xvid"),
      "https://www.kuaishou.com/short-video/3xvid",
    );
    assert.equal(parseVideoUrl("https://v.kuaishou.com/AbCd"), "https://v.kuaishou.com/AbCd");
    assert.equal(parseVideoUrl("3xvid"), "3xvid");
    assert.equal(parseVideoUrl("https://www.kuaishou.com/profile/3xabc"), "");
  });

  it("extracts url from share text", () => {
    const share = "这个视频不错 https://www.kuaishou.com/short-video/3xshare 复制打开快手";
    assert.equal(parseVideoUrl(share), "https://www.kuaishou.com/short-video/3xshare");
  });
});

describe("buildPayload", () => {
  it("builds search payload", () => {
    const { payload, error } = buildPayload(searchSpec, {
      keyword: "具身智能",
      sort: 2,
      time: 7,
      duration: 1,
      limit: 10,
    });
    assert.equal(error, undefined);
    assert.equal(payload.skill_id, "kuaishou-search-api-pay");
    assert.equal(payload.action, "ks_search");
    assert.equal(payload.sort, 2);
    assert.equal(payload.time, 7);
    assert.equal(payload.duration, 1);
    assert.equal(payload.limit, 10);
  });

  it("rejects search over plan limit", () => {
    const { error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 0,
      duration: 0,
      limit: 31,
    });
    assert.equal(error.code, "PLAN_LIMIT");
  });

  it("rejects illegal search time", () => {
    const { error } = buildPayload(searchSpec, {
      keyword: "AI",
      sort: 0,
      time: 2,
      duration: 0,
      limit: 10,
    });
    assert.equal(error.code, "INVALID_ARGS");
  });

  it("builds post and comment payloads", () => {
    const post = buildPayload(postSpec, {
      url: "https://www.kuaishou.com/profile/3xabc",
      sort: 0,
      limit: 0,
    });
    assert.equal(post.error, undefined);
    assert.equal(post.payload.action, "ks_post");
    assert.equal(post.payload.limit, 0);
    assert.equal(post.payload.sort, 0);

    const comment = buildPayload(commentSpec, {
      url: "3xvid",
      limit: 40,
    });
    assert.equal(comment.error, undefined);
    assert.equal(comment.payload.action, "ks_comment");
    assert.equal(comment.payload.url, "3xvid");
  });

  it("rejects bare 3x for post", () => {
    const { error } = buildPayload(postSpec, { url: "3xabc", sort: 1, limit: 10 });
    assert.equal(error.code, "INVALID_ARGS");
    assert.match(error.message, /3x|主页|视频/);
  });
});

describe("describeResult", () => {
  it("handles search array and post object", () => {
    assert.equal(describeResult("ks_search", [{ id: "1" }]).status, "success");
    assert.equal(describeResult("ks_search", []).status, "empty");
    assert.equal(
      describeResult("ks_post", { post: [], user: { user_name: "a", fan: 1 } }).status,
      "success",
    );
    assert.equal(describeResult("ks_post", { post: [], user: {} }).status, "empty");
    assert.equal(describeResult("ks_comment", [{ content: "hi" }]).status, "success");
  });
});

describe("helpers", () => {
  it("takeInt / publicCode / parseArgs", () => {
    assert.equal(takeInt("12"), 12);
    assert.equal(publicCode("PENDING"), "PENDING");
    assert.equal(publicCode("SOMETHING_ELSE"), "API_ERROR");
    const parsed = parseArgs(
      ["node", "x", "--keyword", "AI", "--sort", "2", "--limit", "10"],
      searchSpec,
    );
    assert.equal(parsed.values.keyword, "AI");
    assert.equal(parsed.values.sort, 2);
    assert.equal(parsed.values.limit, 10);
  });

  it("paymentFrom402 reads header and body", () => {
    const paid = paymentFrom402({
      status: 402,
      headers: { "weixinpay-required": "code1", "x-out-trade-no": "S1" },
      json: { out_trade_no: "S1", amount: "0.20", WeixinPay: { "WeixinPay-Required": "code1" } },
    });
    assert.equal(paid.outTradeNo, "S1");
    assert.equal(paid.paymentCode, "code1");
    assert.equal(statusCode({ status: 429 }), "RATE_LIMITED");
    assert.equal(pickTrace({ headers: { "x-request-id": "r1" }, json: {} }), "r1");
  });
});

describe("cli dry-run", () => {
  it("search / post / comment dry-run", () => {
    const search = dryRun("search-cli.js", ["--keyword", "具身智能", "--sort", "2", "--dry-run"]);
    assert.equal(search.status, "dry_run");
    assert.equal(search.request.action, "ks_search");
    assert.equal(search.request.limit, 10);

    const post = dryRun("post-cli.js", [
      "--url",
      "https://www.kuaishou.com/profile/3xabc",
      "--limit",
      "0",
      "--dry-run",
    ]);
    assert.equal(post.status, "dry_run");
    assert.equal(post.request.action, "ks_post");
    assert.equal(post.request.limit, 0);

    const comment = dryRun("comment-cli.js", [
      "--url",
      "https://www.kuaishou.com/short-video/3xvid",
      "--limit",
      "20",
      "--dry-run",
    ]);
    assert.equal(comment.status, "dry_run");
    assert.equal(comment.request.action, "ks_comment");
    assert.equal(comment.request.limit, 20);
  });

  it("prints version", () => {
    const result = spawnSync(process.execPath, [path.join(root, "scripts", "search-cli.js"), "--version"], {
      encoding: "utf8",
    });
    assert.equal(result.status, 0);
    assert.equal(result.stdout.trim(), pkg.version);
  });
});
